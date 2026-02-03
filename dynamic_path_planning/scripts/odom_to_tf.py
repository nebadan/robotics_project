#!/usr/bin/env python3
"""Node to convert ground truth pose to TF transforms.

Uses Gazebo's Pose Publisher plugin for ground truth position,
eliminating odometry drift.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped, Pose
from tf2_ros import TransformBroadcaster


class GroundTruthToTF(Node):
    """Converts ground truth pose from Gazebo to TF transforms."""

    def __init__(self):
        super().__init__('odom_to_tf')
        
        # Robot spawn position in world coordinates
        self.spawn_x = -6.0
        self.spawn_y = 6.0
        
        # Create TF broadcaster
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Subscribe to ground truth pose from Gazebo
        # The Pose Publisher plugin publishes to /model/<model_name>/pose
        self.pose_sub = self.create_subscription(
            Pose,
            '/model/diff_drive_robot/pose',
            self.pose_callback,
            10
        )
        
        self.get_logger().info('GroundTruthToTF node started - using ground truth pose')

    def pose_callback(self, msg: Pose):
        """Convert ground truth pose to TF transform."""
        t = TransformStamped()
        
        # Use current time for the transform
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_footprint'
        
        # The ground truth pose is in WORLD coordinates
        # We need to convert to odom frame (relative to spawn position)
        # odom frame origin is at spawn position (-6, 6)
        # So: odom_pose = world_pose - spawn_pose
        t.transform.translation.x = msg.position.x - self.spawn_x
        t.transform.translation.y = msg.position.y - self.spawn_y
        t.transform.translation.z = msg.position.z
        
        # Rotation from ground truth pose
        t.transform.rotation = msg.orientation
        
        # Broadcast the transform
        self.tf_broadcaster.sendTransform(t)


def main(args=None):
    rclpy.init(args=args)
    node = GroundTruthToTF()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
