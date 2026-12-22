#!/usr/bin/env bash
# Entrypoint of the indoor-ros-jazzy container.
#
# Loads ROS 2 Jazzy and, when it exists, the workspace overlay built
# inside the container. CLIPSEG_VENV points to the CLIPSeg venv; the
# benchmark launch files add its site-packages to the PYTHONPATH of
# clipseg_node only, exactly as clipseg_ros/launch/clipseg.launch.py does
# with VIRTUAL_ENV when the author activated .venv. VIRTUAL_ENV itself is
# NOT exported (CMake would pick the venv interpreter when building) and
# the venv is not on PATH: colcon, semantic_localizer and the runner use
# the system Python. To use clipseg.launch.py manually:
#   VIRTUAL_ENV=$CLIPSEG_VENV ros2 launch clipseg_ros clipseg.launch.py

# ROS setup scripts are not safe under nounset.
set +u
source /opt/ros/jazzy/setup.bash

WS="${INDOOR_WS:-$HOME/indoor}"
if [ -f "$WS/install/local_setup.bash" ]; then
    source "$WS/install/local_setup.bash"
fi

# Same workaround as README "Terminal 5": colcon cannot parse
# semantic_localizer/package.xml (maintainer e-mail "...@localhost"), so it
# installs it without the ament_prefix_path hook and `ros2 run` does not
# find it. The README adds its prefix explicitly and sources its hooks.
if [ -d "$WS/install/semantic_localizer" ]; then
    case ":${AMENT_PREFIX_PATH:-}:" in
        *":$WS/install/semantic_localizer:"*) ;;
        *) export AMENT_PREFIX_PATH="$WS/install/semantic_localizer:${AMENT_PREFIX_PATH:-}" ;;
    esac
    source "$WS/install/semantic_localizer/share/semantic_localizer/package.bash"
fi

export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-0}"
export RMW_IMPLEMENTATION="${RMW_IMPLEMENTATION:-rmw_fastrtps_cpp}"
export CLIPSEG_VENV="${CLIPSEG_VENV:-/opt/clipseg_venv}"

exec "$@"
