# 3D model and printed body

The whole face fan in 3D: two printed parts, every electronic part, every
jumper wire along the real wiring, the cables and the screws. Each one is its
own component, and in Fusion they are joined so the fan turns and the blade
spins.

| Everything in place | From the back |
|:---:|:---:|
| ![assembly](renders/assembly.png) | ![back](renders/assembly_back.png) |
| **Breadboard wiring** | **Mega, screws and USB** |
| ![wiring](renders/wiring_closeup.png) | ![mega](renders/mega_closeup.png) |

## Open it in Fusion

**Everything joined (recommended):** run the Fusion script
[`fusion/FaceFanAssembly`](fusion/FaceFanAssembly/FaceFanAssembly.py).

1. Download this repository (green **Code** button > **Download ZIP**) and unzip it.
2. In Fusion: **Utilities > Add-Ins > Scripts and Add-Ins** (Shift+S).
3. Next to **My Scripts** press **+** and pick the folder `cad/fusion/FaceFanAssembly`.
4. Select **FaceFanAssembly** and press **Run**.

It makes a new design called **Face Fan**, brings in all 43 components and
joins them:

| Joint | What it does |
|---|---|
| Printed base plate | grounded |
| Every part that stays still | rigid joint to the base |
| Servo turns the fan | revolute joint on the servo shaft, -90 to +90 degrees: the bracket, horn, horn screw and motor turn together |
| Motor spins the blade | revolute joint on the motor shaft |

**Just the parts:** upload [`step/face_fan_assembly.step`](step/face_fan_assembly.step)
in the Fusion Data Panel (or File > Open). Same 43 named, coloured
components, without joints. Every part is also its own file in
[`step/parts/`](step/parts/), placed where it belongs, so you can insert only
the ones you want (Insert > Insert into Current Design).

## What is in the model

**Electronic parts**

| Component | Detail |
|---|---|
| ELEGOO MEGA 2560 R3 | PCB with the 6 mounting holes, header sockets (pin 3, 8, 9, 10, GND in the right places), USB-B, DC jack, ATmega2560, 16U2, crystal, reset button, ICSP, regulator, capacitors |
| Breadboard 830 | all 830 holes, middle gap, + / - rail lines |
| Power supply module | PCB, rail pins in all 4 rails, DC jack, USB-A, power button, regulator, capacitors, LED, both jumpers on 5V |
| L293D motor driver | DIP-16 across the middle gap, columns 10-17, notch on the left |
| SG90 servo | case, tabs, gear top, output spline, cable with 3-pin connector |
| Servo horn | long 2-arm horn with its holes |
| DC motor | 130-size can, end cap, front bush, shaft, terminals |
| Fan blade | 4 pitched blades on a hub |
| 9V battery | case, wrap, snaps |
| 9V battery clip with DC plug | clip, red and black wires, barrel plug in the power module |

**Wires** (colours match the [wiring pictures](../wiring/))

| Wire | From | To |
|---|---|---|
| Red | L293D pin 16 (a10) | front + rail |
| Black x2 | L293D pins 13, 12 (a13, a14) | front - rail |
| Black x2 | L293D pins 4, 5 (i13, i14) | back - rail |
| Red | L293D pin 8 (i17) | back + rail |
| Purple | Mega 10 | L293D pin 1 (j10) |
| Blue | Mega 9 | L293D pin 2 (j11) |
| Cyan | Mega 8 | L293D pin 7 (j16) |
| Black | Mega GND | back - rail |
| Brown | servo connector | back - rail |
| Red | servo connector | back + rail |
| Orange | servo connector | Mega 3 |
| Motor leads red / black | motor terminals | j12 / j15 |
| USB cable | Mega USB-B | laptop |

**Screws and nuts**

| Screw | Where |
|---|---|
| 6 x M3 x 10 pan head + 6 x M3 nut | Mega through the Mega mount into the base plate |
| 2 x M3 x 8 pan head + 2 x M3 nut | servo tower flange to the base plate |
| 2 x M2 x 8 pan head (from the SG90 bag) | servo tabs to the tower |
| 1 x M2 x 6 pan head | fan bracket + horn to the servo shaft |

## Printed parts (6 separate prints)

Every holder is its own print. They sit on a base plate: small pegs on the
plate drop into holes under the tray and the battery holder, and M3 screws
with nuts hold the servo tower and the Mega mount.

| Put together | Pulled apart |
|:---:|:---:|
| ![printed parts](renders/printed_parts.png) | ![printed parts apart](renders/printed_parts_exploded.png) |

| # | Part | STL to slice | Size (mm) | Holds | Attaches with |
|---|---|---|---|---|---|
| 1 | Base plate | [`stl/print/1_base_plate.stl`](stl/print/1_base_plate.stl) | 178 x 157 x 7 | everything | 6 pegs on top, 8 nut pockets underneath |
| 2 | Servo tower | [`stl/print/2_servo_tower.stl`](stl/print/2_servo_tower.stl) | 46 x 28 x 44 | SG90 servo | 2 x M3 x 8 + nuts through its back flange |
| 3 | Breadboard tray | [`stl/print/3_breadboard_tray.stl`](stl/print/3_breadboard_tray.stl) | 170 x 72 x 4 | breadboard + power module | 3 pegs |
| 4 | Mega mount | [`stl/print/4_mega_mount.stl`](stl/print/4_mega_mount.stl) | 89 x 55 x 5 | ELEGOO MEGA 2560 R3 | the 6 Mega screws go through it into nuts |
| 5 | Battery holder | [`stl/print/5_battery_holder.stl`](stl/print/5_battery_holder.stl) | 68 x 38 x 10 | 9V battery + clip | 3 pegs |
| 6 | Fan bracket | [`stl/print/6_fan_bracket.stl`](stl/print/6_fan_bracket.stl) | 41 x 39 x 25 | DC motor + fan blade | servo horn + M2 x 6 screw |

Each STL lies flat at the middle of the bed, ready to slice. The same parts as
STEP files (to edit in Fusion) are in [`step/print/`](step/print/).

| Fan head | Bracket, top | Bracket, underneath |
|:---:|:---:|:---:|
| ![fan head](renders/fan_head.png) | ![bracket](renders/printed_bracket.png) | ![bracket underneath](renders/printed_bracket_under.png) |

**One-piece option:** [`stl/face_fan_base.stl`](stl/face_fan_base.stl) is the
plate and all holders as a single print (Mega held by 6 x M3 x 6 screws into
the standoffs, no nuts), plus [`stl/face_fan_bracket.stl`](stl/face_fan_bracket.stl).

### Print settings

| Setting | Value |
|---|---|
| Material | PLA or PETG |
| Layer height | 0.2 mm |
| Walls | 3 |
| Infill | 20 % |
| Supports | none |
| Orientation | as the file comes (flat side on the bed) |

The base plate needs a bed of at least 180 x 160 mm; every other part fits a
small printer.

### Putting it together

1. **Nuts:** press the 8 M3 nuts into the hex pockets under the base plate.
2. **Servo tower:** stand it at the front middle of the plate, flange at the
   back, and fix it with 2 M3 x 8 screws into the nuts.
3. **Tray and battery holder:** push them onto their pegs.
4. **Mega:** put the Mega mount on the plate, lay the Mega on its standoffs
   (USB and power jack out of the left side) and fix both with the 6 M3 x 10
   screws into the nuts.
5. **Servo:** push the SG90 into the tower from the top, cable end towards the
   slot, so its tabs rest on the tower. Fix it with the two M2 x 8 tab screws.
6. **Horn and bracket:** press the long 2-arm horn onto the servo, pointing
   left to right, with the servo turned to the middle (90). Lay the bracket on
   it so the horn drops into the pocket underneath and the motor sleeve points
   to the front. Fix both with the M2 x 6 screw through the centre hole.
7. **Motor:** slide the motor into the sleeve from the back, shaft first,
   flat sides up and down, until it stops at the front lip. Push the fan blade
   on the shaft.
8. **Breadboard:** peel the backing and stick it into the tray. The power
   module sits on its left end.
9. **Battery:** clip it, drop it into the holder with the clip at the open
   end, and plug the DC plug into the power module.
10. **Wires:** as in the tables above, or step by step with the
    [wiring pictures](../wiring/).

## Fit (checked by the script)

`python cad/face_fan_cad.py` builds everything and checks it. Current result:
every check passes.

| Check | Result |
|---|---|
| Separate printed parts against each other | no overlap, every peg fits its hole (0.15 mm gap) |
| Every part, wire and cable against the printed parts | no clash |
| Every wire against the boards, chip, servo and battery | no clash |
| Turning parts at -90, -45, 0, +45, +90 degrees | no clash with the base, bracket or servo |
| Spinning blade from -90 to +90 degrees | clears the base, every part and every wire |
| Blade tip height above the base | 36.6 mm |
| Servo tabs on the tower top | 1.5 mm to spare at each end |
| Drop-in gaps (servo, breadboard, battery, horn) | 0.25 mm each side |
| Motor sleeve | 0.15 mm gap + 0.2 mm crush ribs each side |

## Model versions

The 3D model has its own version number in [`MODEL_VERSION`](MODEL_VERSION),
separate from the app version. Each model version is a tagged release
(`model-v1`, `model-v2`, ...) with the Fusion files attached.

| Model | Date | What's in it |
|---|---|---|
| [v1](https://github.com/PhamAnhHoangg/ELEGOO-2560-fan-OpenCV/releases/tag/model-v1) | 2026-12-08 | First model: 6 separate printed parts (base plate, servo tower, breadboard tray, Mega mount, battery holder, fan bracket), every electronic part, 13 jumper wires, motor leads, USB cable, 11 screws with nuts (43 components), Fusion script with servo and blade joints |

## Change a size

All sizes are at the top of [`face_fan_cad.py`](face_fan_cad.py); the detailed
part models are in [`kit_models.py`](kit_models.py). Measure your part, change
the number and run the script again: it remakes every STEP and STL file and
repeats the checks.

```
pip install cadquery
python cad/face_fan_cad.py         # parts + fit checks (about a minute)
python cad/render_previews.py      # preview pictures (Linux needs a display or xvfb-run)
python cad/export_ros_meshes.py    # same model for the ROS 2 sim in RViz (URDF + meshes)
```

Numbers worth checking on your parts first:

| Number | Default | What it is |
|---|---|---|
| `MOT_D`, `MOT_FLAT`, `MOT_LEN` | 20.4, 15.2, 25.2 | motor body: across the round side, across the flats, length |
| `BLADE_D` | 75 | fan blade, tip to tip |
| `BB_L`, `BB_W` | 165, 55 | breadboard |
| `HORN_LEN` | 35 | long servo horn, tip to tip |
| `FIT`, `SNUG` | 0.25, 0.15 | printer gaps: make bigger if parts don't go in, smaller if loose |
| `MEGA_FIX` | `"screws"` | `"pins"` swaps the screw standoffs for press-fit pins |
