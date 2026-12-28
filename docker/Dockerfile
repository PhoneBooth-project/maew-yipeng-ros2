# ROS 2 Lyrical Luth (LTS, May 2026 to May 2031) on Ubuntu 26.04, for arm64 and amd64, with what our town needs.
FROM ros:lyrical-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-lyrical-foxglove-bridge ros-lyrical-rosbag2-storage-mcap ros-lyrical-robot-state-publisher \
    ros-lyrical-teleop-twist-keyboard ros-lyrical-foxglove-msgs \
    python3-numpy python3-websockets python3-pytest
# Nobody outside this container hears us.
ENV ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=14 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /ws
