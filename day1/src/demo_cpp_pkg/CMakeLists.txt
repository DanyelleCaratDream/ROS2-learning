cmake_minimum_required(VERSION 3.8)
project(demo_cpp_pkg)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
# uncomment the following section in order to fill in
# further dependencies manually.
# find_package(<dependency> REQUIRED)
include_directories(include)

add_library(human_node_lib STATIC
src/human_node.cpp)
ament_target_dependencies(human_node_lib
rclcpp)

add_executable(node src/node.cpp)
ament_target_dependencies(node rclcpp)

add_executable(human_node
src/human_node_implement.cpp)
target_link_libraries(human_node
human_node_lib)

include_directories(include)

add_executable(engineer_node
src/engineer_node_implement.cpp
src/engineer_node.cpp)
target_link_libraries(engineer_node
human_node_lib)

ament_target_dependencies(node rclcpp)
ament_target_dependencies(human_node rclcpp)
ament_target_dependencies(engineer_node rclcpp)

install(TARGETS
  node
  human_node
  engineer_node
  DESTINATION lib/${PROJECT_NAME}
)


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

ament_package()
