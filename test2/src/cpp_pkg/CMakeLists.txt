cmake_minimum_required(VERSION 3.8)
project(cpp_pkg)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(tf2_geometry_msgs REQUIRED)

add_executable(static src/static.cpp)
ament_target_dependencies(static rclcpp tf2_ros geometry_msgs tf2_geometry_msgs)
add_executable(dynamic src/dynamic.cpp)
ament_target_dependencies(dynamic rclcpp tf2_ros geometry_msgs tf2_geometry_msgs)
add_executable(echo src/echo.cpp)
ament_target_dependencies(echo rclcpp tf2_ros geometry_msgs tf2_geometry_msgs)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  # the following line skips the linter which checks for copyrights
  # comment the line when a copyright and license is added to all source files
  set(ament_cmake_copyright_FOUND TRUE)
  # the following line skips cpplint (only works in a git repo)
  # comment the line when this package is in a git repo and when
  # a copyright and license is added to all source files
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

install(TARGETS static dynamic echo DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch DESTINATION lib/${PROJECT_NAME})

ament_package()
