cmake_minimum_required(VERSION 3.8)
project(dynamic_path_planning)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# Find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclpy REQUIRED)
find_package(std_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(xacro REQUIRED)

# Install Python scripts
install(PROGRAMS
  scripts/goal_publisher.py
  scripts/odom_to_tf.py
  scripts/metrics_logger.py
  scripts/run_comparison.py
  scripts/analyze_metrics.py
  scripts/benchmark_runner.py
  scripts/generate_map.py
  DESTINATION lib/${PROJECT_NAME}
)

# Install directories
install(DIRECTORY
  config
  description
  launch
  worlds
  maps
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
