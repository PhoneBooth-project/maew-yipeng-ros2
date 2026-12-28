cmake_minimum_required(VERSION 3.20)
project(yipeng_msgs)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
  msg/Vehicle.msg msg/VehicleArray.msg msg/TrafficLight.msg msg/TrafficLightArray.msg msg/StationReading.msg action/GoToPlace.action
  DEPENDENCIES std_msgs geometry_msgs)
ament_export_dependencies(rosidl_default_runtime)
ament_package()
