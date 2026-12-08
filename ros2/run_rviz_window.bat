@echo off
rem Face Fan ROS 2 sim: RViz opens as a window (Windows 10/11, Docker Desktop must be running).
rem Double-click this file. Close the window or press Ctrl+C here to stop.
cd /d "%~dp0"
docker info >nul 2>&1 || (echo Docker Desktop is not running. Start it, wait for "Engine running", then try again. & pause & exit /b 1)
echo Getting the latest sim image...
docker pull ghcr.io/phamanhhoangg/face-fan-ros2-sim:latest
echo Starting RViz...
docker run --rm -it ^
  -e VIEW=window -e DISPLAY=:0 -e WAYLAND_DISPLAY=wayland-0 ^
  -e XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir -e PULSE_SERVER=/mnt/wslg/PulseServer ^
  -e LAUNCH_ARGS=source:=sim ^
  -v /run/desktop/mnt/host/wslg/.X11-unix:/tmp/.X11-unix ^
  -v /run/desktop/mnt/host/wslg:/mnt/wslg ^
  ghcr.io/phamanhhoangg/face-fan-ros2-sim:latest
pause
