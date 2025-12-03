import rclpy
from rclpy.node import Node
from std_msgs.msg import Header
from nav_msgs.msg import Odometry, OccupancyGrid, Path
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage


class NavigationMonitor(Node):
    def __init__(self):
        super().__init__('navigation_monitor')

        self.topics_ready = {
            'amcl_pose': False,
            'odom': False,
            'tf': False,
            'scan': False,
            'map': False,
            'global_costmap': False,
            'local_costmap': False,
            'plan': False,
            'cmd_vel_nav': False,
            'target_twist': False
        }

        # Subscribers to check message arrival
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.cb_amcl, 10)
        self.create_subscription(Odometry, '/odom', self.cb_odom, 10)
        self.create_subscription(TFMessage, '/tf', self.cb_tf, 10)
        self.create_subscription(LaserScan, '/scan', self.cb_scan, 10)
        self.create_subscription(OccupancyGrid, '/map', self.cb_map, 10)
        self.create_subscription(OccupancyGrid, '/global_costmap/costmap_raw', self.cb_global_costmap, 10)
        self.create_subscription(OccupancyGrid, '/local_costmap/costmap_raw', self.cb_local_costmap, 10)
        self.create_subscription(Path, '/plan', self.cb_plan, 10)
        self.create_subscription(Twist, '/cmd_vel_nav', self.cb_cmd_vel_nav, 10)
        self.create_subscription(Twist, '/robot/target/twist', self.cb_target_twist, 10)

        # Periodic timer to evaluate state
        self.timer = self.create_timer(2.0, self.check_status)

    def cb_amcl(self, msg):
        self.topics_ready['amcl_pose'] = True

    def cb_odom(self, msg):
        self.topics_ready['odom'] = True

    def cb_tf(self, msg):
        self.topics_ready['tf'] = True

    def cb_scan(self, msg):
        self.topics_ready['scan'] = True

    def cb_map(self, msg):
        self.topics_ready['map'] = True

    def cb_global_costmap(self, msg):
        self.topics_ready['global_costmap'] = True

    def cb_local_costmap(self, msg):
        self.topics_ready['local_costmap'] = True

    def cb_plan(self, msg):
        self.topics_ready['plan'] = True

    def cb_cmd_vel_nav(self, msg):
        self.topics_ready['cmd_vel_nav'] = True

    def cb_target_twist(self, msg):
        self.topics_ready['target_twist'] = True

    def check_status(self):
        ready = all(self.topics_ready.values())
        if ready:
            self.get_logger().info('✅ Navigation system is READY.')
        else:
            self.get_logger().warn('⚠️ Navigation system is NOT ready. Missing topics:')
            for topic, status in self.topics_ready.items():
                if not status:
                    self.get_logger().warn(f'❌ {topic} not active')

def main(args=None):
    rclpy.init(args=args)
    node = NavigationMonitor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
