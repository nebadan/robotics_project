#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from std_msgs.msg import String, Bool
import math
import csv
import time
import os
import threading
import numpy as np

class MetricsLogger(Node):
    def __init__(self):
        super().__init__('metrics_logger')
        
        # Parameters
        self.declare_parameter('log_dir', '/home/neba/dev/ros2_ws/src/robotics_project/dynamic_path_planning/log')
        self.log_dir = self.get_parameter('log_dir').get_parameter_value().string_value
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
            
        # State
        self.is_logging = False
        self.current_scenario = "default"
        self.start_time = 0.0
        self.previous_pos = None
        self.total_distance = 0.0
        self.min_obstacle_dist = float('inf')
        self.velocities = []
        self.angular_velocities = []
        self.cmd_vels = []
        self.data_log = []
        
        # Subscriptions
        self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)
        self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        self.create_subscription(String, '/metrics/start_logging', self.start_logging_callback, 10)
        self.create_subscription(Bool, '/metrics/stop_logging', self.stop_logging_callback, 10)
        
        self.get_logger().info('Metrics Logger initialized')

    def start_logging_callback(self, msg):
        scenario_name = msg.data
        self.current_scenario = scenario_name
        self.is_logging = True
        self.start_time = self.get_clock().now().nanoseconds / 1e9
        self.previous_pos = None
        self.total_distance = 0.0
        self.min_obstacle_dist = float('inf')
        self.velocities = []
        self.angular_velocities = []
        self.cmd_vels = []
        self.data_log = []
        self.get_logger().info(f'Started logging for scenario: {scenario_name}')

    def stop_logging_callback(self, msg):
        if not self.is_logging:
            return
            
        self.is_logging = False
        duration = (self.get_clock().now().nanoseconds / 1e9) - self.start_time
        success = msg.data
        
        self.save_metrics(duration, success)
        self.get_logger().info(f'Stopped logging. Duration: {duration:.2f}s, Distance: {self.total_distance:.2f}m')

    def odom_callback(self, msg):
        if not self.is_logging:
            return
            
        # Calculate distance
        pos = msg.pose.pose.position
        if self.previous_pos:
            dx = pos.x - self.previous_pos.x
            dy = pos.y - self.previous_pos.y
            dist = math.sqrt(dx*dx + dy*dy)
            self.total_distance += dist
        self.previous_pos = pos
        
        # Log velocity
        v_linear = msg.twist.twist.linear.x
        v_angular = msg.twist.twist.angular.z
        self.velocities.append(abs(v_linear))
        self.angular_velocities.append(abs(v_angular))
        
        # Log data point
        self.data_log.append({
            'time': self.get_clock().now().nanoseconds / 1e9 - self.start_time,
            'x': pos.x,
            'y': pos.y,
            'v_lin': v_linear,
            'v_ang': v_angular,
            'min_obs_dist': self.min_obstacle_dist
        })

    def scan_callback(self, msg):
        if not self.is_logging:
            return
            
        # Filter valid ranges
        valid_ranges = [r for r in msg.ranges if msg.range_min < r < msg.range_max]
        if valid_ranges:
            curr_min = min(valid_ranges)
            if curr_min < self.min_obstacle_dist:
                self.min_obstacle_dist = curr_min

    def cmd_vel_callback(self, msg):
        if not self.is_logging:
            return
        self.cmd_vels.append(msg)

    def save_metrics(self, duration, success):
        # Calculate derived metrics
        avg_vel = sum(self.velocities) / len(self.velocities) if self.velocities else 0.0
        max_vel = max(self.velocities) if self.velocities else 0.0
        
        # Velocity smoothness (standard deviation of jerk approx)
        # Simple smoothness: std dev of velocity changes
        vel_diffs = np.diff(self.velocities) if len(self.velocities) > 1 else [0]
        smoothness = np.std(vel_diffs) if len(vel_diffs) > 0 else 0.0
        
        # Save summary
        summary_file = os.path.join(self.log_dir, 'summary_metrics.csv')
        write_header = not os.path.exists(summary_file)
        
        with open(summary_file, 'a', newline='') as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(['Scenario', 'Duration', 'Distance', 'AvgVelocity', 'MaxVelocity', 
                               'MinObstacleDist', 'Smoothness', 'Success'])
            writer.writerow([self.current_scenario, f"{duration:.4f}", f"{self.total_distance:.4f}", 
                           f"{avg_vel:.4f}", f"{max_vel:.4f}", f"{self.min_obstacle_dist:.4f}", 
                           f"{smoothness:.6f}", success])
                           
        # Save time-series data
        ts_file = os.path.join(self.log_dir, f'{self.current_scenario}_timeseries.csv')
        with open(ts_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Time', 'X', 'Y', 'V_Lin', 'V_Ang', 'MinObsDist'])
            for entry in self.data_log:
                writer.writerow([entry['time'], entry['x'], entry['y'], 
                               entry['v_lin'], entry['v_ang'], entry['min_obs_dist']])

def main(args=None):
    rclpy.init(args=args)
    node = MetricsLogger()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
