# Robotics Project: Dynamic Path Planning

This repository contains a comprehensive ROS 2 workspace focused on dynamic path planning and obstacle avoidance using various local trajectory planners, primarily **MPPI (Model Predictive Path Integral)**, **DWB (Dynamic Window Approach)**, and **TEB (Timed Elastic Band)**.

The project features a custom differential drive robot simulated in **Gazebo Harmonic**, and it evaluates the performance of these controllers across different challenging scenarios, including narrow passages, zigzag courses, and dynamic obstacles.

## Project Structure

- `dynamic_path_planning/`: The main ROS 2 package containing the simulation, navigation configurations, and benchmarking scripts.
- `report_dwb_mppi/`: LaTeX source files and the final PDF report analyzing the performance of the MPPI and DWB controllers.

## Prerequisites

To build and run this project, you need the following dependencies:

- **ROS 2** (Humble, Iron, or Jazzy)
- **Nav2** stack (`navigation2`, `nav2_bringup`, `nav2_mppi_controller`)
- **TEB Local Planner** (`teb_local_planner`)
- **Gazebo Harmonic** and ROS-Gazebo bridges (`ros_gz_sim`, `ros_gz_bridge`, `ros_gz_image`)
- **Python 3 Libraries**: `pandas`, `matplotlib` (for metric analysis and plotting)

## Installation & Build

1. Clone the repository into your ROS 2 workspace's `src` directory:
   ```bash
   cd ~/dev/ros2_ws/src
   # Assuming you use SSH
   git clone git@github.com:nebadan/robotics_project.git
   ```

2. Build the package using `colcon`:
   ```bash
   cd ~/dev/ros2_ws
   colcon build --packages-select dynamic_path_planning
   ```

3. Source the workspace:
   ```bash
   source install/setup.bash
   ```

## Running the Project

The simulation and navigation stacks are launched separately. 

### 1. Launch the Simulation
This will start Gazebo Harmonic with the custom differential drive robot and spawn the configured dynamic obstacle world. It also opens RViz for visualization.

```bash
ros2 launch dynamic_path_planning simulation.launch.py
```

### 2. Launch Navigation
In a new terminal, source the workspace and launch the Nav2 stack. You can specify which local planning algorithm to use: `mppi` (default), `dwb`, or `teb`.

```bash
source install/setup.bash
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=mppi
```

*To use DWB or TEB, replace `mppi` with `dwb` or `teb` respectively.*

### 3. Run Benchmarking Scenarios (Optional)
To test the robot's performance dynamically, use the built-in comparison script. This script sends the robot through predefined scenarios (e.g., narrow passage, zigzag course) and logs metrics.

In a third terminal:
```bash
source install/setup.bash
ros2 run dynamic_path_planning run_comparison.py --algorithm mppi
```
*Ensure the `--algorithm` argument matches the one you started the navigation stack with so the logs are labeled correctly.*

## Analyzing Metrics
The project includes Python scripts in the `scripts/` directory to analyze logged metrics (like completion time, distance to obstacles, and control effort) and generate comparative plots. You can find the detailed findings in the `report_dwb_mppi/main.pdf` document.

## License
This project is licensed under the MIT License - see the `package.xml` for details.
