# ROS 2 Jazzy (Ubuntu 24.04) runtime for the semantic navigation benchmark.
#
# Contains Nav2, simulation_interfaces, the workspace dependencies and the
# CLIPSeg Python environment. The workspace itself is NOT copied into the
# image: $HOME/indoor is bind-mounted at the same path (see run.sh) and
# built with colcon inside the container.
#
# Build (from the repository root):
#   docker build -t indoor-ros-jazzy \
#     --build-arg USER_NAME=$(id -un) \
#     --build-arg USER_UID=$(id -u) \
#     --build-arg USER_GID=$(id -g) \
#     -f docker/ros_jazzy/Dockerfile .

FROM ros:jazzy

ARG USER_NAME=ros
ARG USER_UID=1000
ARG USER_GID=1000

ENV DEBIAN_FRONTEND=noninteractive \
    ROS_DISTRO=jazzy \
    ROS_DOMAIN_ID=0 \
    RMW_IMPLEMENTATION=rmw_fastrtps_cpp

RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-jazzy-navigation2 \
        ros-jazzy-nav2-bringup \
        ros-jazzy-simulation-interfaces \
        ros-jazzy-rmw-fastrtps-cpp \
        ros-jazzy-tf2-tools \
        ros-jazzy-tf2-geometry-msgs \
        ros-jazzy-cv-bridge \
        ros-jazzy-message-filters \
        ros-jazzy-rviz2 \
        ros-jazzy-rqt-image-view \
        python3-venv \
        python3-pip \
        python3-numpy \
        python3-opencv \
        python3-yaml \
        python3-psutil \
        python3-scipy \
        python3-colcon-common-extensions \
        procps \
        iproute2 \
    && rm -rf /var/lib/apt/lists/*

# Remaining workspace dependencies resolved by rosdep from the package.xml
# files (-r: some package.xml contain non-resolvable keys such as the
# "sensor_msg" typo; those are ignored as in the author's environment).
# (The Ubuntu docker.io package uses the legacy builder, without BuildKit
# bind mounts, so the package manifests are copied and removed afterwards.)
# semantic_localizer/package.xml is excluded from the rosdep scan only
# because its maintainer e-mail ("robotica-cidis@localhost") makes rosdep
# abort; all of its dependencies are installed explicitly above. The file
# itself is not modified.
COPY src /tmp/ws_src
RUN rm /tmp/ws_src/semantic_localizer/package.xml \
    && apt-get update \
    && (rosdep update --rosdistro jazzy || true) \
    && rosdep install --from-paths /tmp/ws_src --ignore-src -r -y \
       --rosdistro jazzy \
    && rm -rf /var/lib/apt/lists/* /tmp/ws_src

# CLIPSeg environment, replicating the README: a venv with
# --system-site-packages (so rclpy and the ROS Python packages remain
# visible), setuptools<80 and src/clipseg_ros/requirements.txt.
# PyTorch with CUDA 12.4 wheels supports the RTX 3090 (sm_86).
# numpy is kept at the system version (1.26) used by rclpy/cv_bridge.
# requirements.txt does not pin transformers; transformers>=5 refuses
# torch 2.5 ("PyTorch was not found"), so the last 4.x series is used.
COPY src/clipseg_ros/requirements.txt /tmp/clipseg_requirements.txt
RUN python3 -m venv --system-site-packages /opt/clipseg_venv \
    && /opt/clipseg_venv/bin/python -m pip install --no-cache-dir --upgrade pip \
    && /opt/clipseg_venv/bin/python -m pip install --no-cache-dir "setuptools<80" \
    && /opt/clipseg_venv/bin/python -m pip install --no-cache-dir \
        "numpy<2" \
        torch==2.5.1 torchvision==0.20.1 \
        --index-url https://download.pytorch.org/whl/cu124 \
        --extra-index-url https://pypi.org/simple \
    && /opt/clipseg_venv/bin/python -m pip install --no-cache-dir \
        "numpy<2" "transformers<5" \
        -r /tmp/clipseg_requirements.txt

# Same user name, UID and GID as on the host, so that files written to the
# bind-mounted workspace keep the host ownership and ~/indoor resolves to
# the same absolute path. The ros:jazzy base image ships a default
# "ubuntu" user with UID 1000; it is removed first.
RUN if id -u ubuntu >/dev/null 2>&1; then userdel -r ubuntu; fi \
    && if getent group ${USER_GID} >/dev/null; then \
         groupmod -n ${USER_NAME} "$(getent group ${USER_GID} | cut -d: -f1)"; \
       else groupadd -g ${USER_GID} ${USER_NAME}; fi \
    && useradd -m -u ${USER_UID} -g ${USER_GID} -s /bin/bash ${USER_NAME}

COPY docker/ros_jazzy/entrypoint.sh /entrypoint.sh
RUN chmod 0755 /entrypoint.sh

USER ${USER_NAME}
WORKDIR /home/${USER_NAME}/indoor

ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]
