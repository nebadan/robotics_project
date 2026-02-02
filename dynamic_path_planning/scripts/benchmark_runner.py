#!/usr/bin/env python3
"""
Benchmark Runner for MPPI vs TEB Comparison
Runs 5 trials for each planner and logs results to CSV
"""
import rclpy
from rclpy.node import Node
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import String, Bool
import time
import argparse
import os

NUM_TRIALS = 5

def create_pose(navigator, x, y, yaw=0.0):
    """Create a PoseStamped message"""
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = float(x)
    pose.pose.position.y = float(y)
    pose.pose.position.z = 0.0
    # Simple yaw to quaternion (only z rotation)
    import math
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose

def main():
    parser = argparse.ArgumentParser(description='Run benchmark trials for MPPI/TEB comparison')
    parser.add_argument('--algorithm', type=str, required=True, choices=['mppi', 'teb'],
                       help='Algorithm to benchmark (mppi or teb)')
    parser.add_argument('--trials', type=int, default=NUM_TRIALS, 
                       help=f'Number of trials to run (default: {NUM_TRIALS})')
    args = parser.parse_args()
    
    rclpy.init()
    
    navigator = BasicNavigator()
    
    # Create helper node for logging commands
    logging_node = rclpy.create_node('benchmark_runner')
    start_pub = logging_node.create_publisher(String, '/metrics/start_logging', 10)
    stop_pub = logging_node.create_publisher(Bool, '/metrics/stop_logging', 10)
    
    # Wait for Nav2 to be active (bypass AMCL check as we use static TF)
    print(f"Waiting for Nav2 to become active...")
    navigator.waitUntilNav2Active(localizer='')
    print(f"Nav2 is active. Starting {args.algorithm.upper()} benchmark with {args.trials} trials.")
    
    # Test scenario: Navigate from start to goal while avoiding pedestrian
    # Start: (-4, -4), Goal: (4, 4)
    start_x, start_y = -4.0, -4.0
    goal_x, goal_y = 4.0, 4.0
    
    results = []
    
    for trial in range(1, args.trials + 1):
        scenario_id = f"{args.algorithm}_dynamic_test_trial{trial}"
        print(f"\n{'='*50}")
        print(f"Starting Trial {trial}/{args.trials}: {scenario_id}")
        print(f"{'='*50}")
        
        # Set initial pose
        initial_pose = create_pose(navigator, start_x, start_y, 0.0)
        navigator.setInitialPose(initial_pose)
        time.sleep(2.0)  # Wait for localization
        
        # Start logging
        msg = String()
        msg.data = scenario_id
        start_pub.publish(msg)
        time.sleep(0.5)
        
        # Send goal
        goal_pose = create_pose(navigator, goal_x, goal_y, 0.0)
        
        trial_start = time.time()
        navigator.goToPose(goal_pose)
        
        # Monitor progress
        i = 0
        while not navigator.isTaskComplete():
            i += 1
            feedback = navigator.getFeedback()
            if feedback and i % 10 == 0:
                print(f'  Distance remaining: {feedback.distance_remaining:.2f}m')
            time.sleep(0.1)
            
            # Timeout check (60 seconds max)
            if time.time() - trial_start > 60.0:
                print(f"  Trial {trial} TIMEOUT!")
                navigator.cancelTask()
                break
        
        trial_duration = time.time() - trial_start
        
        # Get result
        result = navigator.getResult()
        success = False
        if result == TaskResult.SUCCEEDED:
            print(f'  Trial {trial} SUCCEEDED in {trial_duration:.2f}s')
            success = True
        elif result == TaskResult.CANCELED:
            print(f'  Trial {trial} CANCELED')
        elif result == TaskResult.FAILED:
            print(f'  Trial {trial} FAILED')
        
        results.append({
            'trial': trial,
            'success': success,
            'duration': trial_duration
        })
        
        # Stop logging
        stop_msg = Bool()
        stop_msg.data = success
        stop_pub.publish(stop_msg)
        time.sleep(2.0)  # Wait for file write
        
        # Reset robot position for next trial
        print(f"  Resetting for next trial...")
        time.sleep(3.0)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"BENCHMARK COMPLETE: {args.algorithm.upper()}")
    print(f"{'='*60}")
    successful = sum(1 for r in results if r['success'])
    avg_duration = sum(r['duration'] for r in results if r['success']) / max(successful, 1)
    print(f"Success Rate: {successful}/{args.trials} ({100*successful/args.trials:.1f}%)")
    print(f"Average Duration (successful): {avg_duration:.2f}s")
    print(f"\nResults saved to: dynamic_path_planning/log/benchmark_results.csv")
    
    logging_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
