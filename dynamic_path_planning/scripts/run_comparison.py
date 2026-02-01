#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import String, Bool
import time
import argparse

def main():
    parser = argparse.ArgumentParser(description='Run comparison scenarios')
    parser.add_argument('--algorithm', type=str, default='mppi', help='Algorithm name for logging (mppi/teb)')
    args = parser.parse_args()
    
    rclpy.init()
    
    navigator = BasicNavigator()
    
    # helper to publish logging commands
    logging_node = rclpy.create_node('scenario_runner')
    start_pub = logging_node.create_publisher(String, '/metrics/start_logging', 10)
    stop_pub = logging_node.create_publisher(Bool, '/metrics/stop_logging', 10)
    
    # Wait for Nav2
    navigator.waitUntilNav2Active()
    
    # Scenarios: (name, start_x, start_y, start_yaw, goal_x, goal_y, goal_yaw)
    scenarios = [
        ("narrow_passage", 0.0, -2.0, 1.57, 0.0, 5.0, 1.57),
        ("zigzag_course", -5.0, 3.0, 1.57, -5.0, 9.0, 1.57),
        ("dynamic_crossing", 0.0, 0.0, 0.0, 6.0, 0.0, 0.0),
        ("pillars_weave", 3.0, 1.0, 1.57, 6.0, 5.0, 1.57)
    ]
    
    for name, sx, sy, syaw, gx, gy, gyaw in scenarios:
        scenario_id = f"{args.algorithm}_{name}"
        print(f"--- Starting Scenario: {scenario_id} ---")
        
        # Set initial pose
        initial_pose = PoseStamped()
        initial_pose.header.frame_id = 'map'
        initial_pose.header.stamp = navigator.get_clock().now().to_msg()
        initial_pose.pose.position.x = sx
        initial_pose.pose.position.y = sy
        initial_pose.pose.orientation.z = 0.0 # simplified yaw
        initial_pose.pose.orientation.w = 1.0 # simplified
        navigator.setInitialPose(initial_pose)
        
        # Log start
        msg = String()
        msg.data = scenario_id
        start_pub.publish(msg)
        time.sleep(0.5)
        
        # Send Goal
        goal_pose = PoseStamped()
        goal_pose.header.frame_id = 'map'
        goal_pose.header.stamp = navigator.get_clock().now().to_msg()
        goal_pose.pose.position.x = gx
        goal_pose.pose.position.y = gy
        goal_pose.pose.orientation.w = 1.0
        
        navigator.goToPose(goal_pose)
        
        i = 0
        while not navigator.isTaskComplete():
            i += 1
            feedback = navigator.getFeedback()
            if feedback and i % 5 == 0:
                print(f'Distance remaining: {feedback.distance_remaining:.2f} meters')
            
            # Timeout check?
            
        result = navigator.getResult()
        success = False
        if result == TaskResult.SUCCEEDED:
            print('Goal succeeded!')
            success = True
        elif result == TaskResult.CANCELED:
            print('Goal was canceled!')
        elif result == TaskResult.FAILED:
            print('Goal failed!')
            
        # Log stop
        stop_msg = Bool()
        stop_msg.data = success
        stop_pub.publish(stop_msg)
        time.sleep(2.0) # Wait for file write
        
    logging_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
