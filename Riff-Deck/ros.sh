#!/bin/sh
set -eu
cd "$(dirname "$0")"
d="$(pwd)/bin/ros"
export AMENT_PREFIX_PATH="$d"
export LD_LIBRARY_PATH="$d/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_fastrtps_cpp
exec "$d/byobots_ros" "$@"
