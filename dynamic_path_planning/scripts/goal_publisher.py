#!/usr/bin/env python3
"""Goal publisher node for testing navigation."""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import sys


class GoalPublisher(Node):
    """Node to publish navigation goals."""

    def __init__(self):
        super().__init__('goal_publisher')
        
        self.navigator = BasicNavigator()
        
        # Wait for Nav2 to be active
        self.get_logger().info('Waiting for Nav2 to become active...')
        self.navigator.waitUntilNav2Active()
        self.get_logger().info('Nav2 is active!')

    def go_to_pose(self, x: float, y: float, yaw: float = 0.0):
        """Navigate to a specific pose."""
        goal_pose = PoseStamped()
        goal_pose.header.frame_id = 'map'
        goal_pose.header.stamp = self.navigator.get_clock().now().to_msg()
        goal_pose.pose.position.x = x
        goal_pose.pose.position.y = y
        goal_pose.pose.position.z = 0.0
        
        # Convert yaw to quaternion (simplified for z-axis rotation only)
        import math
        goal_pose.pose.orientation.x = 0.0
        goal_pose.pose.orientation.y = 0.0
        goal_pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal_pose.pose.orientation.w = math.cos(yaw / 2.0)
        
        self.get_logger().info(f'Navigating to: x={x}, y={y}, yaw={yaw}')
        self.navigator.goToPose(goal_pose)
        
        # Monitor progress
        while not self.navigator.isTaskComplete():
            feedback = self.navigator.getFeedback()
            if feedback:
                distance = feedback.distance_remaining
                self.get_logger().info(f'Distance remaining: {distance:.2f}m')
        
        # Check result
        result = self.navigator.getResult()
        if result == TaskResult.SUCCEEDED:
            self.get_logger().info('Goal reached successfully!')
            return True
        elif result == TaskResult.CANCELED:
            self.get_logger().warn('Goal was canceled!')
            return False
        elif result == TaskResult.FAILED:
            self.get_logger().error('Goal failed!')
            return False
        return False

    def go_through_waypoints(self):
        """Navigate through a series of waypoints that test static and dynamic obstacle avoidance."""
        waypoints = [
            # Start near origin, navigate to far corner (requires turns around buildings)
            (5.0, 5.0, 0.0),    # First goal - upper right area
            (-5.0, 5.0, 3.14),  # Second goal - upper left area
            (5.0, -5.0, 0.0),   # Third goal - lower right area
        ]
        
        for i, (x, y, yaw) in enumerate(waypoints):
            self.get_logger().info(f'=== Waypoint {i+1}/{len(waypoints)} ===')
            success = self.go_to_pose(x, y, yaw)
            if not success:
                self.get_logger().error(f'Failed to reach waypoint {i+1}')
                break
            self.get_logger().info(f'Completed waypoint {i+1}')


def main(args=None):
    rclpy.init(args=args)
    
    goal_publisher = GoalPublisher()
    
    # Parse command line arguments
    if len(sys.argv) >= 3:
        # Single goal mode: goal_publisher.py x y [yaw]
        x = float(sys.argv[1])
        y = float(sys.argv[2])
        yaw = float(sys.argv[3]) if len(sys.argv) >= 4 else 0.0
        goal_publisher.go_to_pose(x, y, yaw)
    else:
        # Waypoint mode: navigate through predefined waypoints
        goal_publisher.go_through_waypoints()
    
    goal_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
