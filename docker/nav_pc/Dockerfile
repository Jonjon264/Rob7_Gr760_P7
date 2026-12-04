# Nav2 for the X30, run on a PC near the robot (the Pi keeps running the bridge). Humble, like docker/main.
FROM ros:humble-ros-base-jammy
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-nav2-rviz-plugins \
        ros-humble-pointcloud-to-laserscan ros-humble-tf2-ros ros-humble-rviz2 \
        ros-humble-rmw-cyclonedds-cpp \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /nav_ws
