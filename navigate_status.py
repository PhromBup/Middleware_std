import os
import time
import requests
import yaml
import urllib.request
from urllib.error import HTTPError, URLError
from rclpy import spin_once
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from std_msgs.msg import Int8
from nav2_msgs.srv import LoadMap
from action_msgs.msg import GoalStatusArray
from geometry_msgs.msg import PoseStamped
from rclpy.executors import MultiThreadedExecutor
from nav_msgs.msg import Odometry
import rclpy
import math
import imageio


MAIN_SERVER_IP = '192.168.1.125'
MAIN_SERVER_PORT = '5000'
VEHICLE_NAME = 'turtle'

STATE_BODIES = {
    1: {'name': VEHICLE_NAME, 'state': 1},
    2: {'name': VEHICLE_NAME, 'state': 2},
    3: {'name': VEHICLE_NAME, 'state': 3},
}

class MyNode(Node):
    def __init__(self):
        super().__init__('my_node')
        self.receive_mission = False
        self.process_mission = False
        self.waiting_mission = False
        self.reached_goal = False
        self.initial = False
        self.temp_map = None
        self.goal_handle = None
        self._navi_status = None
        self.mission_data = None
        self.mission_id = None

        self._action_client = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.cli = self.create_client(LoadMap, '/map_server/load_map')

        self.cli.wait_for_service(timeout_sec=1.0)
            # self.get_logger().info('Waiting for map_server service...')
        self.req = LoadMap.Request()
        

        self.subscription_status = self.create_subscription(
            GoalStatusArray,
            '/navigate_to_pose/_action/status',
            self.status_navigate_cb,
            10)



        self._pub_pp_status = self.create_publisher(Int8, '/pp_status', 1)
        self.time = self.create_timer(2.0, self.get_mission)

        state1 = self.update_vehicle_state(1)  # State 1: Not Ready
        # print(state1)
        if state1 == 201:
            print('start initial....')
            self.initial = True



    def send_request(self, map_yaml_path):
        self.req.map_url = map_yaml_path
        self.future = self.cli.call_async(self.req)

    def send_goal(self, x, y, yaw):
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose.pose.position.x = x
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.orientation.z = yaw
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()

        self.get_logger().info('Sending goal...')
        self._send_goal_future = self._action_client.send_goal_async(goal_msg)


    def update_vehicle_state(self, state):
        url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_state/{VEHICLE_NAME}'
        response = requests.put(url, json=STATE_BODIES[state])
        # print(response.status_code)

        return response.status_code

    def status_navigate_cb(self, msg):
        self.get_logger().info('Navigate callback triggered')

        for status in msg.status_list:
            goal_id = status.goal_info.goal_id.uuid
            status_code = status.status
            timestamp = status.goal_info.stamp

            self._navi_status = status_code

            # Convert the UUID from bytes to a readable format
            uuid_string = '-'.join(f"{byte:02x}" for byte in goal_id)

            self.get_logger().info(f'Goal ID: {uuid_string} | Status: {status_code} | Timestamp: {timestamp.sec}.{timestamp.nanosec:09d}')

            # Publish status as Int8 message
            # int8_msg = Int8()
            # int8_msg.data = status_code
            # self._pub_pp_status.publish(int8_msg)

    def get_mission(self):
        print('get mission fcn')
        try:
            if self.initial:
                self.handle_initial_process()
            elif self.receive_mission:
                self.handle_receive_mission()
            elif self.process_mission:
                self.handle_process_mission()
            elif self.waiting_mission:
                self.handle_waiting_mission()
            elif self.reached_goal:
                self.handle_reach_goal()
        except Exception as e:
            self.get_logger().error(f"Error in get_mission: {e}")
            # time.sleep(1)

    def handle_initial_process(self):
        print('get in initial')
        # time.sleep(1)
        try:
            # print('temp',self.temp_map)
            url_get_robot = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_vehicle_name/{VEHICLE_NAME}'
            get_robot = requests.get(url_get_robot)
            robot_data = get_robot.json()
            print(robot_data)
            robot_state = robot_data['state']
            map_name = robot_data['map_name'] 
            # print('current_map', map_name)

            # Define the fixed directory and file names
            fixed_directory = '/home/gs/ros2_ws/src/middleware/middleware/map/'
            metadata_file = f'{map_name}.yaml'
            image_file = f'{map_name}.pgm'
            map_yaml_path = os.path.join(fixed_directory, metadata_file)

            # Full path for saving the files
            file_path_metadata = os.path.join(fixed_directory, metadata_file)
            file_path_image = os.path.join(fixed_directory, image_file)

            



            # Check if the file already exists
            if os.path.exists(file_path_metadata) and os.path.exists(file_path_image):
                
                print(f"File already exists at: {file_path_metadata} and {file_path_image}")
        
                
            else:
                # Ensure the directory exists
                if not os.path.exists(fixed_directory):
                    os.makedirs(fixed_directory)

                # URLs of the files to download
                url_download_meta = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/metadata_robot/{map_name}'
                url_download_img = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/image_robot/{map_name}'

                # Downloading the metadata file
                print(f"Downloading {metadata_file} from {url_download_meta}...")
                urllib.request.urlretrieve(url_download_meta, file_path_metadata)

                # Downloading the image file
                print(f"Downloading {image_file} from {url_download_img}...")
                urllib.request.urlretrieve(url_download_img, file_path_image)

                print(f"Files downloaded to: {file_path_metadata} and {file_path_image}")
                
                image = imageio.imread(file_path_image)

                if len(image.shape) == 2:

                    new_height, new_width = image.shape
                    new_height = int(new_height)
                    new_width = int(new_width)
                elif len(image.shape) == 3:
        
                    new_height, new_width, channels = image.shape
                    new_height = int(new_height)
                    new_width = int(new_width)
        
                else:
                    raise ValueError("Unexpected image shape!")


                with open(file_path_metadata, 'r') as file:
                    map_data = yaml.safe_load(file)

                print(map_data)
                

                old_res = float(map_data['resolution'].split(',')[0])
                old_width = int(map_data['resolution'].split(',')[1])
                old_height = int(map_data['resolution'].split(',')[2])
                result_res = float(old_res/math.sqrt((new_width*new_height)/(old_width*old_height)))

                map_data['resolution'] = result_res

                with open(file_path_metadata, 'w') as file:
                    yaml.safe_dump(map_data, file)


                with open(file_path_metadata, 'rb') as f:
                    # Create a dictionary for the files to upload
                    files = {
                        'map_metadata': f,
                    }
                    
                    # Create a dictionary for the form data
                    data = {
                        'map_name': map_name,
                    }
                    
                    # Send the POST request to upload the file
                    response = requests.post(f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/upload_map_metadata/', data=data, files=files)

                # Print the response from the server
                print(response.json())
                result = ''
                for co in map_data['origin']:
                    if result == '':
                        result = str(co)
                    else:
                        result = result + ',' + str(co)

                result = result + ',' + str(result_res)

                print(map_name)
                update_new_map_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/update_map_data/{map_name}'
                json_map = {'width': new_width, 'height':new_height, 'origin':result}

                update_new_map = requests.post(update_new_map_url, json=json_map)
                print(update_new_map.json())

                

                print("Map YAML file updated with new resolution!")

            # After downloading, send map change request
            

            if (robot_state == 2 or robot_state == 1) and self.temp_map != map_name:
                print(f"Sending map change request for {map_yaml_path}...")
                self.send_request(map_yaml_path)
                self.temp_map = map_name
                print('state 2 when map changing')
                self.update_vehicle_state(2)
                # url_robot_state_2 = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_state/{VEHICLE_NAME}'
                # update_state_2 = requests.put(url_robot_state_2, json=state_2_body)

                ###################################################


                #################### try to changed map #########################
                # max_retries = 20
                # retries = 0
                # while not self.future.done() and retries < max_retries:
                #     print(f"Retry {retries+1}/{max_retries} - Waiting for the future to complete...")
                #     rclpy.spin_once(self, timeout_sec=1.0)
                #     if self.future.done():
                #         break
                #     retries += 1

                # # Once done, check the result of the map change request
                # try:
                #     response = self.future.result()
                #     self.get_logger().info('Map changed successfully')
                # except Exception as e:
                #     self.get_logger().info(f'Failed to change map: {e}')

                # Exit the loop
                self.receive_mission = True
                self.initial = False
            else:
                print('Map is not changed....')
                self.receive_mission = True
                self.initial = False
                time.sleep(0.7)

            # print( self.receive_mission)
            time.sleep(0.7)

        except HTTPError as e:
            print(f"HTTP Error: {e.code} - {e.reason} - URL: {e.url}")
        except URLError as e:
            print(f"URL Error: {e.reason}")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")

        time.sleep(0.7)

    def handle_receive_mission(self):
        print('get in receive')
        # time.sleep(1)
        try:
            url_get_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/get_mission'
            get_mission = requests.get(url_get_mission)

            if get_mission.status_code == 200 and get_mission is not None:
                self.mission_data = get_mission.json()  # Parse the response as JSON
                print("Mission Data:", self.mission_data)
                self.mission_id = self.mission_data['id']
                self.receive_mission = False
                self.process_mission = True
                url_accept_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/accept_mission/' + str(self.mission_id)
                accept_mission = requests.put(url_accept_mission)

                print('accept', accept_mission.status_code)
                time.sleep(0.7)



            else:
                print(f"No Mission Found. Status code: {get_mission.status_code}")
                self.update_vehicle_state(2)
                # url_robot_state_2 = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_state/{VEHICLE_NAME}'
                # update_state_2 = requests.put(url_robot_state_2, json=state_2_body)
                print('Back for getting map data....')
                self.receive_mission = False
                self.initial = True
                time.sleep(0.7)


            time.sleep(1)
        except requests.exceptions.RequestException as e:
            print(f"Error occurred: {e}")


    def handle_process_mission(self):
        print('get in process')
        # time.sleep(1)
        print('Sending Goal....')
        # print(mission_data['position'])
        try:

            cooordinate = self.mission_data['position'].split(',')
            pos_x = float(cooordinate[0])
            pos_y = float(cooordinate[1])
            yaw = float(cooordinate[2])
            self.send_goal(pos_x, pos_y, yaw)

            # print(self.goal_handle)

            self.process_mission = False
            self.waiting_mission = True
            time.sleep(0.7)

            
    
        except Exception as e:
            print(e)

        time.sleep(0.7)

    def handle_waiting_mission(self):
        # time.sleep(1)
        print('On The Way....')
    
        url_process_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/process_mission/' + str(self.mission_id)
        process_mission = requests.put(url_process_mission)
        self.update_vehicle_state(3)
        # url_robot_state_3 = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_state/{VEHICLE_NAME}'
        # update_state_3 = requests.put(url_robot_state_3, json=state_3_body)

        print('status_code', self._navi_status)
        if self._navi_status == 4:
            print('gett 444444444444444444444')
            self.waiting_mission = False
            self.reached_goal = True
            time.sleep(0.7)

    def handle_reach_goal(self):
        # time.sleep(1)
        print('Finishing....')

        try:
            url_finish_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/finish_mission/' + str(self.mission_id)
            finish_mission = requests.put(url_finish_mission)
            self.receive_mission = True
            self.reached_goal = False
            time.sleep(0.7)
            

        except requests.exceptions.RequestException as e:
            print(f"Error occurred: {e}")

    # def odom_cb(self, msg):
    #     self.get_logger().info('Odom callback triggered')
    #     # Process odometry data if needed

def main(args=None):
    rclpy.init(args=args)
    node = MyNode()

    # Use MultiThreadedExecutor to allow multiple callbacks in parallel
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    try:
        executor.spin()  # This replaces rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
