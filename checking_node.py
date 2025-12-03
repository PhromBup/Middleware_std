#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from lifecycle_msgs.srv import GetState
from std_msgs.msg import Bool
import requests
import time

MAIN_SERVER_IP = '192.168.1.88'
MAIN_SERVER_PORT = '5000'
ROBOT_SERVER_IP = '192.168.1.88'
ROBOT_SERVER_PORT = 5001
VEHICLE_NAME = 'turtle'
############# hold on ##############
ERROR_STATE = [ {'name': 'A01', 'description': 'System is not ready'},
                {'name': 'SS01', 'description': 'Lidar is not ready'},
                {'name': 'V01', 'description': 'Wheel Driver is not ready'},
                {'name': 'V02', 'description': 'Navigation is not ready'},
                {'name': 'OB03', 'description': 'Obstale detect (Stop)'},
                {'name': 'OB04', 'description': 'Obstale detect (Slow)'}
                ]

class Nav2LifecycleChecker(Node):
    def __init__(self):
        super().__init__('nav2_lifecycle_checker')

        update_new_error_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/error/create_all_error'
        
        while True:
            try:
                update_new_error = requests.post(update_new_error_url, json=ERROR_STATE)

                if update_new_error.status_code == 201:
                    # print('break')
                    break
            except requests.exceptions.ConnectionError as e:
                self.get_logger().warn('try reconnecting to server ...')
                time.sleep(3)

        self.nodes_to_check = [
            '/amcl',
            '/map_server',
            '/map_server_nav',
            '/controller_server',
            '/planner_server',
            '/bt_navigator',
            '/behavior_server'
        ]
        self.nodes_no_life_to_check = [
            'softwarepark_driver_node',
            'middleware',
            'remap_section',
            'robot_state_publisher',
            'ros2_laser_scan_merger',
            'rosbridge_websocket',
            'lslidar_driver_node1',
            'lslidar_driver_node2',
        ]

        self.priority_node = [
            'safety_ls_node'
        ]
        
        self.current_states = {}
        self.all_active_no_life = False
        self.check_list_no_life = []
        self.check_list_priority = []
        self.all_active_priority = False
        self.publisher_ = self.create_publisher(Bool, '/nav2_ready', 10)
        self.publish_safety = self.create_publisher(Bool, '/priority_node_state', 10)

        self.timer = self.create_timer(10.0, self.check_all_nodes)
        self.timer_no_life = self.create_timer(10.0, self.check_all_no_life_node)
        self.priority = self.create_timer(1.0, self.check_safty)
        self.timer_evaluate = self.create_timer(15.0, self.evaluate_states)

    def check_safty(self):
        node_names = self.get_node_names()

        self.check_list_priority = []
        # print(node_names)

        for node in self.priority_node:
            
            if node in node_names:
                
                # self.get_logger().info(f"Node '{node}' is active.")
                state = 1
                format_append = {'node': node, 'state': state}
                # print(format_append)
                self.check_list_priority.append(format_append)
                
            else:
                
                # self.get_logger().info(f"Node '{node}' is NOT active.")
                state = 0
                format_append = {'node': node, 'state': state}
                # print(format_append)
                self.check_list_priority.append(format_append)
        

        
        # print(self.check_list_priority)
        self.all_active_priority = all(check['state'] == 1 for check in self.check_list_priority)
        if self.all_active_priority:
            msg = Bool()
            msg.data = self.all_active_priority
            self.publish_safety.publish(msg)
        else:
            state = False
            msg = Bool()
            msg.data = state
            self.publish_safety.publish(msg)

    def check_all_nodes(self):
        # self.get_logger().info("Checking lifecycle states...")
        self.current_states.clear()
        self.pending = len(self.nodes_to_check)

        for node_name in self.nodes_to_check:
            client = self.create_client(GetState, f'{node_name}/get_state')

            if not client.service_is_ready():
                # self.get_logger().warn(f'Service {node_name}/get_state not available.')
                self.current_states[node_name] = 'unavailable'
                self.pending -= 1
                continue

            request = GetState.Request()
            future = client.call_async(request)
            future.add_done_callback(lambda f, n=node_name: self.handle_response(f, n))
    
    def check_all_no_life_node(self):
        state = 2
        self.check_list_no_life = []
        node_names = self.get_node_names()
        # print(node_names)
        
        for node in self.nodes_no_life_to_check:
            
            if node in node_names:
                
                # self.get_logger().info(f"Node '{node}' is active.")
                state = 1
                format_append = {'node': node, 'state': state}
                # print(format_append)
                self.check_list_no_life.append(format_append)
                
            else:
                
                # self.get_logger().info(f"Node '{node}' is NOT active.")
                state = 0
                format_append = {'node': node, 'state': state}
                # print(format_append)
                self.check_list_no_life.append(format_append)

            
        # for check in check_list_no_life:
            # print(check['state'])
        # print(check_list_no_life)
        self.all_active_no_life = all(check['state'] == 1 for check in self.check_list_no_life)
        

    def handle_response(self, future, node_name):
        try:
            result = future.result()
            state = result.current_state.label
            # self.get_logger().info(f'{node_name} state: {state}')
            self.current_states[node_name] = state
        except Exception as e:
            # self.get_logger().error(f'Error getting state for {node_name}: {e}')
            self.current_states[node_name] = 'error'

        self.pending -= 1
        # if self.pending == 0:
        #     self.evaluate_states()

    def evaluate_states(self):
        all_active = all(state == 'active' for state in self.current_states.values()) and self.all_active_no_life and self.all_active_priority
        
        msg = Bool()
        msg.data = all_active
        self.publisher_.publish(msg)

        if all_active and self.all_active_no_life:
            self.get_logger().info("✅ All Nav2 nodes are ACTIVE. /nav2_ready: True")
        else:
            self.get_logger().warn("❌ Not all Nav2 nodes are active. /nav2_ready: False")
            # update_new_alarm_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/alarm/create_alarm'

            # navigation_alarm = {'name': 'V02', 'vehicle_name': 'turtle'}
            # update_new_alarm = requests.post(update_new_alarm_url, json=navigation_alarm)
            
            for node, state in self.current_states.items():
                if state != 'active':
                    self.get_logger().warn(f'Node {node} is in state: {state}')
            for node_no in self.check_list_no_life:
                if node_no['state'] != 1:
                    self.get_logger().warn(f'Node {node_no['node']} is in state: {node_no['state']}')

                    if node_no['node'] == 'lslidar_driver_node1' or node_no['node'] == 'lslidar_driver_node2':
                        update_new_alarm_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/alarm/create_alarm'
                        lidar_alarm = {'name': 'SS01', 'vehicle_name': 'turtle'}
                        update_new_alarm = requests.post(update_new_alarm_url, json=lidar_alarm)

                    elif node_no['node'] == 'softwarepark_driver_node':
                        update_new_alarm_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/alarm/create_alarm'
                        drive_alarm = {'name': 'V01', 'vehicle_name': 'turtle'}
                        update_new_alarm = requests.post(update_new_alarm_url, json=drive_alarm)
                        
            


def main(args=None):
    rclpy.init(args=args)
    node = Nav2LifecycleChecker()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

