#!/bin/bash
# Runs the face fan launch file in one of two ways:
#   VIEW=window   RViz opens as a normal window on your desktop
#                 (Windows: through WSLg, Linux: through your X server)
#   VIEW=browser  (default) RViz runs on a virtual screen shared to the
#                 browser with noVNC on port 6080
set -e
VIEW="${VIEW:-browser}"
source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash

if [ "$VIEW" = "window" ]; then
  echo "================================================================"
  echo " Face Fan ROS 2 sim: RViz opens as a window on your desktop."
  echo " DISPLAY=$DISPLAY  Launch args: $LAUNCH_ARGS"
  echo " No window? See ros2/README.md (Docker > RViz as a window)."
  echo "================================================================"
  exec ros2 launch face_fan_ros demo.launch.py $LAUNCH_ARGS
fi

Xvfb :1 -screen 0 "$RESOLUTION" -nolisten tcp >/dev/null 2>&1 &
for _ in $(seq 50); do [ -e /tmp/.X11-unix/X1 ] && break; sleep 0.1; done
export DISPLAY=:1
x11vnc -display :1 -forever -shared -nopw -rfbport 5900 -quiet >/dev/null 2>&1 &
websockify --web /usr/share/novnc 6080 localhost:5900 >/dev/null 2>&1 &
echo "================================================================"
echo " Face Fan ROS 2 sim is starting."
echo " Open http://localhost:6080 in your browser to see RViz."
echo " Launch args: $LAUNCH_ARGS"
echo "================================================================"
# repeat the address now and then, so it isn't lost in the log
( while sleep 60; do echo ">>> Face Fan sim running: open http://localhost:6080 in your browser"; done ) &
exec ros2 launch face_fan_ros demo.launch.py $LAUNCH_ARGS
