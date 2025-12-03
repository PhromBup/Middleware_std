#!/usr/bin/env python3
import rclpy
import os
import math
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
from nav_msgs.msg import Odometry
from std_msgs.msg import Int8
from nav2_msgs.srv import LoadMap
from action_msgs.msg import GoalStatusArray
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped, Quaternion, TransformStamped, TwistStamped, Twist
from tf2_ros import Buffer, TransformListener
from std_msgs.msg import Header, Bool,UInt8, Int8
from threading import Thread
# import uvicorn
# from fastapi import FastAPI
# from softwarepark_msgs.msg import Statusrobot,Wheelrpm,Wheelstatus,Wheelerrorcode,Ledcmd
# from softwarepark_msgs.msg import Twist as TW
# from msg_interface.msg import RobotStatus
from tf2_ros import TransformBroadcaster

MAIN_SERVER_IP = '192.168.1.10'
MAIN_SERVER_PORT = '5000'
VEHICLE_NAME = 'turtle'


#workk ros2 topic pub /robot/target/twist softwarepark_msgs/msg/Twist "{vx: 0.5, wz: 1.0}"

class Remap_node(Node):

    def __init__(self):
        super().__init__('remap_section')
        self.get_logger().info('Hello Im remap section')
        self.vx = 0.0
        self.wz = 0.0
        self.wheel_status_l = 0.0
        self.wheel_status_r = 0.0
        self.wheel_error_l = 0.0
        self.wheel_error_r = 0.0
        self.wheel_rpm_l = 0.0
        self.wheel_rpm_r = 0.0
        self.init_state = False
        self.mode_state = True
        self.lin_x = 0.0
        self.ang_z = 0.0
        self.robot_batt = 0.0
        self.batt = 0.0
        self.robot_mode = 0
        self.robot_emer = False
        self.x = 0.0
        self.y = 0.0
        self.qx = 0.0
        self.qy = 0.0
        self.qz = 0.0
        self.qw = 0.0
        self.theta = 0.0
        self.decision_status = 1
        self.accel = 0.2
        self.dt = 0.05
        self.priority_node_state = False

        self.last_time = self.get_clock().now()

        self.tf_broadcaster = TransformBroadcaster(self)

        # self.sub_cmd = self.create_subscription(TwistStamped, '/rpt/feedback/speed', self.cmd_vel_cb, 10)
        # self.sub_status_robot = self.create_subscription(Statusrobot,"/robot/status", self.status_robot_cb, 10)
        # self.sub_status_wheel = self.create_subscription(Wheelstatus,"/robot/wheel/status",self.status_wheel_cb, 10)
        # self.sub_wheel_error = self.create_subscription(Wheelerrorcode,"/robot/wheel/error",self.wheel_error_cb, 10)
        # self.sub_wheel_feedback = self.create_subscription(Wheelrpm,"/robot/feedback/wheel",self.wheel_fb_cb, 10)
        self.sub_robot_twist = self.create_subscription(Twist,"/feedback/twist",self.robot_twist_cb ,10)
        
        # self.sub_priority_node = self.create_subscription(Bool,"/priority_node_state",self.prioty_node_cb ,10)
        # self.sub_init_state = self.create_subscription(Bool, '/init_state', self.state_cb,1)
        # self.sub_mode_state = self.create_subscription(Bool, '/mode_state', self.mode_state_cb, 1)
        # self.sub_safety_state = self.create_subscription(Int8, '/safety_state', self.safety_cb, 1)

        # self.pub_all_state = self.create_publisher(RobotStatus, '/all_state', 1)
        self.pub_odom = self.create_publisher(Odometry, '/odom', 10)
        # self.pub_twist = self.create_publisher(TW,'/robot/target/twist', 10)



        # self.timer = self.create_timer(1, self.publish_robot_status)
        self.timer_odom = self.create_timer(0.2, self.publish_odom)
        # self.timer_batt = self.create_timer(15.0, self.update_info)
        # self.timer_batt = self.create_timer(0.2, self.decision_making)

    
    # def quaternion_from_yaw(self, yaw):
    #     q = Quaternion()
    #     q.z = math.sin(yaw / 2.0)
    #     q.w = math.cos(yaw / 2.0)
    #     return q
    def update_info(self):
        json_format = {
            'batt': self.batt,
        }
        try:
        # Send the POST request to upload the file
            response = requests.put(f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/vehicle/update_batt/{VEHICLE_NAME}', json=json_format)
        except requests.exceptions.ConnectionError as e:
                print('try reconnecting ...')
                time.sleep(3)



    def quaternion_from_yaw(self,roll, pitch, yaw):
        cy = math.cos(yaw*0.5)
        sy = math.sin(yaw*0.5)
        cp = math.cos(pitch*0.5)
        sp = math.sin(pitch*0.5)
        cr = math.cos(roll*0.5)
        sr = math.sin(roll *0.5)

        q = Quaternion()
        q.x = sr*cp*cy - cr*sp*sy #x
        q.y = cr*sp*cy + sr*cp*sy #y
        q.z = cr*cp*sy - sr*sp*cy #z
        q.w = cr*cp*cy + sr*sp*sy 
        return q

    # def prioty_node_cb(self, msg: Bool):
    #     self.priority_node_state = msg.data

    #     # print(self.priority_node_state)

    # def safety_cb(self, msg: Int8):
    #     self.decision_status = msg.data
    #     # print(self.decision_status)
    #     # if self.decision_status == 3 or self.decision_status == 21:
    #     #     self.decision_making()

    # def cmd_vel_cb(self, msg: TwistStamped):
        
        
    #     self.lin_x = msg.twist.linear.x
    #     self.ang_z = msg.twist.angular.z
    #     # print('nav vel')

    #     # self.decision_making()

    # def mode_state_cb(self, msg: Bool):
    #     self.mode_state = msg.data

    # def state_cb(self, msg: Bool):
    #     self.init_state = msg.data
  

    # def status_robot_cb(self, msg: Statusrobot):
    #     self.robot_batt = msg.battery
    #     self.batt = float(math.floor(((self.robot_batt- 21.0) /(29.0 - 21.0)) *100.0))
    #     self.robot_mode = msg.mode
    #     self.robot_emer = msg.emergency
        


    # def status_wheel_cb(self, msg: Wheelstatus):
    #     self.wheel_status_l = msg.left
    #     self.wheel_status_r = msg.right

        

    # def wheel_error_cb(self, msg: Wheelerrorcode):
    #     self.wheel_error_l = msg.left
    #     self.wheel_error_r = msg.right

    # def wheel_fb_cb(self, msg: Wheelrpm):
    #     self.wheel_rpm_l = msg.left
    #     self.wheel_rpm_r = msg.right

    def robot_twist_cb(self, msg: Twist):
        self.vx = msg.linear.x
        self.wz = msg.angular.x
        # print(self.vx, self.wz)
       
    
    # def publish_robot_status(self):

    #     msg = RobotStatus()

    #     msg.cmd_vel.linear.x = self.vx
    #     msg.cmd_vel.angular.z = self.wz
    #     msg.cmd_vel.linear.y = 0.0
    #     msg.cmd_vel.linear.z = 0.0
    #     msg.cmd_vel.angular.x = 0.0
    #     msg.cmd_vel.angular.y = 0.0

        
    #     if self.decision_status == 3:
    #         msg.obstacle = True
    #     else:
    #         msg.obstacle = False

        

    #     msg.battery = self.batt
    #     msg.mode = self.robot_mode

    #     msg.emergency = self.robot_emer

    #     msg.check_home = self.init_state


    #     msg.map_state = self.mode_state


    #     self.pub_all_state.publish(msg)

    # def decision_making(self):

    #     vel_msg = TW()

    #     target_vel = self.vx * 0.7
    #     # print(self.priority_node_state)

    #     if self.decision_status == 3 or self.priority_node_state == False:

    

    #         # print('Stop Scene')

    #         vel_msg.vx = 0.0
    #         vel_msg.wz = 0.0
    #         # vel_msg.wz = self.ang_z

    #         self.pub_twist.publish(vel_msg)

    #         update_new_alarm_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/alarm/create_alarm'

    #         obs_alarm = {'name': 'OB03', 'vehicle_name': 'turtle'}
    #         update_new_alarm = requests.post(update_new_alarm_url, json=obs_alarm)

    #     if self.decision_status == 21:

  
    #         # print('Slow Scene')
    #         # self.vx = abs(target_vel - self.accel*self.dt)

    #         vel_msg.vx = self.lin_x*0.4
    #         vel_msg.wz = self.ang_z

    #         self.pub_twist.publish(vel_msg)

    #         update_new_alarm_url = f'http://{MAIN_SERVER_IP}:{MAIN_SERVER_PORT}/alarm/create_alarm'

    #         obs_slow_alarm = {'name': 'OB04', 'vehicle_name': 'turtle'}
    #         update_new_alarm = requests.post(update_new_alarm_url, json=obs_slow_alarm)

    #     elif self.decision_status == 1 and self.priority_node_state:
    #         # print('else')
            

    #         vel_msg.vx = self.lin_x
    #         vel_msg.wz = self.ang_z

    #         self.pub_twist.publish(vel_msg)

    # def tf_scanner(self):
    #     current_time = self.get_clock().now()
    #     t = TransformStamped()

    #     t.header.stamp = current_time.to_msg()
    #     t.header.frame_id = "scanner_link"
    #     t.child_frame_id = "scanner_link2"
    #     t.transform.translation.x = -0.6
    #     t.transform.translation.y =  -0.4
    #     t.transform.translation.z = 0.0
    #     t.transform.rotation = self.quaternion_from_yaw(0,0,(166.3/180)*math.pi) 

    #     self.tf_broadcaster.sendTransform(t)
        
    # def odom_cb(self, msg: Odometry):
        
    #     self.x = msg.pose.pose.position.x
    #     self.y = msg.pose.pose.position.y
        
    #     self.qx = msg.pose.pose.orientation.x
    #     self.qy = msg.pose.pose.orientation.y
    #     self.qz = msg.pose.pose.orientation.z
    #     self.qw = msg.pose.pose.orientation.w
            

    def publish_odom(self):
        

        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time

        corrected_wz = self.wz * 1.147
        corrected_vx = self.vx *1.147

     
        delta_x = corrected_vx * dt * math.cos(self.theta)
        delta_y = corrected_vx * dt * math.sin(self.theta)
        delta_theta = corrected_wz * dt

        self.x += delta_x
        self.y += delta_y
        self.theta += delta_theta
        odom_msg = Odometry()
        odom_msg.header.stamp = current_time.to_msg()
        odom_msg.header.frame_id = "odom"
        odom_msg.child_frame_id = "base_link"

 
        odom_msg.pose.pose.position.x = self.x
        odom_msg.pose.pose.position.y = self.y
        odom_msg.pose.pose.position.z = 0.0
        odom_msg.pose.pose.orientation = self.quaternion_from_yaw(0, 0, self.theta)

      
        odom_msg.twist.twist.linear.x = corrected_vx
        odom_msg.twist.twist.linear.y = 0.0
        odom_msg.twist.twist.linear.z = 0.0
        odom_msg.twist.twist.angular.x = 0.0
        odom_msg.twist.twist.angular.y = 0.0
        odom_msg.twist.twist.angular.z = corrected_wz

        # print(odom_msg)

        self.pub_odom.publish(odom_msg)

        t = TransformStamped()
        t.header.stamp = current_time.to_msg()
        t.header.frame_id = "odom"
        t.child_frame_id = "base_link"
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y 
        t.transform.translation.z = 0.0
        q = self.quaternion_from_yaw(0, 0, self.theta)
        t.transform.rotation = q
        # t.transform.rotation.x = self.qx
        # t.transform.rotation.y = self.qy
        # t.transform.rotation.z = self.qz
        # t.transform.rotation.w = self.qw
        
        # print(t)
        self.tf_broadcaster.sendTransform(t)
        # print('broadcastttttt')

    # def publish_twist_robot(self):
    #     # self.get_logger().info(f'Sending velocity: linear.x = {self.lin_x}, angular.z = {self.ang_z}')
    #     vel_msg = TW()
    #     vel_msg.vx = self.lin_x
    #     vel_msg.wz = self.ang_z

    #     self.pub_twist.publish(vel_msg)


def main(args=None):
    rclpy.init(args=args)
    node = Remap_node()
    # node.main()

    try:
        rclpy.spin(node) # This replaces rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
