#!/usr/bin/env python3
"""
Enhanced Metrics Logger for MPPI vs TEB Comparison
Logs: planning_time_ms, distance_to_pedestrian_min, total_path_length, angular_jitter_rad
"""
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry, Path
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist, PoseStamped
from std_msgs.msg import String, Bool
import math
import csv
import time
import os
import numpy as np

# Try to import psutil for CPU monitoring (optional)
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# Try to import teb_msgs (optional - only available when TEB is installed)
try:
    from teb_msgs.msg import FeedbackMsg
    HAS_TEB_MSGS = True
except ImportError:
    HAS_TEB_MSGS = False

class MetricsLogger(Node):
    def __init__(self):
        super().__init__('metrics_logger')
        
        # Parameters - use explicit path that works reliably
        # First try to find the source directory, fallback to home folder
        home_dir = os.path.expanduser('~')
        possible_paths = [
            os.path.join(home_dir, 'robotics_project', 'dynamic_path_planning', 'log'),
            os.path.join(home_dir, 'ros2_ws', 'src', 'dynamic_path_planning', 'log'),
            '/tmp/dynamic_path_planning_logs'
        ]
        
        default_log_dir = possible_paths[0]  # Primary default
        for path in possible_paths:
            parent = os.path.dirname(path)
            if os.path.exists(parent):
                default_log_dir = path
                break
        
        self.declare_parameter('log_dir', default_log_dir)
        self.log_dir = self.get_parameter('log_dir').get_parameter_value().string_value
        
        # Always try to create the log directory
        try:
            os.makedirs(self.log_dir, exist_ok=True)
            self.get_logger().info(f'Log directory: {self.log_dir}')
        except Exception as e:
            self.get_logger().error(f'Failed to create log directory {self.log_dir}: {e}')
            # Fallback to /tmp
            self.log_dir = '/tmp/dynamic_path_planning_logs'
            os.makedirs(self.log_dir, exist_ok=True)
            self.get_logger().warn(f'Using fallback log directory: {self.log_dir}')
            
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
        
        # New metrics for requirements
        self.planning_times_ms = []
        self.last_plan_time = None
        self.cpu_samples = []
        
        # Subscriptions
        self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)
        self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        self.create_subscription(String, '/metrics/start_logging', self.start_logging_callback, 10)
        self.create_subscription(Bool, '/metrics/stop_logging', self.stop_logging_callback, 10)
        self.create_subscription(Path, '/plan', self.plan_callback, 10)  # Global plan
        self.create_subscription(Path, '/local_plan', self.local_plan_callback, 10)  # Local plan
        
        # Try to subscribe to TEB feedback (if available)
        try:
            self.create_subscription(FeedbackMsg, '/teb_feedback', self.teb_feedback_callback, 10)
        except Exception:
            self.get_logger().warn('TEB feedback topic not available')
        
        # CPU monitoring timer
        self.cpu_timer = self.create_timer(0.5, self.sample_cpu)
        
        self.get_logger().info('Enhanced Metrics Logger initialized')

    def sample_cpu(self):
        if self.is_logging and HAS_PSUTIL:
            try:
                self.cpu_samples.append(psutil.cpu_percent())
            except Exception:
                pass  # Ignore CPU sampling errors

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
        self.planning_times_ms = []
        self.last_plan_time = None
        self.cpu_samples = []
        self.get_logger().info(f'Started logging for scenario: {scenario_name}')

    def stop_logging_callback(self, msg):
        if not self.is_logging:
            self.get_logger().warn('Stop logging called but logging was not active')
            return
            
        self.is_logging = False
        duration = (self.get_clock().now().nanoseconds / 1e9) - self.start_time
        success = msg.data
        
        try:
            self.save_metrics(duration, success)
            self.get_logger().info(f'Stopped logging. Duration: {duration:.2f}s, Distance: {self.total_distance:.2f}m')
            self.get_logger().info(f'Results saved to: {self.log_dir}/benchmark_results.csv')
        except Exception as e:
            self.get_logger().error(f'Failed to save metrics: {e}')
            import traceback
            self.get_logger().error(traceback.format_exc())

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
        self.angular_velocities.append(v_angular)  # Keep sign for jitter calc
        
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

    def plan_callback(self, msg):
        """Track when global plan is received for planning time approximation"""
        if not self.is_logging:
            return
        current_time = self.get_clock().now().nanoseconds / 1e6  # ms
        if self.last_plan_time is not None:
            planning_time = current_time - self.last_plan_time
            if planning_time > 0 and planning_time < 5000:  # Filter outliers
                self.planning_times_ms.append(planning_time)
        self.last_plan_time = current_time

    def local_plan_callback(self, msg):
        """Track local plan updates"""
        if not self.is_logging:
            return
        current_time = self.get_clock().now().nanoseconds / 1e6
        if self.last_plan_time is not None:
            planning_time = current_time - self.last_plan_time
            if planning_time > 0 and planning_time < 1000:
                self.planning_times_ms.append(planning_time)
        self.last_plan_time = current_time

    def teb_feedback_callback(self, msg):
        """TEB-specific feedback for accurate planning time"""
        if not self.is_logging:
            return
        # TEB feedback contains timing info
        pass  # Implement if TEB feedback structure is known

    def calculate_angular_jitter(self):
        """Calculate angular jitter (rad) as std of angular velocity changes"""
        if len(self.angular_velocities) < 3:
            return 0.0
        # Angular jitter = std of second derivative of angular velocity
        ang_vel_arr = np.array(self.angular_velocities)
        ang_accel = np.diff(ang_vel_arr)
        jitter = np.std(ang_accel)
        return jitter

    def save_metrics(self, duration, success):
        # Calculate derived metrics
        avg_vel = sum(self.velocities) / len(self.velocities) if self.velocities else 0.0
        max_vel = max(self.velocities) if self.velocities else 0.0
        
        # Velocity smoothness (standard deviation of velocity changes)
        vel_diffs = np.diff(self.velocities) if len(self.velocities) > 1 else [0]
        smoothness = np.std(vel_diffs) if len(vel_diffs) > 0 else 0.0
        
        # Angular jitter
        angular_jitter = self.calculate_angular_jitter()
        
        # Planning time
        avg_planning_time = np.mean(self.planning_times_ms) if self.planning_times_ms else 0.0
        
        # CPU usage
        avg_cpu = np.mean(self.cpu_samples) if self.cpu_samples else 0.0
        max_cpu = max(self.cpu_samples) if self.cpu_samples else 0.0
        
        # Ensure log directory exists
        os.makedirs(self.log_dir, exist_ok=True)
        
        # Save summary to CSV (required format)
        summary_file = os.path.join(self.log_dir, 'benchmark_results.csv')
        write_header = not os.path.exists(summary_file)
        
        self.get_logger().info(f'Writing to: {summary_file}')
        
        with open(summary_file, 'a', newline='') as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(['Scenario', 'Algorithm', 'Trial', 'planning_time_ms', 
                               'distance_to_pedestrian_min', 'total_path_length', 
                               'angular_jitter_rad', 'time_to_goal', 'avg_cpu_percent',
                               'max_cpu_percent', 'success'])
            
            # Parse algorithm and trial from scenario name (format: algorithm_scenario_trial)
            parts = self.current_scenario.split('_')
            algorithm = parts[0] if parts else 'unknown'
            trial = parts[-1] if len(parts) > 1 and parts[-1].isdigit() else '1'
            
            writer.writerow([self.current_scenario, algorithm, trial, 
                           f"{avg_planning_time:.2f}", 
                           f"{self.min_obstacle_dist:.4f}", 
                           f"{self.total_distance:.4f}", 
                           f"{angular_jitter:.6f}",
                           f"{duration:.4f}",
                           f"{avg_cpu:.2f}",
                           f"{max_cpu:.2f}",
                           success])
        
        self.get_logger().info(f'Summary metrics saved successfully')
                           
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
