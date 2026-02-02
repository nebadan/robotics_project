# MPPI vs DWB Algorithm Evaluation Guide

This guide provides step-by-step instructions for evaluating the **Model Predictive Path Integral (MPPI)** and **Dynamic Window Approach (DWB)** algorithms for navigation and path planning in dynamic environments with moving obstacles.

> **Note**: TEB (Timed Elastic Band) is not available in ROS 2 Jazzy repositories. DWB is used as an alternative for comparison.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Project Overview](#project-overview)
3. [Step-by-Step Evaluation](#step-by-step-evaluation)
4. [Understanding the Metrics](#understanding-the-metrics)
5. [Analyzing Results](#analyzing-results)
6. [Report Generation](#report-generation)

---

## Prerequisites

### 1. Build the Package
```bash
cd ~/robotics_project
source /opt/ros/jazzy/setup.bash
colcon build --packages-select dynamic_path_planning --symlink-install
source install/setup.bash
```

### 2. Install Required Dependencies
```bash
# Core Nav2 dependencies
sudo apt install ros-jazzy-navigation2 ros-jazzy-nav2-bringup

# MPPI Controller
sudo apt install ros-jazzy-nav2-mppi-controller

# DWB Controller (Dynamic Window Approach)
sudo apt install ros-jazzy-nav2-dwb-controller

# Python dependencies for metrics
pip3 install numpy psutil
```

---

## Project Overview

### Algorithms Being Compared

| Algorithm | Description | Type | Strengths |
|-----------|-------------|------|-----------|
| **MPPI** | Model Predictive Path Integral | Sampling-based predictive control | Handles uncertainty, good in dynamic environments, parallel sampling |
| **DWB** | Dynamic Window Approach | Optimization-based velocity space search | Classic approach, deterministic, smooth trajectories, well-tested |

### Key Differences

| Aspect | MPPI | DWB |
|--------|------|-----|
| **Approach** | Samples many trajectories, weights by cost | Searches velocity space with critics |
| **Computation** | Parallel sampling (GPU-friendly) | Sequential optimization |
| **Dynamic Obstacles** | Predictive handling | Reactive avoidance |
| **Tuning** | Cost weights, batch size, time steps | Critic scales, velocity samples |

### Test Environment
- **World Size**: 16m x 16m bounded area
- **Static Obstacles**: Walls, narrow passages, zigzag corridor, circular pillars, L-shaped obstacles
- **Dynamic Obstacles**: 4 pedestrians with different movement patterns
  - Horizontal walker
  - Vertical walker
  - Diagonal fast walker
  - Square patrol pattern

---

## Step-by-Step Evaluation

### Step 1: Launch the Simulation Environment

**Terminal 1** - Start Gazebo simulation:
```bash
cd ~/robotics_project
source install/setup.bash
ros2 launch dynamic_path_planning simulation.launch.py
```

Wait until Gazebo is fully loaded and you can see the robot and pedestrians.

### Step 2: Start Navigation Stack with MPPI

**Terminal 2** - Launch Nav2 with MPPI controller:
```bash
cd ~/robotics_project
source install/setup.bash
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=mppi
```

Wait until you see:
```
[lifecycle_manager]: Managed nodes are active
```

### Step 3: Start the Metrics Logger

**Terminal 3** - Run the metrics logger:
```bash
cd ~/robotics_project
source install/setup.bash
ros2 run dynamic_path_planning metrics_logger.py
```

You should see:
```
[INFO] Log directory: /home/yonas-t/robotics_project/dynamic_path_planning/log
[INFO] Enhanced Metrics Logger initialized
```

### Step 4: Run Automated Benchmark (Option A - Recommended)

**Terminal 4** - Run the benchmark script:
```bash
cd ~/robotics_project
source install/setup.bash

# Run 5 trials with MPPI
ros2 run dynamic_path_planning benchmark_runner.py --algorithm mppi --trials 5
```

Wait for all trials to complete. Results will be saved to:
`~/robotics_project/dynamic_path_planning/log/benchmark_results.csv`

### Step 5: Switch to DWB and Repeat

Kill the navigation stack (Ctrl+C in Terminal 2), then restart with DWB:

**Terminal 2**:
```bash
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=dwb
```

**Terminal 4** - Run DWB benchmark:
```bash
ros2 run dynamic_path_planning benchmark_runner.py --algorithm dwb --trials 5
```

### Manual Testing (Option B)

If you prefer manual testing, you can use RViz to send goals:

1. Open RViz (it starts automatically with simulation)
2. Use the **2D Goal Pose** tool (green arrow in toolbar)
3. Click on the map to set a navigation goal
4. Observe the robot navigating

To manually log metrics:
```bash
# Start logging (in a new terminal)
ros2 topic pub -1 /metrics/start_logging std_msgs/msg/String "{data: 'mppi_manual_test_1'}"

# ... let robot navigate to goal ...

# Stop logging (success=true)
ros2 topic pub -1 /metrics/stop_logging std_msgs/msg/Bool "{data: true}"
```

---

## Understanding the Metrics

The metrics logger captures the following data:

### Primary Metrics (Per Trial)

| Metric | Description | Unit | Good Values |
|--------|-------------|------|-------------|
| `planning_time_ms` | Average time to compute local plan | milliseconds | Lower is better (< 100ms) |
| `distance_to_pedestrian_min` | Minimum distance to any obstacle during navigation | meters | Higher is safer (> 0.3m) |
| `total_path_length` | Total distance traveled by robot | meters | Lower is more efficient |
| `angular_jitter_rad` | Measure of rotational oscillation | radians | Lower is smoother (< 0.1) |
| `time_to_goal` | Total navigation time | seconds | Lower is faster |
| `avg_cpu_percent` | Average CPU usage during navigation | percent | Lower is more efficient |
| `success` | Whether goal was reached | boolean | True is better |

### Time-Series Data (Logged per trial)

For each trial, a detailed time-series file is created with columns:
- `Time` - Timestamp from trial start
- `X`, `Y` - Robot position
- `V_Lin` - Linear velocity
- `V_Ang` - Angular velocity
- `MinObsDist` - Current minimum obstacle distance

---

## Analyzing Results

### Output Files Location
All results are saved to: `~/robotics_project/dynamic_path_planning/log/`

- `benchmark_results.csv` - Summary of all trials
- `{scenario}_timeseries.csv` - Detailed trajectory data per trial
- `evaluation_report.md` - Generated comparison report
- `plots/` - Visualization charts

### Generating Analysis Report

Run the analysis script:
```bash
cd ~/robotics_project
source install/setup.bash
ros2 run dynamic_path_planning analyze_metrics.py
```

This generates:
- Box plot comparisons
- Trial-by-trial performance graphs
- Markdown report with statistics

### Manual Analysis with Python

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load results
df = pd.read_csv('~/robotics_project/dynamic_path_planning/log/benchmark_results.csv')

# Separate by algorithm
mppi = df[df['Algorithm'] == 'mppi']
dwb = df[df['Algorithm'] == 'dwb']

# Compare metrics
print("=== MPPI vs DWB Comparison ===")
print(f"MPPI Success Rate: {mppi['success'].mean()*100:.1f}%")
print(f"DWB Success Rate: {dwb['success'].mean()*100:.1f}%")
print(f"\nMPPI Avg Path Length: {mppi['total_path_length'].mean():.2f}m")
print(f"DWB Avg Path Length: {dwb['total_path_length'].mean():.2f}m")
print(f"\nMPPI Avg Planning Time: {mppi['planning_time_ms'].mean():.2f}ms")
print(f"DWB Avg Planning Time: {dwb['planning_time_ms'].mean():.2f}ms")
print(f"\nMPPI Min Obstacle Distance: {mppi['distance_to_pedestrian_min'].mean():.3f}m")
print(f"DWB Min Obstacle Distance: {dwb['distance_to_pedestrian_min'].mean():.3f}m")
```

---

## Quick Reference Commands

```bash
# Build project
cd ~/robotics_project && colcon build --packages-select dynamic_path_planning

# Launch simulation
ros2 launch dynamic_path_planning simulation.launch.py

# Launch navigation (MPPI)
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=mppi

# Launch navigation (DWB)
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=dwb

# Run metrics logger
ros2 run dynamic_path_planning metrics_logger.py

# Run MPPI benchmark (5 trials)
ros2 run dynamic_path_planning benchmark_runner.py --algorithm mppi --trials 5

# Run DWB benchmark (5 trials)
ros2 run dynamic_path_planning benchmark_runner.py --algorithm dwb --trials 5

# Generate analysis report
ros2 run dynamic_path_planning analyze_metrics.py

# View results
cat ~/robotics_project/dynamic_path_planning/log/benchmark_results.csv
```

---

## Expected Results

Based on typical algorithm characteristics:

| Metric | MPPI Expected | DWB Expected |
|--------|---------------|--------------|
| **Success Rate** | High | High |
| **Path Smoothness** | Very smooth | Smooth |
| **Planning Time** | Higher (sampling) | Lower (deterministic) |
| **Dynamic Obstacle Handling** | Better (predictive) | Good (reactive) |
| **CPU Usage** | Higher | Lower |

---

## Troubleshooting

### "Map not loading in RViz"
Regenerate the map:
```bash
cd ~/robotics_project/dynamic_path_planning/scripts
python3 generate_map.py
cd ~/robotics_project
colcon build --packages-select dynamic_path_planning
```

### "Nav2 nodes not starting"
Check if all dependencies are installed:
```bash
ros2 pkg list | grep nav2
```

### "Robot not moving"
Check if /cmd_vel is being published:
```bash
ros2 topic echo /cmd_vel
```

### "Metrics not being saved"
Check the log directory:
```bash
ls -la ~/robotics_project/dynamic_path_planning/log/
```

---

*Generated for Dynamic Path Planning Project - MPPI vs DWB Evaluation*
