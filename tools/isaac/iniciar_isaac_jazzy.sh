#!/usr/bin/env bash
# Launches Isaac Sim 5.1.0 (standalone, ~/isaacsim_5.1) with the ROS 2
# configuration of the isaac-semantic-navigation README ("Terminal 1"),
# adapted to this machine (Ubuntu 22.04, single RTX 3090).
#
#   - On Ubuntu 22.04 Isaac would load its internal Humble libraries by
#     default; ROS_DISTRO=jazzy + the bridge's internal Jazzy libraries are
#     forced so that it talks to the ROS 2 Jazzy container.
#   - activeGpu=0: this machine has a single GPU (index 0); the author's
#     lab computer used 1.
#   - isaacsim.ros2.sim_control provides /set_simulation_state,
#     /get_entity_state and /set_entity_state (simulation_interfaces).
#   - --portable-root keeps Isaac 5.1 config/cache/logs out of ~/.cache/ov
#     and ~/.local/share/ov, which are shared with the Isaac 6.1 install.
#
# Extra arguments are passed to isaac-sim.sh, e.g.
#   ~/iniciar_isaac_jazzy.sh --no-window --exec "script.py --arg x"

set -euo pipefail

ISAAC_ROOT="${ISAAC_ROOT:-$HOME/isaacsim_5.1}"
PORTABLE_ROOT="${ISAAC_PORTABLE_ROOT:-$HOME/isaacsim_5.1_portable}"
ACTIVE_GPU="${ISAAC_ACTIVE_GPU:-0}"

conda deactivate 2>/dev/null || true

# Inherited ROS 2 / conda / workspace paths must not reach Isaac.
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH
unset ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_AUTOMATIC_DISCOVERY_RANGE
unset CONDA_PREFIX CONDA_DEFAULT_ENV VIRTUAL_ENV

# A sourced ROS 2 Humble (e.g. from ~/.bashrc) leaves /opt/ros/* in
# LD_LIBRARY_PATH; its rcl_interfaces libraries shadow the bridge's
# internal Jazzy ones ("undefined symbol ..._get_type_hash").
LD_LIBRARY_PATH="$(printf '%s' "${LD_LIBRARY_PATH:-}" | tr ':' '\n' \
    | { grep -v -E '^(/opt/ros/|$)' || true; } | paste -sd: -)"
export LD_LIBRARY_PATH

# --portable-root does not cover the global Omniverse locations
# (~/.cache/ov/texturecache, ~/.local/share/ov/data/exts), which are
# shared with Isaac 6.1. Redirect the XDG base directories for this
# process only.
export XDG_CACHE_HOME="$PORTABLE_ROOT/xdg_cache"
export XDG_DATA_HOME="$PORTABLE_ROOT/xdg_data"
mkdir -p "$XDG_CACHE_HOME" "$XDG_DATA_HOME"

cd "$ISAAC_ROOT"

export isaac_sim_package_path="$PWD"
export ROS_DISTRO=jazzy
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=0
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}$isaac_sim_package_path/exts/isaacsim.ros2.bridge/jazzy/lib"

if [ -n "${FASTDDS_PROFILE:-}" ]; then
    export FASTRTPS_DEFAULT_PROFILES_FILE="$FASTDDS_PROFILE"
fi

mkdir -p "$PORTABLE_ROOT"

exec ./isaac-sim.sh \
    --portable-root "$PORTABLE_ROOT" \
    --/rtx/verifyDriverVersion/enabled=false \
    --/renderer/multiGpu/enabled=false \
    --/renderer/multiGpu/autoEnable=false \
    --/renderer/activeGpu="$ACTIVE_GPU" \
    --/isaac/startup/ros_bridge_extension=isaacsim.ros2.bridge \
    --enable isaacsim.ros2.sim_control \
    "$@"
