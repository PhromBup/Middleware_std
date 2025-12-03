# #!/usr/bin/env python3

import psutil
import rclpy
from rclpy.node import Node
import subprocess
import os
import signal
import requests
import time
import threading
from rclpy.executors import MultiThreadedExecutor

class MyNode(Node):
    def __init__(self):
        super().__init__('my_node')
        self.get_logger().info('Node started.')

    def stop_node(self):
        self.get_logger().info('Node stopped.')
        self.destroy_node()

class ROSNodeManager:
    def __init__(self):
        self.node_process = None
        self.node_process_add = None
        self.node_process_add1 = None
        self.main_server_ip = '192.168.1.88'
        self.main_server_port = '5000'
        self.vehicle_name = 'turtle'

        self.ROBOT_SERVER_IP = '192.168.1.88'
        self.ROBOT_SERVER_PORT ='5001'

        self.url = f'http://{self.main_server_ip}:{self.main_server_port}/vehicle/get_mode/{self.vehicle_name}'
        
        self.temp_b = None
        self.temp_n = None
        self.try_to_open = False
        self.nothing_to_do = True
        self.mode_data = None

    def start_node_build(self):
        if self.node_process is None:
            # Use preexec_fn=os.setsid to start the process in a new process group
            self.node_process = subprocess.Popen(['ros2', 'launch', 'middleware', 'create_map.launch.py'],
                                                 preexec_fn=os.setsid)
            self.temp_b = True

    def start_node_navi(self):
        if self.node_process_add is None:
            # Use preexec_fn=os.setsid to start the process in a new process group
            self.node_process_add = subprocess.Popen(['ros2', 'launch', 'middleware', 'navi.launch.py'],
                                                 preexec_fn=os.setsid)
            self.temp_n = True



    def start_base(self):
        if self.node_process is None:
            # Use preexec_fn=os.setsid to start the process in a new process group
            self.node_process = subprocess.Popen(['ros2', 'launch', 'middleware', 'base_navi.launch.py'],
                                                 preexec_fn=os.setsid)
            self.temp_n = True

    def stop_all_nodes(self):
        """Stop any running ROS nodes cleanly."""
        processes = [self.node_process, self.node_process_add]
        for proc in processes:
            if proc:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGINT)
                except ProcessLookupError:
                    pass
        self.node_process = None
        self.node_process_add = None
        self.temp_n = False
        self.temp_b = False
        self.kill_ros_process_using_port(5000)
        self.cleanup_dds_shared_memory()


    def start_build_mode(self):
        """Run create_map.launch.py only."""
        self.stop_all_nodes()
        time.sleep(2)  # short buffer
        self.start_node_build()

    def start_navi_mode(self):
        """Run base_navi + navi."""
        self.stop_all_nodes()
        time.sleep(2)  # short buffer
        self.start_base()
        time.sleep(20)  
        self.start_node_navi()

    
    # def stop_node(self):
    #     if self.node_process and self.node_process_add:
    #         # Send SIGINT to the entire process group to stop the node gracefully
    #         os.killpg(os.getpgid(self.node_process.pid), signal.SIGINT)
    #         os.killpg(os.getpgid(self.node_process_add.pid), signal.SIGINT)
    #         self.node_process = None
    #         self.temp_n = False
    #         self.temp_b = False
    #         self.kill_ros_process_using_port(5000)  # Call the correct method to kill the port

    #     elif self.node_process:
    #         # Send SIGINT to the entire process group to stop the node gracefully
    #         os.killpg(os.getpgid(self.node_process.pid), signal.SIGINT)
    #         os.killpg(os.getpgid(self.node_process_add.pid), signal.SIGINT)
    #         self.node_process = None
    #         self.temp_n = False
    #         self.temp_b = False
    #         self.kill_ros_process_using_port(5000)

    def cleanup_dds_shared_memory(self):
        """Kill stray ROS 2 / DDS processes and remove FastDDS shared memory files."""
        # Kill any leftover ros2 / fastdds / cyclonedds processes
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = ' '.join(proc.cmdline())
                if ('fastrtps' in cmdline.lower() or
                    'dds' in cmdline.lower() or
                    'ros2' in cmdline.lower()):
                    if proc.pid not in (os.getpid(),):  # Don't kill self
                        print(f"[CLEANUP] Killing leftover process {proc.pid}: {cmdline}")
                        proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # Remove shared memory lock files
        shm_path = "/dev/shm"
        try:
            for f in os.listdir(shm_path):
                if f.startswith("fastrtps"):
                    file_path = os.path.join(shm_path, f)
                    print(f"[CLEANUP] Removing shared memory file: {file_path}")
                    os.remove(file_path)
        except Exception as e:
            print(f"[CLEANUP] Failed to remove shared memory files: {e}")


    def kill_ros_process_using_port(self, port):
        """Kill ROS-related process using a specific port, excluding 'grep' processes."""
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                # Skip 'grep' processes
                if 'grep' in proc.cmdline():
                    continue

                # Check if process is a ROS-related process
                if 'ros2' in proc.name().lower() or 'ros' in proc.name().lower():
                    for conn in proc.connections():
                        if conn.laddr.port == port:
                            print(f"Killing ROS process {proc.pid} ({proc.name()}) on port {port}")
                            proc.terminate()  # Send SIGTERM
                            proc.wait()  # Wait for the process to terminate
                            return
            except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
                continue
        print(f"No ROS process found using port {port}")

    def check_and_manage_nodes(self):
        prev_mode = None
        while True:
            while self.nothing_to_do:
                # print('in nothing')
                try:
                    get_mode = requests.get(self.url)
                    self.mode_data = get_mode.json()
                    print(self.mode_data)
                    

                    if prev_mode != self.mode_data['info']:
                        print('prev..',prev_mode)
                        print('cur_mode',self.mode_data['info'])
                        prev_mode = self.mode_data['info']
                        self.try_to_open = True
                        self.nothing_to_do = False
                except Exception as e:
                    print(f"Error fetching mode: {e}")
                
                time.sleep(15)
            while self.try_to_open:
                # print('trying..')
                if self.mode_data['info'] == 'navi':
                    print("Navigating mode detected")
                    self.start_navi_mode()

                    # Try trigger init until success
                    while True:
                        try:
                            init_url = f'http://{self.ROBOT_SERVER_IP}:{self.ROBOT_SERVER_PORT}/trigger_init'
                            act_init = requests.post(init_url)
                            if act_init.status_code == 200:
                                break
                        except requests.exceptions.ConnectionError:
                            print('try reconnecting ...')
                            time.sleep(3)

                    self.nothing_to_do = True
                    self.try_to_open = False

                elif self.mode_data['info'] == 'build':
                    print("Building mode detected")
                    self.start_build_mode()
                    self.nothing_to_do = True
                    self.try_to_open = False

                else:
                    print("No valid mode detected")
                    self.nothing_to_do = True
                    self.try_to_open = False

                time.sleep(5)


            # while self.try_to_open:
            #     print('trying..')
            #     if self.mode_data['info'] == 'navi':
            #         print("Navigating mode detected")
            #         if self.node_process is not None:
            #             self.stop_node()
            #             time.sleep(12)
        
            #         self.start_base()
            #         time.sleep(35)
            #         self.start_node_navi()
            #         time.sleep(30)
            #         while True:
            #             try:
            #                 self.init_url = f'http://{self.ROBOT_SERVER_IP}:{self.ROBOT_SERVER_PORT}/trigger_init'
            #                 self.act_init = requests.post(self.init_url)

            #                 if self.act_init.status_code == 200:

            #                     self.nothing_to_do = True
            #                     self.try_to_open = False
            #                     break

            #             except requests.exceptions.ConnectionError as e:
            #                 print('try reconnecting ...')
            #                 time.sleep(3)
                            

            #     elif self.mode_data['info'] == 'build':
            #         print('Building mode detected')
            #         if self.node_process is not None:
            #             self.stop_node()
            #             time.sleep(12)
    
            #         self.start_node_build()
            #         time.sleep(15)
            #         self.nothing_to_do = True
            #         self.try_to_open = False

            #     else:
            #         print('No valid mode detected')
            #         self.try_to_open = False
            #         self.nothing_to_do = True

            #     time.sleep(5)
            time.sleep(5)

def main():
    rclpy.init()
    node = MyNode()
    node_manager = ROSNodeManager()
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    manager_thread = threading.Thread(
        target=node_manager.check_and_manage_nodes,
        daemon=True
    )
    manager_thread.start()

    try:
        executor.spin()
    except KeyboardInterrupt:
        print("KeyboardInterrupt received. Shutting down...")
    finally:
        node_manager.running = False
        node_manager.stop_all_nodes()
        node_manager.kill_ros_process_using_port(5000)

        node.stop_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()


