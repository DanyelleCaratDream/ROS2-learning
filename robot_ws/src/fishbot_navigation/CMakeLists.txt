cmake_minimum_required(VERSION 3.8)
project(fishbot_navigation)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(chapt4_interfaces REQUIRED)
find_package(nav2_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(tf2 REQUIRED)
find_package(tf2_ros REQUIRED)

add_executable(patrol_nav2_server src/patrol_nav2_server.cpp)
ament_target_dependencies(patrol_nav2_server
  rclcpp rclcpp_action chapt4_interfaces nav2_msgs nav_msgs
  geometry_msgs sensor_msgs std_msgs tf2 tf2_ros)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

install(TARGETS patrol_nav2_server
  DESTINATION lib/${PROJECT_NAME}
)
install(DIRECTORY launch config maps models
  DESTINATION share/${PROJECT_NAME}
)
install(PROGRAMS scripts/mapping_drive.py scripts/batch_patrol_nav2.py scripts/obstacle_test_runner.py scripts/wait_nav2_ready.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
