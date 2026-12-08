@echo off
rem Face Fan ROS 2 sim in the browser (backup if the RViz window does not open).
rem Double-click, then open http://localhost:6080
cd /d "%~dp0"
docker info >nul 2>&1 || (echo Docker Desktop is not running. Start it, wait for "Engine running", then try again. & pause & exit /b 1)
docker pull ghcr.io/phamanhhoangg/face-fan-ros2-sim:latest
start "" http://localhost:6080
docker run --rm -it -p 6080:6080 -e LAUNCH_ARGS=source:=sim ghcr.io/phamanhhoangg/face-fan-ros2-sim:latest
pause
