import os
import time
import requests
import yaml
import urllib.request
from urllib.error import HTTPError, URLError
from rclpy import spin_once
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile, DurabilityPolicy
from nav2_msgs.action import NavigateToPose
from std_msgs.msg import Int8, Bool
from nav2_msgs.srv import LoadMap
from action_msgs.msg import GoalStatusArray
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from rcl_interfaces.srv import SetParameters
from rcl_interfaces.msg import Parameter, ParameterValue
from rcl_interfaces.msg import ParameterType
from tf2_ros import Buffer, TransformListener
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Header
from threading import Thread
import uvicorn
from fastapi import FastAPI
from rclpy.executors import MultiThreadedExecutor
import rclpy
import math
import imageio


MAIN_SERVER_IP = '192.168.1.88'
MAIN_SERVER_PORT = '5000'
ROBOT_SERVER_IP = '192.168.1.88'
ROBOT_SERVER_PORT = 5001
VEHICLE_NAME = 'turtle'
distance_to_reach = 0.5
yaw_to_reach = 0.1

STATE_BODIES = {
    1: {'name': VEHICLE_NAME, 'state': 1},
    2: {'name': VEHICLE_NAME, 'state': 2},
    3: {'name': VEHICLE_NAME, 'state': 3},
    7: {'name': VEHICLE_NAME, 'state': 7},
}

class Middleware(Node):
    def __init__(self):
        super().__init__('middleware')
        self.get_logger().info('Welcome to Middleware 2.0')
        ############################ param ########################
        self.app = FastAPI()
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
        self.location = None
        self.orientation = None
        self.vel = None
        self.mission_location = None
        self.position = None
        self.trigger_flag = False
        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0
        self.near_goal = False
        self.goal = None
        self.active_goal_handle = None 

        ######################################### API Initial Zone ###################################
        while True:
            try:

                url_get_robot = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_vehicle_name/{VEHICLE_NAME}'
                get_robot = requests.get(url_get_robot)
                robot_data = get_robot.json()
            

                url_finish_mission = f"http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/finish_mission/{str(robot_data['assign_mission'])}/{VEHICLE_NAME}" 
                finish_mission = requests.put(url_finish_mission)

                url_update_init = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/after_init/{VEHICLE_NAME}/false'
                update_init = requests.put(url_update_init)

                state1 = self.update_vehicle_state(1)  # State 1: Not Ready
                # print(state1)
                if state1 == 201:
                    print('start initial....')
                    self.initial = True
                    break
            except requests.exceptions.ConnectionError as e:
                print('try reconnecting ...')
                time.sleep(3)
                

        self.app.post('/trigger_update')(self.get_trigger)
        self.app.post('/trigger_init')(self.act_init)


        

        ######################################### Sub Pub Zone ###################################

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self._action_client = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.cli = self.create_client(LoadMap, '/map_server/load_map')

        self.cli.wait_for_service(timeout_sec=1.0)
            # self.get_logger().info('Waiting for map_server service...')
        self.req = LoadMap.Request()


        self.cli_navi = self.create_client(LoadMap, '/map_server_nav/load_map')

        self.cli_navi.wait_for_service(timeout_sec=1.0)
            # self.get_logger().info('Waiting for map_server service...')
        self.req_navi = LoadMap.Request()
        

        self.subscription_status = self.create_subscription(
            GoalStatusArray,
            '/navigate_to_pose/_action/status',
            self.status_navigate_cb,
            QoSProfile(depth=1, durability=DurabilityPolicy.VOLATILE))

        # self.set_ros2_param('/controller_server', 'general_goal_checker.xy_goal_tolerance', 1.0)
        
    
        # self.scan_count = self.create_subscription(LaserScan, 'scan_rs', self.scan_cb, 1)
        # self.scan_timer = self.create_timer(2, self.count_topic_scan)
        

        self.init_pub = self.create_publisher(PoseWithCovarianceStamped, '/initialpose', 1)

        self.server_hb_pub = self.create_publisher(Int8,'/server_hb',1)
        self.init_state = self.create_publisher(Bool, '/init_state', 1)
        self.mode_state = self.create_publisher(Bool, '/mode_state',1 )

        self.pose_publisher = self.create_publisher(PoseStamped, '/tf_pose', 1)


        self.main_time = self.create_timer(3.0, self.get_mission)

        self.hb_loop = self.create_timer(30.0, self.check_HB)
        self.send_init_state = self.create_timer(15.0, self.check_init)
        self.send_mode_state = self.create_timer(15.0, self.check_mode)

        # self.pos_vel_time = self.create_timer(2.0, self.update_pos_vel)
    
        self.pos_lookup = self.create_timer(2.0, self.lookup_pose)


        # self.test = self.create_timer(30, self.cancel_current_goal)

        
    # def scan_cb(self, msg):
    #     self.get_logger().info(f'scan {msg}')

    # def count_topic_scan(self):
    #     count = self.scan_count.get_publisher_count()
    #     self.get_logger().info(f'counttttt {count}')
    def set_ros2_param(self, node_name: str, param_name: str, value):
        """
        Set a parameter on another node using an existing rclpy Node.

        :param node: Your current running rclpy node instance
        :param node_name: Target node name (e.g. '/controller_server')
        :param param_name: Parameter name (e.g. 'general_goal_checker.xy_goal_tolerance')
        :param value: Value to set (supports str, int, float, bool)
        """

        client = self.create_client(SetParameters, f'{node_name}/set_parameters')
        if not client.wait_for_service(timeout_sec=5.0):
            self.get_logger().error(f"Service not available: {node_name}/set_parameters")
            return

        param = Parameter()
        param.name = param_name
        param.value = ParameterValue()

        if isinstance(value, bool):
            param.value.type = ParameterType.TYPE_BOOL
            param.value.bool_value = value
        elif isinstance(value, int):
            param.value.type = ParameterType.TYPE_INTEGER
            param.value.integer_value = value
        elif isinstance(value, float):
            param.value.type = ParameterType.PARAMETER_DOUBLE
            param.value.double_value = value
        elif isinstance(value, str):
            param.value.type = ParameterType.TYPE_STRING
            param.value.string_value = value
        else:
            self.get_logger().error(f"Unsupported parameter type: {type(value)}")
            return

        request = SetParameters.Request()
        request.parameters = [param]

        future = client.call_async(request)
        

        def callback(fut):
            if fut.result() is not None:
                result = fut.result()
                if result.results and result.results[0].successful:
                    self.get_logger().info(f"✅ Parameter '{param_name}' set to {value}")
                else:
                    reason = result.results[0].reason if result.results else "Unknown"
                    self.get_logger().error(f"❌ Failed to set parameter: {reason}")
            else:
                self.get_logger().error("❌ Service call failed.")

        future.add_done_callback(callback)

    def lookup_pose(self):
        try:
            # Lookup the transform from 'map' to 'base_link'
            transform = self.tf_buffer.lookup_transform(
                'map',          # Target frame
                'base_link',    # Source frame
                rclpy.time.Time(),  # Use the latest transform
                timeout=rclpy.duration.Duration(seconds=1.0)
            )

            # Create a PoseStamped message
            pose = PoseStamped()
            pose.header.stamp = self.get_clock().now().to_msg()
            pose.header.frame_id = 'map'

            # Set position from the transform
            pose.pose.position.x = transform.transform.translation.x
            pose.pose.position.y = transform.transform.translation.y
            pose.pose.position.z = transform.transform.translation.z
            self.x = pose.pose.position.x
            self.y = pose.pose.position.y

            
             

            # Set orientation from the transform
            pose.pose.orientation = transform.transform.rotation

            qx = pose.pose.orientation.x
            qy = pose.pose.orientation.y
            qz = pose.pose.orientation.z
            qw = pose.pose.orientation.w
            siny_cosp = 2.0 * (qw * qz + qx * qy)
            cosy_cosp = 1.0 - 2.0 * (qy * qy + qz * qz)
            self.yaw = math.atan2(siny_cosp, cosy_cosp)

            # Log and publish the pose
            # self.get_logger().info(
            #     f"Publishing pose: "
            #     f"x={pose.pose.position.x:.2f}, y={pose.pose.position.y:.2f}, z={pose.pose.position.z:.2f}"
            # )
            self.pose_publisher.publish(pose)
          

        except Exception as e:
            self.get_logger().error(f"Failed to lookup transform or publish pose: {e}")


    ######################################### check goal robot ###################################
    def check_goal(self):
        
        if self.mission_location is not None:
            # print('innn')
            if len(self.position) > 0:
                self.goal = self.position[0].split(',')
                x_target = float(self.goal[0]) 
                y_target = float(self.goal[1])
                yaw_target = float(self.goal[2]) 
                distance = math.sqrt((self.x - x_target)**2 + (self.y - y_target)**2)
                diff_yaw = abs(self.yaw) - abs(yaw_target)
                # self.get_logger().info(f"Current robot position: ({self.x:.2f}, {self.y:.2f}, {self.yaw:.2f}) | Target: ({x_target:.2f}, {y_target:.2f}, {yaw_target:.2f}) | Distance: {distance:.2f} |yaw: {abs(diff_yaw):.2f}")
                if distance < distance_to_reach:
                    pass
                    self.set_ros2_param('/controller_server', 'general_goal_checker.xy_goal_tolerance', 1.0)
                    # self.near_goal = True
                else:
                    pass
                    # self.near_goal = False
                
            else:
                # print(self.goal)
                if self.goal is not None:
                    x_target = float(self.goal[0]) 
                    y_target = float(self.goal[1]) 
                    yaw_target = float(self.goal[2])
                    distance = math.sqrt((self.x - x_target)**2 + (self.y - y_target)**2)
                    diff_yaw = abs(self.yaw) - abs(yaw_target)
                    self.get_logger().info(f"Current robot position: ({self.x:.2f}, {self.y:.2f}, {self.yaw:.2f}) | Target: ({x_target:.2f}, {y_target:.2f}, {yaw_target:.2f}) | Distance: {distance:.2f} |yaw: {abs(diff_yaw):.2f}")
                    if distance < distance_to_reach: 
                        pass
                        # self.near_goal = False
                        self.set_ros2_param('/controller_server', 'general_goal_checker.xy_goal_tolerance', 1.0)
                        # self.near_goal = True
                    else:
                        # self.near_goal = False
                        pass
                        

    ######################################### check state robot ###################################
    def check_init(self):
        try:
            url_get_robot_state= f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_state/{VEHICLE_NAME}'
            get_state = requests.get(url_get_robot_state)
            state_response = get_state.json()
            robot_state = state_response['info']
            msg_to_publish = Bool()

        
            if robot_state != 1:
                msg_to_publish.data = True
                self.init_state.publish(msg_to_publish)
            else:
                msg_to_publish.data = False
                self.init_state.publish(msg_to_publish)

        except requests.exceptions.ConnectionError as e:
            print('try reconnecting')

    
    ######################################### check state robot ###################################
    def check_mode(self):
        try:
            url_get_robot_mode= f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_mode/{VEHICLE_NAME}'
            get_mode = requests.get(url_get_robot_mode)
            mode_response = get_mode.json()
            robot_mode = mode_response['info']
            msg_to_publish = Bool()

        
            if robot_mode == 'navi':
                msg_to_publish.data = False
                self.mode_state.publish(msg_to_publish)
            elif robot_mode == 'build':
                msg_to_publish.data = True
                self.mode_state.publish(msg_to_publish)

        except requests.exceptions.ConnectionError as e:
            print('try reconnecting')


    ######################################### heartbeat server ###################################

    def check_HB(self):
        server_state_pub = Int8()

        try:
            url_get_server_hb = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/HB'
            get_server = requests.get(url_get_server_hb)
            server_response = get_server.json()
            
            server_state = server_response['info']
            # print(get_server.status_code)
            if get_server.status_code == 200:
                if server_state == 1:
                    server_state_pub.data = 1
                    self.server_hb_pub.publish(server_state_pub)
            
        except requests.exceptions.ConnectionError as e:
            server_state_pub.data = 0
            self.server_hb_pub.publish(server_state_pub)

    
    ######################################### API server ###################################

    def start_api(self):
        # Start the FastAPI server in a new thread
        thread = Thread(target=self.run)
        thread.start()

    def run(self):
        uvicorn.run(self.app, host=ROBOT_SERVER_IP, port=ROBOT_SERVER_PORT)

    def get_trigger(self):
        self.trigger_flag = True

    def act_init(self):
        self.temp_map = None

   
      
    ######################################### Map yaml ###################################

    def send_request(self, map_yaml_path, map_yaml_navi_path):
        self.req.map_url = map_yaml_path
        self.req_navi.map_url = map_yaml_navi_path

        self.future_navi = self.cli_navi.call_async(self.req_navi)

        self.future = self.cli.call_async(self.req)

    ######################################### Nav Tool ###################################

    def send_goal(self, x, y, yaw):
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose.pose.position.x = x
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.orientation.w = math.cos(yaw/2.0)
        goal_msg.pose.pose.orientation.z = math.sin(yaw/2.0)
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()

        self.get_logger().info('Sending goal...')
        self._send_goal_future = self._action_client.send_goal_async(goal_msg)
        self._send_goal_future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):

        goal_handle = future.result()

        if not goal_handle.accepted:
            # self.get_logger().info('Navigation goal rejected by server :(')
            self.active_goal_handle = None 
            return

        # self.get_logger().info('Navigation goal accepted :)')
        self.active_goal_handle = goal_handle


    def cancel_current_goal(self):
        # print('gt in')
        
        if self.active_goal_handle and self.active_goal_handle.accepted:
            self.get_logger().info('Attempting to cancel goal...')
        
            cancel_future = self.active_goal_handle.cancel_goal_async()
            cancel_future.add_done_callback(self._cancel_response_callback)
        else:
            self.get_logger().info('No active goal to cancel or goal not accepted.')

    def _cancel_response_callback(self, future):

        cancel_response = future.result()
        if len(cancel_response.goals_canceling) > 0:
            self.get_logger().info('Goal successfully requested to be canceled!')
        else:
            self.get_logger().warn('Failed to request goal cancellation.')

        self.active_goal_handle = None

    ######################################### Init Vehicle ###################################

    def update_vehicle_state(self, state):
        url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_state/{VEHICLE_NAME}'
        response = requests.put(url, json=STATE_BODIES[state])
        # print(response.status_code)

        return response.status_code
    
    ######################################### Navifation Feedback ###################################

    def status_navigate_cb(self, msg):
        self.get_logger().info('Navigate callback triggered')

        for status in msg.status_list:
            goal_id = status.goal_info.goal_id.uuid
            status_code = status.status
            timestamp = status.goal_info.stamp

            self._navi_status = status_code

            # Convert the UUID from bytes to a readable format
            uuid_string = '-'.join(f"{byte:02x}" for byte in goal_id)

            # self.get_logger().info(f'Goal ID: {uuid_string} | Status: {status_code} | Timestamp: {timestamp.sec}.{timestamp.nanosec:09d}')

    ######################################### Euler fcn ###################################

    def euler_to_quaternion(self, yaw):
        qx = 0.0
        qy = 0.0
        qz = math.sin(yaw / 2.0)
        qw = math.cos(yaw / 2.0)
        return [qx, qy, qz, qw]
    

    ######################################### Initial Position ###################################

    def initial_pose(self, x, y, yaw):

        msg = PoseWithCovarianceStamped()

        
        msg.header = Header()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'map'  

        msg.pose.pose.position.x = x  
        msg.pose.pose.position.y = y 
        msg.pose.pose.position.z = 0.0  

        
        quaternion = self.euler_to_quaternion(yaw)

        msg.pose.pose.orientation.x = quaternion[0]

        msg.pose.pose.orientation.y = quaternion[1]
        msg.pose.pose.orientation.z = quaternion[2]
        msg.pose.pose.orientation.w = quaternion[3]



        msg.pose.covariance = [
            0.25, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.25, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.25, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.25, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.25, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.068
        ]


        self.init_pub.publish(msg)


    ######################################### Case Decision ###################################

    def get_mission(self):
    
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


    ######################################### Pre process initial robot process ###################################

    def handle_initial_process(self):
        # print('Start Initial....')
        # print('trigger map.....', self.trigger_flag)
        # time.sleep(1)
        try:
            # print('temp',self.temp_map)
            url_get_robot = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_vehicle_name/{VEHICLE_NAME}'
            get_robot = requests.get(url_get_robot)
            robot_data = get_robot.json()
            # print(robot_data)

            url_get_init = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/initial_data/{VEHICLE_NAME}'
            get_init = requests.get(url_get_init)
            init_data = get_init.json()
            
            
            robot_state = robot_data['state']
            map_name = robot_data['map_name'] 
            # print('current_map', map_name)

            # Define the fixed directory and file names
            fixed_directory = '/home/softwarepk/ros2_ws/src/middleware/middleware/map/'
            metadata_file = f'{map_name}.yaml'
            image_file = f'{map_name}.pgm'
            meta_data_navi = f'{map_name}_edited.yaml'
            image_file_navi = f'{map_name}_edited.pgm'
            
            map_yaml_path = os.path.join(fixed_directory, metadata_file)
            map_yaml_navi_path = os.path.join(fixed_directory, meta_data_navi)

            # Full path for saving the files
            file_path_metadata = os.path.join(fixed_directory, metadata_file)
            file_path_image = os.path.join(fixed_directory, image_file)
            file_path_image_navi = os.path.join(fixed_directory, image_file_navi)

            file_path_metadata_navi = os.path.join(fixed_directory, meta_data_navi)

            # Check if the file already exists
            if os.path.exists(file_path_metadata) and os.path.exists(file_path_image) and os.path.exists(file_path_image_navi) and os.path.exists(file_path_metadata_navi) and self.trigger_flag != True:
                
                # print(f"File already exists at: {file_path_metadata} and {file_path_image}")
                pass
        
            elif self.trigger_flag == True:
                if not os.path.exists(fixed_directory):
                    os.makedirs(fixed_directory)


                url_download_img = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/image_robot/{map_name}'
                url_download_meta = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/metadata_robot/{map_name}'
                url_download_img_navi = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/image_navi_robot/{map_name}'
                url_download_meta_navi = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/metadata_robot/{map_name}'


                # Downloading the image file
                print(f"Downloading {image_file} from {url_download_img}...")
                urllib.request.urlretrieve(url_download_img, file_path_image)

                print(f"Downloading {metadata_file} from {url_download_meta}...")
                urllib.request.urlretrieve(url_download_meta, file_path_metadata)

                print(f"Downloading {image_file_navi} from {url_download_img}...")
                urllib.request.urlretrieve(url_download_img_navi, file_path_image_navi)

                print(f"Downloading {meta_data_navi} from {url_download_meta}...")
                urllib.request.urlretrieve(url_download_meta_navi, file_path_metadata_navi)

                with open(file_path_metadata_navi, 'r') as f:
                    edited_map_data = yaml.safe_load(f)

                with open(file_path_metadata, 'r') as f:
                    map_data = yaml.safe_load(f)

                edited_map_data['image'] = f'{map_name}_edited.pgm' 

                res_edit = map_data['resolution']

                edited_map_data['resolution'] = res_edit
                
                with open(file_path_metadata_navi, 'w') as f:
                    yaml.safe_dump(edited_map_data, f)

                print(f"Files downloaded to: {file_path_metadata} and {file_path_image}")
                
                image = imageio.imread(file_path_image)

                # print('Update Map Image Successful..............')
                self.temp_map = None
                self.trigger_flag = False

            else:
                # Ensure the directory exists
                if not os.path.exists(fixed_directory):
                    os.makedirs(fixed_directory)

                # URLs of the files to download
                url_download_img = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/image_robot/{map_name}'
                url_download_meta = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/metadata_robot/{map_name}'
                url_download_img_navi = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/image_navi_robot/{map_name}'
                url_download_meta_navi = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/metadata_robot/{map_name}'

                # Downloading the metadata file
                print(f"Downloading {metadata_file} from {url_download_meta}...")
                urllib.request.urlretrieve(url_download_meta, file_path_metadata)

                # Downloading the image file
                print(f"Downloading {image_file} from {url_download_img}...")
                urllib.request.urlretrieve(url_download_img, file_path_image)

                print(f"Downloading {image_file_navi} from {url_download_img}...")
                urllib.request.urlretrieve(url_download_img_navi, file_path_image_navi)

                print(f"Downloading {meta_data_navi} from {url_download_meta}...")
                urllib.request.urlretrieve(url_download_meta_navi, file_path_metadata_navi)


                with open(file_path_metadata_navi, 'r') as f:
                    edited_map_data = yaml.safe_load(f)

                edited_map_data['image'] = f'{map_name}_edited.pgm' 

                with open(file_path_metadata_navi, 'w') as f:
                    yaml.safe_dump(edited_map_data, f)

                print(f"Files downloaded to: {file_path_metadata} and {file_path_image}")
                
                
                image_navi = imageio.imread(file_path_image_navi)
                image = imageio.imread(file_path_image)
                if len(image.shape) == 2 or len(image_navi.shape) == 2:

                    new_height, new_width = image.shape
                    new_height = int(new_height)
                    new_width = int(new_width)

                    new_height_navi, new_width_navi = image_navi.shape
                    new_height_navi = int(new_height_navi)
                    new_width_navi = int(new_width_navi)
                elif len(image.shape) == 3 or len(image_navi.shape) == 3:
        
                    new_height, new_width, channels = image.shape
                    new_height = int(new_height)
                    new_width = int(new_width)

                    new_height_navi, new_width_navi, channels_navi = image_navi.shape
                    new_height_navi = int(new_height_navi)
                    new_width_navi = int(new_width_navi)
        
                else:
                    raise ValueError("Unexpected image shape!")


                with open(file_path_metadata, 'r') as file:
                    map_data = yaml.safe_load(file)

                with open(file_path_metadata_navi, 'r') as file_navi:
                    map_data_navi = yaml.safe_load(file_navi)

                # print(map_data)
                if isinstance(map_data['resolution'], str):
                    # Now we can safely split the string
                    resolution_values = map_data['resolution'].split(',')
                    print(resolution_values)
                
                    if map_data['resolution'].split(',') != []:
                        old_res = float(map_data['resolution'].split(',')[0])
                        old_width = int(map_data['resolution'].split(',')[1])
                        old_height = int(map_data['resolution'].split(',')[2])
                        result_res = float(old_res/math.sqrt((new_width*new_height)/(old_width*old_height)))
                        print(old_width, old_height)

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
                        response = requests.put(f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/upload_map_metadata/', data=data, files=files)

                    # Print the response from the server
                    # print(response.json())
                    result = ''
                    for co in map_data['origin']:
                        if result == '':
                            result = str(co)
                        else:
                            result = result + ',' + str(co)

                    result = result + ',' + str(result_res)

                    # print(map_name)
                    update_new_map_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/update_map_data/{map_name}'
                    json_map = {'width': new_width, 'height':new_height, 'origin':result}

                    update_new_map = requests.post(update_new_map_url, json=json_map)
                    # print(update_new_map.json())

                    

                    print("Map YAML file updated with new resolution!")

                if isinstance(map_data_navi['resolution'], str):
                    # Now we can safely split the string
                    resolution_values = map_data_navi['resolution'].split(',')
                    # print(resolution_values)
                
                    if map_data_navi['resolution'].split(',') != []:
                        old_res = float(map_data_navi['resolution'].split(',')[0])
                        old_width = int(map_data_navi['resolution'].split(',')[1])
                        old_height = int(map_data_navi['resolution'].split(',')[2])
                        result_res = float(old_res/math.sqrt((new_width*new_height)/(old_width*old_height)))
                        # print(old_width, old_height)

                        map_data_navi['resolution'] = result_res
                
                

                    with open(file_path_metadata_navi, 'w') as file:
                        yaml.safe_dump(map_data_navi, file)


                    # with open(file_path_metadata_navi, 'rb') as f:
                    #     # Create a dictionary for the files to upload
                    #     files = { 
                    #         'map_metadata': f,
                    #     }
                        
                    #     # Create a dictionary for the form data
                    #     data = {
                    #         'map_name': map_name,
                    #     }
                        
                    #     # Send the POST request to upload the file
                    #     response = requests.put(f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/upload_map_metadata/', data=data, files=files)

                    # # Print the response from the server
                    # print(response.json())
                    result = ''
                    for co in map_data_navi['origin']:
                        if result == '':
                            result = str(co)
                        else:
                            result = result + ',' + str(co)

                    result = result + ',' + str(result_res)

                    # print(map_name)
                    # update_new_map_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/update_map_data/{map_name}'
                    # json_map = {'width': new_width, 'height':new_height, 'origin':result}

                    # update_new_map = requests.post(update_new_map_url, json=json_map)
                    # print(update_new_map.json())

                    

                    # print("Map YAML file updated with new resolution!")

                else:
                    result = ''
                    for co in map_data['origin']:
                        if result == '':
                            result = str(co)
                        else:
                            result = result + ',' + str(co)

                    result = result + ',' + str( map_data['resolution'])

                    update_new_map_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/map/update_map_data/{map_name}'
                    json_map = {'width': new_width, 'height':new_height, 'origin':result}

                    update_new_map = requests.post(update_new_map_url, json=json_map)
                    # print(update_new_map.json())
                   
                    # print(f"The value of 'resolution' is not splittable.")


            

            if (robot_state == 2 or robot_state == 1):
         
                if self.temp_map != map_name:
                    
                    self.send_request(map_yaml_path, map_yaml_navi_path)
                    print(f"Sending map change request for {map_yaml_path} and {map_yaml_navi_path}...")
                    self.temp_map = map_name
                
                
                # print(init_data)
                if init_data['pose'] is not None:
                    pose = init_data['pose'].split(',')
                    
                    if pose != []:
                        x = float(pose[0])
                        y = float(pose[1])
                        yaw = float(pose[2])
                        self.initial_pose(x, y, yaw)
            

                        url_update_init = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/after_init/{VEHICLE_NAME}/true'
                        update_init = requests.put(url_update_init)

                        # print('state 2 when map changing and init')

                        self.update_vehicle_state(2)
                    
                        self.receive_mission = True
                        print('eoe')
                        self.initial = False
                elif init_data['pose'] is None and init_data['state'] == False:
                    pass

                elif init_data['pose'] is None and init_data['state'] == True:
                    self.receive_mission = True
                    self.initial = False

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
                
            # else:
            #     print('Map is not changed....')
            #     self.receive_mission = True
            #     self.initial = False
            #     time.sleep(0.7)

            # print( self.receive_mission)
    

        except HTTPError as e:
            print(f"HTTP Error: {e.code} - {e.reason} - URL: {e.url}")
        except URLError as e:
            print(f"URL Error: {e.reason}")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")

        
    ######################################### Get Mission process ###################################

    def handle_receive_mission(self):
        # print('Receiving Mission...')
        # time.sleep(1)
        try:
            
            url_get_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/get_mission'
            get_mission = requests.get(url_get_mission)
            # print(get_mission.status_code)

            url_get_robot = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_vehicle_name/{VEHICLE_NAME}'
            get_robot = requests.get(url_get_robot)
            robot_data = get_robot.json()


            if get_mission.status_code == 200 and get_mission is not None:
                
                self.mission_data = get_mission.json() 
                # print("Mission Data:", self.mission_data)
                self.mission_id = self.mission_data['id']
                self.mission_location = self.mission_data['location'].split(',')

                self.position = self.mission_data['position'].split('|')

                

                url_accept_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/accept_mission/{str(self.mission_id)}/{VEHICLE_NAME}'
                accept_mission = requests.put(url_accept_mission)

                print('accept', accept_mission.status_code)
                self.process_mission = True
                self.receive_mission = False
          

            elif robot_data['assign_mission'] != None and get_mission.status_code == 404:
                print('having mission')
                self.receive_mission = False
                self.waiting_mission = True
             
            else:
                print(f"No Mission Found. Status code: {get_mission.status_code}")
                self.update_vehicle_state(2)
                # print('Back for getting map data....')
                self.receive_mission = False
                self.initial = True
           


            
        except requests.exceptions.RequestException as e:
            print(f"Error occurred: {e}")


    
    ######################################### Doing Mission ###################################

    def handle_process_mission(self):
        # time.sleep(1)
        print('Sending Goal....')
        # print(mission_data['position'])
        try:
            # self.position = self.temp_position
            
            json_format = {'node':self.mission_location[0]}
            cooordinate = self.position[0].split(',')
            pos_x = float(cooordinate[0])
            pos_y = float(cooordinate[1])
            yaw = float(cooordinate[2])
            self.send_goal(pos_x, pos_y, yaw)
            self.check_goal()

            self.position.pop(0)
            self.mission_location.pop(0)
            url_node_robot = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_node/{VEHICLE_NAME}'
            update_node_robot = requests.put(url_node_robot, json=json_format)
            
            
            self.process_mission = False
            self.waiting_mission = True
            

            
    
        except Exception as e:
            print(e)

    ######################################### Wait for status feedback ###################################

    def handle_waiting_mission(self):
        
        # print('On The Way....')
        url_get_robot = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/get_vehicle_name/{VEHICLE_NAME}'
        get_robot = requests.get(url_get_robot)
        robot_data = get_robot.json()
        # print(robot_data)
        url_process_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/process_mission/' + str(self.mission_id)
        process_mission = requests.put(url_process_mission)
        self.update_vehicle_state(3)

        

        
        # print(self.position)
        print('navi_status', self._navi_status)
        self.check_goal()
        if self._navi_status == 4 and robot_data['state'] == 3:
            if len(self.position) > 0:
                state7 = self.update_vehicle_state(7) 
                if state7 == 201:
                    self.waiting_mission = False
                    self.process_mission = True
            elif len(self.position) == 0 and robot_data['state'] != 7:
                self.waiting_mission = False
                self.reached_goal = True
        elif self._navi_status == 2 and self.near_goal == True:
            print('abort..')
            self.cancel_current_goal()
            self.waiting_mission = False
            self.reached_goal = True

        elif self._navi_status == 6 and len(self.position) > 0:
            print('abort..')
            self.waiting_mission = False
            self.reached_goal = True
      
        elif self._navi_status == 6 and len(self.position) == 0:
            print('abort..')
            self.waiting_mission = False
            self.reached_goal = True

        elif self._navi_status == 5:
            print('abort..')
            self.waiting_mission = False
            self.reached_goal = True
     

        elif self.mission_data['task_type'] == 'flex_point':
            self.receive_mission = True
        elif self.mission_data['task_type'] == 'fixed_point':
            self.receive_mission = False

    ######################################### Terminate Mission ###################################

    def handle_reach_goal(self):
        print('Reaching....')
        self.set_ros2_param('/controller_server', 'general_goal_checker.xy_goal_tolerance', 0.25)

        try:
            url_finish_mission = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/mission/finish_mission/{str(self.mission_id)}/{VEHICLE_NAME}'
            finish_mission = requests.put(url_finish_mission)
            self.receive_mission = True
            self.reached_goal = False
       
            

        except requests.exceptions.RequestException as e:
            print(f"Error occurred: {e}")



def main(args=None):
    rclpy.init(args=args)
    node = Middleware()
    node.start_api()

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
