#!/bin/bash
# Starts a virtual screen, shares it to the browser (noVNC on port 6080),
# then runs the face fan launch file on it.
set -e
Xvfb :1 -screen 0 "$RESOLUTION" -nolisten tcp >/dev/null 2>&1 &
for _ in $(seq 50); do [ -e /tmp/.X11-unix/X1 ] && break; sleep 0.1; done
x11vnc -display :1 -forever -shared -nopw -rfbport 5900 -quiet >/dev/null 2>&1 &
websockify --web /usr/share/novnc 6080 localhost:5900 >/dev/null 2>&1 &

source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash
echo "================================================================"
echo " Face Fan ROS 2 sim is starting."
echo " Open http://localhost:6080 in your browser to see RViz."
echo " Launch args: $LAUNCH_ARGS"
echo "================================================================"
# repeat the address now and then, so it isn't lost in the log
( while sleep 60; do echo ">>> Face Fan sim running: open http://localhost:6080 in your browser"; done ) &
exec ros2 launch face_fan_ros demo.launch.py $LAUNCH_ARGS
