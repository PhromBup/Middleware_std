#!/usr/bin/env python3
import threading
import time
import sys, tty, termios

import rclpy
from rclpy.node import Node
from softwarepark_msgs.msg import Twist as TW
from geometry_msgs.msg import TwistStamped

class Test_velo(Node):
    def __init__(self):
        super().__init__('test_velo')

        self.vx = 0.0
        self.wz = 0.0

        self.sub_tw = self.create_subscription(TW, '/robot/target/twist', self.velo_cb, 10)

        self.pub_twist = self.create_publisher(TW, '/twist_test', 10)

        self.pub_timer = self.create_timer(0.1, self.pub_velo)


    def velo_cb(self, msg: TW):
        
        self.vx = msg.vx
        self.wz = msg.wz

    def pub_velo(self):

        vel_msg = TW()

        vel_msg.vx = self.vx
        vel_msg.wz = self.wz

        self.pub_twist.publish(vel_msg)

def main(args=None):
    rclpy.init(args=args)
    node = Test_velo()
    try:
        rclpy.spin(node)  
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()

