#!/usr/bin/env python3
import threading
import time
import sys, tty, termios

import rclpy
from rclpy.node import Node
from softwarepark_msgs.msg import Twist as TW
from geometry_msgs.msg import TwistStamped

class TeleopKeyboard(Node):
    def __init__(self):
        super().__init__('teleop_keyboard')

        # ---- Parameters ----
        self.declare_parameter('rate', 50.0)       
        self.declare_parameter('vx_step', 0.2)       
        self.declare_parameter('wz_step', 0.2)
        self.declare_parameter('vx_max', 0.5)
        self.declare_parameter('wz_max', 0.5)
        self.declare_parameter('stop_timeout_ms', 500)  

        self.rate = float(self.get_parameter('rate').value)
        self.vx_step = float(self.get_parameter('vx_step').value)
        self.wz_step = float(self.get_parameter('wz_step').value)
        self.vx_max = float(self.get_parameter('vx_max').value)
        self.wz_max = float(self.get_parameter('wz_max').value)
        self.stop_timeout_ms = int(self.get_parameter('stop_timeout_ms').value)

        self.pub_tw = self.create_publisher(TW, '/robot/target/twist', 10)
        self.pub_cmd = self.create_publisher(TwistStamped, '/cmd_vel_nav', 10)

        self.cmd_vx = 0.0
        self.cmd_wz = 0.0
        self._lock = threading.Lock()
        self._last_key_ts = time.time()

        self.timer = self.create_timer(1.0 / self.rate, self._on_timer)

        self._stop_event = threading.Event()
        self._kb_thread = threading.Thread(target=self._keyboard_loop, daemon=True)
        self._kb_thread.start()

        self.get_logger().info(
            f"Teleop started at {self.rate:.1f} Hz. Use WASD to move, SPACE to stop, Q to quit."
        )

    def _on_timer(self):
        if (time.time() - self._last_key_ts) * 1000.0 > self.stop_timeout_ms:
            with self._lock:
                self.cmd_vx = 0.0
                self.cmd_wz = 0.0

        with self._lock:
            vx = self.cmd_vx
            wz = self.cmd_wz

        msg_m = TW()
        msg_m.vx = float(vx)
        msg_m.wz = float(wz)
        self.pub_tw.publish(msg_m)

        msg = TwistStamped()
        msg.twist.linear.x = float(vx)
        msg.twist.angular.z = float(wz)
        self.pub_cmd.publish(msg)

    def _keyboard_loop(self):
        while not self._stop_event.is_set():
            key = self._get_key()
            if key is None:
                continue

            with self._lock:
                if key == 'w':
                    self.cmd_vx = min(self.cmd_vx + self.vx_step, self.vx_max)
                elif key == 's':
                    self.cmd_vx = max(self.cmd_vx - self.vx_step, -self.vx_max)
                elif key == 'a':
                    self.cmd_wz = min(self.cmd_wz + self.wz_step, self.wz_max)
                elif key == 'd':
                    self.cmd_wz = max(self.cmd_wz - self.wz_step, -self.wz_max)
                elif key == ' ':
                    self.cmd_vx = 0.0
                    self.cmd_wz = 0.0
                elif key in ('q', 'Q'):
                    self._stop_event.set()
                    rclpy.shutdown()
                    break

                self._last_key_ts = time.time()

    def _get_key(self):
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            return ch
        except Exception:
            return None
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

def main(args=None):
    rclpy.init(args=args)
    node = TeleopKeyboard()
    try:
        rclpy.spin(node)  
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
