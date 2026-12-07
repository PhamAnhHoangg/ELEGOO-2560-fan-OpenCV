# 3D-printed body

Two printed parts hold every piece of the face fan.

| Printed part | File to slice | Size | What it holds |
|---|---|---|---|
| Base | [`stl/face_fan_base.stl`](stl/face_fan_base.stl) | 178 x 157 x 47 mm | ELEGOO Mega 2560 (6 press-fit pins), breadboard + power module (tray), 9V battery (cradle), SG90 servo (tower) |
| Fan bracket | [`stl/face_fan_bracket.stl`](stl/face_fan_bracket.stl) | 41 x 39 x 25 mm | DC motor with fan blade, clamped to the servo horn |

| Everything in place | Printed base | Fan head |
|:---:|:---:|:---:|
| ![assembly](renders/assembly.png) | ![base](renders/printed_base.png) | ![fan head](renders/fan_head.png) |

| Fan bracket, top | Fan bracket, underneath (horn pocket) | From the back |
|:---:|:---:|:---:|
| ![bracket](renders/printed_bracket.png) | ![bracket underneath](renders/printed_bracket_under.png) | ![back](renders/assembly_back.png) |

## Open it in Fusion

- [`step/face_fan_assembly.step`](step/face_fan_assembly.step): both printed
  parts with the Mega, breadboard, power module, battery, servo, horn, motor and
  blade in place, each one its own named, coloured component. Upload it in the
  Fusion Data Panel (or File > Open) to see how it all fits.
- [`step/face_fan_base.step`](step/face_fan_base.step) and
  [`step/face_fan_bracket.step`](step/face_fan_bracket.step): the two printed
  parts alone, as solid bodies you can edit (add your name with Emboss, round
  more edges, and so on).

## Print settings

| Setting | Value |
|---|---|
| Material | PLA or PETG |
| Layer height | 0.2 mm |
| Walls | 3 |
| Infill | 20 % |
| Supports | none |
| Orientation | as the file comes: base flat on the bed, bracket with its flat plate on the bed |

The base needs a bed of at least 180 x 160 mm. The motor sleeve's top is flat,
so it bridges without supports.

## Putting it together

1. **Servo:** push the SG90 into the tower from the top, wire end towards the
   slot, so its tabs rest on the tower. Fix it with the two tab screws from the
   servo bag.
2. **Horn and bracket:** press the long 2-arm horn onto the servo, pointing
   left to right, with the servo turned to the middle (90). Lay the bracket on
   it so the horn drops into the pocket underneath and the motor sleeve points
   to the front. Fix both with the servo's horn screw through the centre hole.
3. **Motor:** slide the motor into the sleeve from the back, shaft first,
   flat sides up and down, until it stops at the front lip. The ribs inside
   hold it tight. Push the fan blade on the shaft.
4. **Breadboard:** peel the backing and stick it into the tray. The power
   module stays on its left end as before.
5. **Mega:** line its 6 holes up with the pins and press down near each pin
   until the board sits on all 6 posts. USB and power jack point out of the left side.
6. **Battery:** drop the 9V battery into the cradle, clip cable out of the end.

The wiring does not change: follow the [wiring steps](../wiring/).

## Fit (checked by the script)

`python cad/face_fan_cad.py` builds the parts and checks them with the kit
parts in place. Current result: every check passes.

| Check | Result |
|---|---|
| Parts clash at -90, -45, 0, +45, +90 degrees of servo turn | none |
| Spinning blade (75 mm) clears the base and the tower | yes, at every angle |
| Blade tip height above the base | 36.6 mm |
| Blade distance from the turning axis / tower corner | 31.8 mm / 24.8 mm |
| Servo tabs on the tower top | 1.5 mm to spare at each end |
| Drop-in gaps (servo, breadboard, battery, horn) | 0.25 mm each side |
| Motor sleeve | 0.15 mm gap + 0.2 mm crush ribs each side |
| Mega pins | 3.3 mm split pin in the 3.2 mm hole |

## Change a size

All sizes are at the top of [`face_fan_cad.py`](face_fan_cad.py). Measure your
part, change the number and run the script again: it remakes the STEP and STL
files and repeats the checks.

```
pip install cadquery
python cad/face_fan_cad.py         # parts + fit checks
python cad/render_previews.py      # preview pictures (Linux needs a display or xvfb-run)
```

Numbers worth checking on your parts first:

| Number | Default | What it is |
|---|---|---|
| `MOT_D`, `MOT_FLAT`, `MOT_LEN` | 20.4, 15.2, 25.2 | motor body: across the round side, across the flats, length |
| `BLADE_D` | 75 | fan blade, tip to tip |
| `BB_L`, `BB_W` | 165, 55 | breadboard |
| `HORN_LEN` | 35 | long servo horn, tip to tip |
| `FIT`, `SNUG` | 0.25, 0.15 | printer gaps: make bigger if parts don't go in, smaller if loose |
| `MEGA_FIX` | `"pins"` | `"screws"` swaps the pins for M3 pilot holes |
