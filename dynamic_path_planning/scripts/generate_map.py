#!/usr/bin/env python3
"""
Generate a static map (PGM) that matches the Gazebo world for Nav2.
This script creates a map with walls and static obstacles matching dynamic_obstacles.sdf

Map size: 16x16m (world from -8 to 8 in X and Y)
Resolution: 0.05m per pixel (320x320 pixels)
"""

import numpy as np
from PIL import Image
import os


def main():
    # Map parameters matching the Gazebo world
    world_size = 16.0  # meters (from -8 to 8)
    resolution = 0.05  # meters per pixel
    map_size = int(world_size / resolution)  # 320 pixels
    
    # Origin in world coordinates (bottom-left corner of the map)
    origin_x = -8.0
    origin_y = -8.0
    
    # Create empty map (255 = free space, 0 = occupied, 205 = unknown)
    map_data = np.ones((map_size, map_size), dtype=np.uint8) * 254  # Free space
    
    def world_to_pixel(wx, wy):
        """Convert world coordinates to pixel coordinates."""
        px = int((wx - origin_x) / resolution)
        py = int((wy - origin_y) / resolution)
        return px, py
    
    def draw_box(cx, cy, width, height, yaw=0):
        """Draw a filled box obstacle on the map."""
        import math
        # For simplicity, handle axis-aligned boxes and rotated boxes
        half_w = width / 2.0
        half_h = height / 2.0
        
        if abs(yaw) < 0.01 or abs(yaw - 3.14159) < 0.01:
            # Axis-aligned box
            for wx in np.arange(cx - half_w, cx + half_w, resolution):
                for wy in np.arange(cy - half_h, cy + half_h, resolution):
                    px, py = world_to_pixel(wx, wy)
                    if 0 <= px < map_size and 0 <= py < map_size:
                        map_data[map_size - 1 - py, px] = 0
        else:
            # Rotated box - use bounding box approximation
            cos_yaw = math.cos(yaw)
            sin_yaw = math.sin(yaw)
            for lx in np.arange(-half_w, half_w, resolution):
                for ly in np.arange(-half_h, half_h, resolution):
                    wx = cx + lx * cos_yaw - ly * sin_yaw
                    wy = cy + lx * sin_yaw + ly * cos_yaw
                    px, py = world_to_pixel(wx, wy)
                    if 0 <= px < map_size and 0 <= py < map_size:
                        map_data[map_size - 1 - py, px] = 0
    
    def draw_cylinder(cx, cy, radius):
        """Draw a filled cylinder obstacle on the map."""
        for wx in np.arange(cx - radius, cx + radius, resolution):
            for wy in np.arange(cy - radius, cy + radius, resolution):
                if (wx - cx)**2 + (wy - cy)**2 <= radius**2:
                    px, py = world_to_pixel(wx, wy)
                    if 0 <= px < map_size and 0 <= py < map_size:
                        map_data[map_size - 1 - py, px] = 0
    
    # ====== DRAW STATIC OBSTACLES ======
    
    # Outer Walls (16x16m box)
    wall_thickness = 0.2
    
    # Wall North: pose(0, 8), size(16, 0.2)
    draw_box(0, 8, 16, wall_thickness)
    
    # Wall South: pose(0, -8), size(16, 0.2)
    draw_box(0, -8, 16, wall_thickness)
    
    # Wall East: pose(8, 0), size(0.2, 16)
    draw_box(8, 0, wall_thickness, 16)
    
    # Wall West: pose(-8, 0), size(0.2, 16)
    draw_box(-8, 0, wall_thickness, 16)
    
    # Zone 1: Narrow Passage
    # narrow_passage_left: pose(0, 3), size(4, 0.2)
    draw_box(0, 3, 4, 0.2)
    
    # narrow_passage_right: pose(0, 1.5), size(4, 0.2)
    draw_box(0, 1.5, 4, 0.2)
    
    # Zone 2: Zigzag Corridor
    # zigzag_1: pose(-5, 5), size(2, 0.5), yaw=0.785
    draw_box(-5, 5, 2, 0.5, 0.785)
    
    # zigzag_2: pose(-3, 6.5), size(2, 0.5), yaw=-0.785
    draw_box(-3, 6.5, 2, 0.5, -0.785)
    
    # zigzag_3: pose(-5, 8), size(2, 0.5), yaw=0.785 (near wall, might overlap)
    # Note: This one is near the wall, so it might be partially visible
    
    # Zone 3: Circular Pillars
    # pillar_1: pose(4, 4), radius=0.3
    draw_cylinder(4, 4, 0.3)
    
    # pillar_2: pose(5.5, 3), radius=0.3
    draw_cylinder(5.5, 3, 0.3)
    
    # pillar_3: pose(4, 2), radius=0.3
    draw_cylinder(4, 2, 0.3)
    
    # Zone 4: L-Shape Obstacle
    # l_shape_part1: pose(4, -4), size(4, 0.3)
    draw_box(4, -4, 4, 0.3)
    
    # l_shape_part2: pose(2, -5), size(0.3, 2)
    draw_box(2, -5, 0.3, 2)
    
    # Get the script directory to find the maps folder
    script_dir = os.path.dirname(os.path.abspath(__file__))
    package_dir = os.path.dirname(script_dir)
    maps_dir = os.path.join(package_dir, 'maps')
    
    # Save as PGM
    pgm_path = os.path.join(maps_dir, 'map.pgm')
    img = Image.fromarray(map_data)
    img.save(pgm_path)
    print(f"Map saved to: {pgm_path}")
    
    # Update YAML file
    yaml_content = f"""image: map.pgm
mode: trinary
resolution: {resolution}
origin: [{origin_x}, {origin_y}, 0.0]
negate: 0
occupied_thresh: 0.65
free_thresh: 0.25
"""
    yaml_path = os.path.join(maps_dir, 'map.yaml')
    with open(yaml_path, 'w') as f:
        f.write(yaml_content)
    print(f"YAML saved to: {yaml_path}")
    
    print(f"\nMap generated successfully!")
    print(f"  - Size: {map_size}x{map_size} pixels ({world_size}x{world_size} meters)")
    print(f"  - Resolution: {resolution} m/pixel")
    print(f"  - Origin: ({origin_x}, {origin_y})")


if __name__ == '__main__':
    main()
