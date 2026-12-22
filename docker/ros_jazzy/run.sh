#!/usr/bin/env bash
# Runs a command (default: interactive bash) in the indoor-ros-jazzy
# container, with the configuration required to talk to Isaac Sim running
# on the host:
#
#   --gpus all          CLIPSeg inference on the host GPU
#   --net=host          DDS discovery/traffic on the host network
#   --ipc=host          shared /dev/shm (Fast DDS shared-memory transport)
#   same UID/GID        files written to the workspace keep host ownership
#   $HOME/indoor        mounted at the SAME absolute path
#   ROS_DOMAIN_ID=0, RMW_IMPLEMENTATION=rmw_fastrtps_cpp
#
# Usage:
#   docker/ros_jazzy/run.sh                       # interactive shell
#   docker/ros_jazzy/run.sh ros2 topic list       # one-off command
#   CONTAINER_NAME=nav2 docker/ros_jazzy/run.sh ros2 launch ...
#
# Environment overrides:
#   IMAGE            (default indoor-ros-jazzy)
#   CONTAINER_NAME   (default: random docker name)
#   FASTDDS_PROFILE  path to a Fast DDS XML profile; when set it is passed
#                    as FASTRTPS_DEFAULT_PROFILES_FILE (see
#                    docker/fastdds_udp_only.xml)
#   DOCKER_EXTRA     extra arguments for docker run

set -euo pipefail

IMAGE="${IMAGE:-indoor-ros-jazzy}"
WS="$HOME/indoor"
HF_CACHE="$HOME/.cache/indoor_docker/huggingface"
mkdir -p "$HF_CACHE"

args=(
    --rm
    --gpus all
    --net=host
    --ipc=host
    --user "$(id -u):$(id -g)"
    -e HOME="$HOME"
    -e ROS_DOMAIN_ID=0
    -e RMW_IMPLEMENTATION=rmw_fastrtps_cpp
    -e HF_HOME="$HOME/.cache/huggingface"
    -v "$WS:$WS"
    -v "$HF_CACHE:$HOME/.cache/huggingface"
    -w "$WS"
)

if [ -n "${CONTAINER_NAME:-}" ]; then
    args+=(--name "$CONTAINER_NAME")
fi

if [ -n "${FASTDDS_PROFILE:-}" ]; then
    args+=(-e FASTRTPS_DEFAULT_PROFILES_FILE="$FASTDDS_PROFILE")
fi

if [ -t 0 ] && [ -t 1 ]; then
    args+=(-it)
fi

# shellcheck disable=SC2206
extra=(${DOCKER_EXTRA:-})

if [ "$#" -eq 0 ]; then
    set -- bash
fi

exec docker run "${args[@]}" "${extra[@]}" "$IMAGE" "$@"
