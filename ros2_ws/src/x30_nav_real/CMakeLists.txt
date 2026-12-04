cmake_minimum_required(VERSION 3.8)
project(x30_nav_real)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config launch map DESTINATION share/${PROJECT_NAME})
install(PROGRAMS scripts/odom_tf.py DESTINATION lib/${PROJECT_NAME})

ament_package()
