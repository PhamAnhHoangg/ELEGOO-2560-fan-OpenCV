# Face Fan in ROS 2

The same face-following fan, split into ROS 2 nodes, with a 3D model of the fan
in RViz that turns and spins together with the real one.

The Mega keeps running the normal
[`face_fan_mega.ino`](../face_fan_mega/face_fan_mega.ino): nothing to re-upload.
ROS 2 sends it the same `position,speed` lines that `face_fan.py` sends.

![RViz: the full 3D model follows the smiling sim face](../media/rviz_sim.jpg)

```mermaid
flowchart LR
    cam([webcam]) --> det[face_detector<br/>OpenCV]
    det -- /face_fan/face --> ctl[fan_controller]
    det -- /face_fan/image --> rviz[RViz]
    ctl -- /face_fan/command<br/>&quot;42,80&quot; --> br[mega_bridge]
    br -- USB serial --> mega([ELEGOO Mega 2560<br/>servo + fan])
    ctl -- /joint_states --> rsp[robot_state_publisher] -- /tf --> rviz
    ctl -- /face_fan/markers --> rviz
```

| Node | What it does |
|---|---|
| `face_detector` | Reads the webcam, finds the biggest face with OpenCV's Haar cascade, publishes where it is. `source:=sim` uses a drawn face that walks around instead, for a demo without a webcam. |
| `fan_controller` | Smooths the position, picks the fan speed from the face size (far = full speed, close = gentle), publishes the command for the Mega. It also runs a copy of the sketch's `loop()` so the RViz model moves like the real fan, and draws the person and the airflow. |
| `mega_bridge` | Writes the commands to the Mega over USB, reconnects if the cable is pulled, publishes what the board prints. With no `port` it only logs (dry run). |
| `robot_state_publisher` | Turns the URDF model + joint angles into `/tf` for RViz. |

### Topics

| Topic | Type | Content |
|---|---|---|
| `/face_fan/face` | `geometry_msgs/PointStamped` | x = left/right 0-100, y = up/down 0-100, z = face width in % of the picture |
| `/face_fan/face_seen` | `std_msgs/Bool` | true while a face is in the picture |
| `/face_fan/image` | `sensor_msgs/Image` | webcam picture with the green box |
| `/face_fan/command` | `std_msgs/String` | `42,80` (position, speed) or `-1` (nobody), exactly what the Mega reads |
| `/face_fan/servo_angle` | `std_msgs/Float32` | servo angle in degrees, 90 = forward |
| `/face_fan/fan_speed` | `std_msgs/Float32` | fan speed 0-100 % |
| `/joint_states` | `sensor_msgs/JointState` | `pan_joint` (servo) and `fan_joint` (blade) |
| `/face_fan/markers` | `visualization_msgs/MarkerArray` | person's head, airflow arrow, status text |
| `/face_fan/board` | `std_msgs/String` | lines printed by the Mega |
| `/face_fan/connected` | `std_msgs/Bool` | true while the serial port is open |

## Quick start: the sim on any computer (Docker)

No ROS 2 install needed, only [Docker Desktop](https://www.docker.com/products/docker-desktop/)
(Windows, Mac, Linux). Start Docker Desktop first (it must say **Engine running**),
then from the repo folder:

**RViz as a normal window** (Windows 10/11, uses WSLg that comes with WSL 2):

```bash
cd ros2
docker compose up window
```

Or just double-click **`ros2/run_rviz_window.bat`** in File Explorer (and `run_rviz_browser.bat` for the browser version).

On a Linux desktop: run `xhost +local:` once, then `docker compose up window-linux`.

**RViz in the browser** (any computer, also Mac):

```bash
cd ros2
docker compose up
```

then open **<http://localhost:6080>**.

Either way RViz shows the full 3D model (the same one as in Fusion, every
part and wire) turning to follow the smiling sim face, with the webcam panel
next to it. `Ctrl+C` stops it. After an update, get the new image with
`docker compose pull`.

- If no window appears on Windows: run `wsl --update` in PowerShell, restart
  Docker Desktop and try again, or use the browser version.

- The first run downloads the ready image from GitHub Packages. To build it
  yourself instead: `docker compose up --build`.
- Without compose: `docker run --rm -p 6080:6080 ghcr.io/phamanhhoangg/face-fan-ros2-sim`
- Other launch options: `docker run --rm -p 6080:6080 -e LAUNCH_ARGS="source:=sim show_window:=true" ghcr.io/phamanhhoangg/face-fan-ros2-sim`
- Look at the topics from inside: `docker compose exec face-fan-sim bash -c "source /ws/install/setup.bash && ros2 topic echo /face_fan/command"`
- Real webcam and Mega in Docker work on a **Linux** host only:
  `docker run --rm -p 6080:6080 --device /dev/video0 --device /dev/ttyACM0 -e LAUNCH_ARGS="port:=/dev/ttyACM0" ghcr.io/phamanhhoangg/face-fan-ros2-sim`.
  On Windows and Mac use the full install below for the real fan.

## 1. Install ROS 2

You need **Ubuntu 24.04 with ROS 2 Jazzy**. On Windows that means WSL2:

```powershell
# Windows PowerShell (as administrator), then restart
wsl --install -d Ubuntu-24.04
```

Inside Ubuntu, install ROS 2 Jazzy Desktop by following the official guide
([docs.ros.org: Ubuntu install](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)),
then the extra packages:

```bash
sudo apt install ros-jazzy-desktop python3-colcon-common-extensions \
                 python3-opencv opencv-data python3-serial
```

## 2. Build the package

```bash
mkdir -p ~/face_fan_ws/src && cd ~/face_fan_ws/src
git clone https://github.com/PhamAnhHoangg/ELEGOO-2560-fan-OpenCV.git
ln -s ELEGOO-2560-fan-OpenCV/ros2/face_fan_ros .
cd ~/face_fan_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

## 3. Demo without any hardware

```bash
ros2 launch face_fan_ros demo.launch.py source:=sim
```

RViz opens with the fan model. A drawn face walks left and right in the
**Webcam** panel, the fan turns to follow it, the blade spins faster when the
face is far away, and every 20 s the person leaves: the fan stops after 2 s and
looks forward again after 5 s, just like the real one.

## 4. Demo with the real fan

Wire and upload the Mega as in the [main README](../README.md), then:

**Give WSL2 the Mega** (Windows PowerShell as administrator,
[usbipd-win](https://github.com/dorssel/usbipd-win) installed once with
`winget install usbipd`):

```powershell
usbipd list                          # find the Mega's BUSID, e.g. 2-3
usbipd bind --busid 2-3              # only the first time
usbipd attach --wsl --busid 2-3      # again after each replug
```

In Ubuntu it shows up as `/dev/ttyACM0` (or `/dev/ttyUSB0` on boards with a
CH340 chip). Allow your user to open it once: `sudo usermod -aG dialout $USER`,
then close and reopen the Ubuntu window.

**Give WSL2 the webcam:** WSL2 can't see the laptop webcam, so share it from
Windows with [`webcam_stream.py`](webcam_stream.py):

```powershell
python webcam_stream.py          # Windows, keep it running
```

**Run everything** (in Ubuntu):

```bash
ros2 launch face_fan_ros demo.launch.py \
  port:=/dev/ttyACM0 \
  camera:=http://$(ip route show default | awk '{print $3}'):8080/video
```

On a Linux PC with the webcam built in, leave `camera` out (it uses webcam 0).

## Things to show in a demo

```bash
rqt_graph                                    # the node graph above, live
ros2 topic echo /face_fan/command            # what goes to the Mega
ros2 topic hz /face_fan/face                 # detection rate
ros2 topic echo /face_fan/board              # what the Mega prints
```

**Drive the fan by hand**, without the camera: run only the bridge, then send
commands yourself.

```bash
ros2 run face_fan_ros mega_bridge --ros-args -p port:=/dev/ttyACM0
ros2 topic pub -r 2 /face_fan/command std_msgs/msg/String "{data: '20,100'}"   # look left, full speed
ros2 topic pub -r 2 /face_fan/command std_msgs/msg/String "{data: '80,40'}"    # look right, gentle
```

## The 3D model

`urdf/face_fan.urdf` and `meshes/` are made from the CAD model in
[`cad/`](../cad/) by `python cad/export_ros_meshes.py` (needs `pip install cadquery`).
Change a size in `cad/face_fan_cad.py`, run both scripts again, and Fusion
and RViz both get the new model. The servo joint (`pan_joint`) and blade joint
(`fan_joint`) sit on the real servo shaft and motor shaft.

## Settings

[`face_fan_ros/config/face_fan.yaml`](face_fan_ros/config/face_fan.yaml) has
the same settings as the Python script and the sketch (`far`, `close`,
`gentle`, `left_angle`, `right_angle`, `min_pwm`). Rebuild is not needed with
`--symlink-install`: just launch again. If you change `LEFT_ANGLE` /
`RIGHT_ANGLE` / `MIN_PWM` in the sketch, change them here too so RViz matches.

Launch arguments: `source` (`camera` or `sim`), `camera` (webcam number or
stream URL), `port` (empty = dry run), `rviz` (`true`/`false`),
`show_window` (`true` also opens the OpenCV window like `face_fan.py`).

## Why a serial bridge and not micro-ROS

micro-ROS doesn't fit on the Mega 2560 (8 KB RAM, AVR chip) and would need a
special firmware build plus an agent. The bridge node talks to the sketch you
already have over the same USB cable, so the Mega code stays small and the
original `face_fan.py` still works too.

## Tests

The fan maths and the serial link have tests that run without ROS 2:

```bash
pip install pytest pyserial
python -m pytest ros2/face_fan_ros/test
```

CI also builds the package on ROS 2 Jazzy, runs the tests with `colcon test`
and starts the sim demo to check that commands and joint states come out. The
**ROS 2 sim image** workflow builds the Docker image, checks the topics, saves
a screenshot of RViz as a build artifact, and publishes the image.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Can't open camera '0'` in WSL2 | Use `webcam_stream.py` and the `camera:=http://...` URL, or `source:=sim`. |
| No picture from the stream URL | Windows firewall: allow Python on private networks. Check the IP with `ip route show default` in Ubuntu. |
| `can't open /dev/ttyACM0` | Run `usbipd attach` again, close the Arduino Serial Monitor, check `ls /dev/ttyACM* /dev/ttyUSB*`, and the `dialout` group. |
| `OpenCV face finder file not found` | `sudo apt install opencv-data`. |
| `docker compose up` says the image is denied or not found | Build it yourself: `docker compose up --build`. |
| Browser page at localhost:6080 stays black | Wait 20 s for RViz to start, then reload. |
| RViz shows the model but it doesn't move | Is `fan_controller` running? `ros2 topic echo /joint_states`. |
| The real fan turns the other way than RViz | Swap `left_angle` / `right_angle` in the YAML to match the sketch. |
