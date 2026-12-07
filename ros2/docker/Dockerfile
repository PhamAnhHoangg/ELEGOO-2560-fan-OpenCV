# Face Fan ROS 2 sim: ROS 2 Jazzy + face_fan_ros + RViz shown in a web browser.
# Runs on any computer with Docker (Windows, Mac incl. Apple Silicon, Linux).
#
#   cd ros2 && docker compose up --build        then open http://localhost:6080
#
FROM ros:jazzy-ros-base

ENV DEBIAN_FRONTEND=noninteractive \
    LIBGL_ALWAYS_SOFTWARE=1 \
    DISPLAY=:1

RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-jazzy-rviz2 ros-jazzy-robot-state-publisher \
        python3-opencv opencv-data python3-numpy python3-serial \
        python3-colcon-common-extensions \
        xvfb x11vnc novnc websockify x11-apps libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

# browser start page: straight into the desktop, scaled to the window
RUN printf '<meta http-equiv="refresh" content="0; url=vnc.html?autoconnect=1&resize=scale&reconnect=1">\n' \
        > /usr/share/novnc/index.html

WORKDIR /ws
COPY face_fan_ros src/face_fan_ros
RUN . /opt/ros/jazzy/setup.sh && colcon build && rm -rf build log

COPY docker/start.sh /start.sh
RUN chmod +x /start.sh

EXPOSE 6080
ENV LAUNCH_ARGS="source:=sim" \
    RESOLUTION=1280x800x24
CMD ["/start.sh"]
