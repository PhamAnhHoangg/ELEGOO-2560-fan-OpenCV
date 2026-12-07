# Changelog

All notable changes to this project. Versions follow [Semantic Versioning](https://semver.org).
The version lives in [`VERSION`](VERSION); the sketch prints it at start-up and
`face_fan.py` has it as `__version__`.

## 3D model v1 - 2026-12-08

First version of the 3D model (tag `model-v1`, number in
[`cad/MODEL_VERSION`](cad/MODEL_VERSION)): the full face fan for Fusion with
43 components, see [`cad/README.md`](cad/README.md). The printed body is 6
separate parts: base plate, servo tower, breadboard tray, Mega mount, battery
holder and fan bracket (`cad/stl/print/`), joined by pegs and M3 screws with
nuts. The one-piece base is still there as an option.

## [1.5.0] - 2026-12-08

### Changed
- RViz now shows the full detailed model from the Fusion / CadQuery design: printed
  base and bracket, Mega, breadboard, power module, L293D, battery, servo, motor,
  blade, every jumper wire, the cables and the screws. `cad/export_ros_meshes.py`
  makes the meshes and the URDF from the CAD, so both always match.
- Dry-run log is quieter (one line every 5 s) and Docker repeats the browser address.

### Added
- RViz as a normal desktop window from Docker: `docker compose up window` on
  Windows (WSLg) and `docker compose up window-linux` on Linux. The browser view
  stays as the default.
- CI also starts the window mode and checks that RViz loads the meshes.

## [1.4.0] - 2026-12-07

### Added
- Full 3D model of the fan for Fusion: every part is its own component with
  real detail (Mega with header sockets, chips, USB and jack; breadboard with
  all 830 holes; power module with jumpers; L293D; SG90 with its cable and
  connector; motor; blade; 9V battery and clip with DC plug), every jumper
  wire along the real wiring in its colour, the USB cable, and the screws.
- Fusion script `cad/fusion/FaceFanAssembly` builds the design with joints:
  base grounded, still parts rigid, servo joint (-90 to +90 degrees) that
  turns the bracket, horn and motor, blade joint on the motor shaft.
- Every part as its own STEP file in `cad/step/parts/`.
- Fit checks now also cover the wires: no wire hits a part, and the spinning
  blade misses every wire from -90 to +90 degrees.

### Changed
- The Mega is held by 6 M3 x 6 screws (press-fit pins are still an option).
- Battery cradle is longer so the battery fits with its clip on.

## [1.3.0] - 2026-12-07

### Added
- 3D-printable body in [`cad/`](cad/): a base plate with a breadboard tray,
  Mega mounts (press-fit pins), a 9V battery cradle and a servo tower, plus a
  fan bracket that clamps to the servo horn and holds the motor. STEP files for
  Fusion, STL files for slicing, preview pictures.
- `cad/face_fan_cad.py` makes every file from sizes at the top of the script
  (change a size, run it again) and checks the fit: no part clashes, the
  spinning blade clears the base and the tower from -90 to +90 degrees.
- CI runs the CAD fit checks.

## [1.2.0] - 2026-12-07

### Added
- ROS 2 sim on any computer: Docker image with ROS 2 Jazzy, the face fan
  package and RViz shown in the web browser (noVNC). `cd ros2 && docker compose up`,
  then open http://localhost:6080. Works on Windows, Mac (also Apple Silicon) and Linux.
- GitHub Actions builds the image, checks the sim topics, saves a screenshot of
  RViz, and publishes the image as `ghcr.io/phamanhhoangg/face-fan-ros2-sim`.

## [1.1.0] - 2026-12-07

### Added
- ROS 2 Jazzy package [`ros2/face_fan_ros`](ros2/): `face_detector` (OpenCV),
  `fan_controller` and `mega_bridge` (USB serial to the unchanged Mega sketch),
  URDF model of the servo + fan, RViz view with the webcam picture, the person
  and the airflow, and one launch file for the whole demo.
- Sim mode (`source:=sim`): a drawn face walks around, so the demo runs with no
  webcam and no board.
- `ros2/webcam_stream.py`: shares the Windows webcam with WSL2.
- Tests for the fan maths and the serial link; CI builds and tests the ROS 2
  package on Jazzy and runs the sim demo.

## [1.0.0] - 2026-11-23

First working release, tested on a real ELEGOO Mega 2560.

### Added
- `face_fan_mega.ino`: servo follows the face (pin 3), L293D fan speed by PWM
  (pins 10/9/8), kick-start for the motor, smooth turning, the L LED shows when a
  face is seen, fan stops after 2 s and the head centres after 5 s without a face.
- `face_fan.py`: OpenCV face tracking with the laptop webcam, sends
  `position,speed` over USB at 115200 baud.
- Wiring diagram, 3D step-by-step wiring pictures and an interactive 3D wiring page.
- USB-power wiring (no battery) for testing.
- Demo videos, README with setup and troubleshooting.
- GitHub Actions: compile the sketch, check the Python script, automatic releases.

[1.2.0]: https://github.com/PhamAnhHoangg/ELEGOO-2560-fan-OpenCV/releases/tag/v1.2.0
[1.1.0]: https://github.com/PhamAnhHoangg/ELEGOO-2560-fan-OpenCV/releases/tag/v1.1.0
[1.0.0]: https://github.com/PhamAnhHoangg/ELEGOO-2560-fan-OpenCV/releases/tag/v1.0.0
