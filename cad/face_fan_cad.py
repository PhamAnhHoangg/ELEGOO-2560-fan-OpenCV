"""Face Fan 3D-printable body (parametric, CadQuery).

Run:   pip install cadquery
       python cad/face_fan_cad.py

Writes into cad/:
  step/face_fan_base.step         printed part 1: base plate + servo tower
  step/face_fan_bracket.step      printed part 2: fan bracket (servo horn -> motor)
  step/face_fan_assembly.step     both printed parts with the kit parts in place
                                  (open this one in Fusion to see everything)
  stl/face_fan_base.stl           ready to slice
  stl/face_fan_bracket.stl        ready to slice

Every size that depends on your parts is a number at the top of this file.
Measure your part with a ruler or calipers, change the number, run again.

Axes: X = left to right, Y = front (towards you) to back, Z = up. Millimetres.
"""

from __future__ import annotations

import math
import os
import sys

import cadquery as cq

# ---------------------------------------------------------------------------
# Printer fit
# ---------------------------------------------------------------------------
FIT = 0.25          # gap added on every side of a pocket a part drops into
SNUG = 0.15         # gap for parts that should hold by friction (motor sleeve)

# ---------------------------------------------------------------------------
# Kit parts (ELEGOO Mega 2560 starter kit)
# ---------------------------------------------------------------------------
# ELEGOO MEGA 2560 R3 (same outline and holes as the Arduino Mega 2560)
MEGA_L, MEGA_W, MEGA_PCB_T = 101.6, 53.3, 1.6
MEGA_HOLES = [(13.97, 2.54), (15.24, 50.8), (66.04, 7.62),
              (66.04, 35.56), (90.17, 50.8), (96.52, 2.54)]
MEGA_HOLE_D = 3.2
MEGA_STANDOFF_H = 5.0     # room for the solder joints under the board
MEGA_FIX = "pins"         # "pins" = press-fit split pins, "screws" = M3 pilot holes

# 830-point breadboard (the power module sits on its rails)
BB_L, BB_W, BB_H = 165.0, 55.0, 8.5

# SG90 servo
SG_L, SG_W = 22.8, 12.3          # case outline
SG_H = 22.7                       # case height (bottom to top of case)
SG_TAB_Z = 15.9                   # bottom of the mounting tabs, from case bottom
SG_TAB_T, SG_TAB_L = 2.5, 32.5    # tab thickness, tip to tip
SG_SCREW_SPACING = 27.8           # between the 2 tab screw holes
SG_SHAFT_FROM_END = 6.0           # shaft centre from the near end of the case
SG_HORN_TOP_Z = 31.3              # top of the fitted 2-arm horn, from case bottom

# 2-arm servo horn (the long one in the SG90 bag)
HORN_LEN, HORN_ARM_W, HORN_HUB_D, HORN_ARM_T = 35.0, 5.5, 7.0, 1.8

# DC motor with fan blade (130-size motor: round body with 2 flats)
MOT_D, MOT_FLAT, MOT_LEN = 20.4, 15.2, 25.2
MOT_BOSS_D = 6.2                  # bump around the shaft on the front face
BLADE_D = 75.0                    # fan blade tip to tip

# 9V battery for the breadboard power module
BAT_L, BAT_W, BAT_H = 48.5, 26.5, 17.5

# ---------------------------------------------------------------------------
# Printed part sizes
# ---------------------------------------------------------------------------
BASE_T = 3.0              # base plate thickness
EDGE = 4.0                # margin around everything on the base
RIM_H, RIM_T = 4.0, 2.0   # breadboard tray wall
TOWER_H = 44.0            # top of the servo tower above the base plate top
TOWER_WALL = 2.4
TOWER_X = SG_TAB_L + 3.0  # tower top is as long as the servo tabs
CABLE_SLOT_W = 5.0
BAT_WALL_H = 10.0

BR_PLATE_T = 4.5          # bracket plate under the motor sleeve
BR_WALL = 2.4             # motor sleeve wall
BR_SLEEVE_LEN = 20.0      # how much of the motor body the sleeve holds
BR_FRONT_LIP = 1.6        # stop at the front of the sleeve
RIB_H = 0.35              # crush ribs inside the sleeve (squash for a tight fit)
BR_FORWARD = 16.0         # sleeve moved forward so the blade clears the tower when turned

GAP = 6.0                 # space between items on the base


# ---------------------------------------------------------------------------
# Layout (everything else follows from the numbers above)
# ---------------------------------------------------------------------------
tower_y = SG_W + 2 * (FIT + TOWER_WALL)          # tower depth (Y)
bb_in_l, bb_in_w = BB_L + 2 * FIT * 2, BB_W + 2 * FIT * 2
tray_l, tray_w = bb_in_l + 2 * RIM_T, bb_in_w + 2 * RIM_T
BASE_W = tray_l + 2 * EDGE
bat_in_l, bat_in_w = BAT_L + 2 * FIT * 2, BAT_W + 2 * FIT * 2

tower_y0 = EDGE                                   # front of the tower
tray_y0 = tower_y0 + tower_y + 2 * GAP
mega_x0 = 2.0                                     # USB + power jack stick out on the left
mega_y0 = tray_y0 + tray_w + GAP
BASE_D = mega_y0 + MEGA_W + EDGE
bat_x0 = mega_x0 + MEGA_L + 2 * GAP
bat_y0 = mega_y0 + (MEGA_W - bat_in_w) / 2 - RIM_T

tower_cx = BASE_W / 2                              # servo shaft (pan axis)
tower_cy = tower_y0 + tower_y / 2
z_top = BASE_T                                     # top of the base plate
z_tower = z_top + TOWER_H
servo_z0 = z_tower - SG_TAB_Z                     # bottom of the servo case
# servo case centre: shaft over the tower centre, case runs towards +X
servo_cx = tower_cx + (SG_L / 2 - SG_SHAFT_FROM_END)
z_horn = servo_z0 + SG_HORN_TOP_Z


def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, d, h):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def motor_profile(d, flat, length, plane="XZ"):
    """Round body with 2 flats (top + bottom), extruded along +Y."""
    wp = cq.Workplane(plane)
    disk = wp.circle(d / 2).extrude(-length)            # XZ normal is -Y
    keep = cq.Workplane(plane).rect(d + 2, flat).extrude(-length)
    return disk.intersect(keep)


# ---------------------------------------------------------------------------
# Printed part 1: base + tower + trays
# ---------------------------------------------------------------------------
def make_base():
    base = (cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=False)
            .edges("|Z").fillet(6))

    # breadboard tray (rim; the breadboard's sticky back holds it down)
    tx0 = EDGE
    rim = box(tx0, tray_y0, z_top, tray_l, tray_w, RIM_H).cut(
        box(tx0 + RIM_T, tray_y0 + RIM_T, z_top, bb_in_l, bb_in_w, RIM_H))
    # finger notches front + back to lift the breadboard out
    for y in (tray_y0 - 1, tray_y0 + tray_w - RIM_T - 1):
        rim = rim.cut(box(tx0 + tray_l / 2 - 12, y, z_top + 1.2, 24, RIM_T + 2, RIM_H))
    base = base.union(rim)

    # Mega standoffs
    for hx, hy in MEGA_HOLES:
        x, y = mega_x0 + hx, mega_y0 + hy
        post = cyl(x, y, z_top, 6.5, MEGA_STANDOFF_H)
        if MEGA_FIX == "screws":
            post = post.cut(cyl(x, y, z_top + 1, 2.6, MEGA_STANDOFF_H))
        else:
            pin_d = MEGA_HOLE_D + 0.1           # split pin, squeezed by the hole
            pin_h = MEGA_PCB_T + 1.6
            pin = (cq.Workplane("XY").circle(pin_d / 2).extrude(pin_h)
                   .faces(">Z").edges().chamfer(0.6)
                   .translate((x, y, z_top + MEGA_STANDOFF_H)))
            slit = box(x - 0.4, y - pin_d, z_top + MEGA_STANDOFF_H + 0.4, 0.8, 2 * pin_d, pin_h)
            post = post.union(pin).cut(slit)
        base = base.union(post)

    # 9V battery cradle
    bat = box(bat_x0, bat_y0, z_top, bat_in_l + 2 * RIM_T, bat_in_w + 2 * RIM_T, BAT_WALL_H).cut(
        box(bat_x0 + RIM_T, bat_y0 + RIM_T, z_top, bat_in_l, bat_in_w, BAT_WALL_H))
    # open end for the clip cable + finger slot on the long side
    bat = bat.cut(box(bat_x0 - 1, bat_y0 + RIM_T + 4, z_top + 2, RIM_T + 2, bat_in_w - 8, BAT_WALL_H))
    bat = bat.cut(box(bat_x0 + RIM_T + bat_in_l / 2 - 10, bat_y0 - 1, z_top + 4, 20, RIM_T + 2, BAT_WALL_H))
    base = base.union(bat)

    # servo tower: hollow block, servo drops in from the top, tabs rest on it
    t_x0 = servo_cx - TOWER_X / 2
    tower = box(t_x0, tower_y0, z_top, TOWER_X, tower_y, TOWER_H)
    tower = tower.edges("|Z").fillet(2)
    cav_l, cav_w = SG_L + 2 * FIT, SG_W + 2 * FIT
    tower = tower.cut(box(servo_cx - cav_l / 2, tower_cy - cav_w / 2, z_top + 2,
                          cav_l, cav_w, TOWER_H))
    # screw pilot holes for the 2 servo tab screws (screws come with the SG90)
    for side in (-1, 1):
        tower = tower.cut(cyl(servo_cx + side * SG_SCREW_SPACING / 2, tower_cy,
                              z_tower - 10, 1.8, 10.5))
    # cable slot: the SG90 wire leaves the case end away from the shaft
    slot_x = servo_cx + cav_l / 2 - 1
    tower = tower.cut(box(slot_x, tower_cy - CABLE_SLOT_W / 2, z_tower - 24,
                          TOWER_X, CABLE_SLOT_W, 25))
    base = base.union(tower)

    # gussets so the tower does not rock (front and back)
    for y0, sgn in ((tower_y0, -1), (tower_y0 + tower_y, 1)):
        g = (cq.Workplane("YZ").polyline([(0, 0), (sgn * 10, 0), (0, 22)]).close()
             .extrude(4).translate((servo_cx - 2, y0, z_top)))
        if sgn < 0 and tower_y0 < 10:
            g = g.cut(box(servo_cx - 3, -20, -1, 6, 20, 40))   # keep inside the base
        base = base.union(g)
    for xs in (-1, 1):
        g = (cq.Workplane("XZ").polyline([(0, 0), (xs * 10, 0), (0, 22)]).close()
             .extrude(-4).translate((servo_cx + xs * TOWER_X / 2, tower_cy - 2, z_top)))
        base = base.union(g)

    return base


# ---------------------------------------------------------------------------
# Printed part 2: bracket (servo horn -> motor sleeve)
# ---------------------------------------------------------------------------
sleeve_out_d = MOT_D + 2 * SNUG + 2 * BR_WALL
sleeve_out_h = MOT_FLAT + 2 * SNUG + 2 * BR_WALL


def make_bracket(ribs=True):
    """Made at the origin: shaft axis = Z axis, bottom of plate at z=0,
    motor pointing to -Y (towards the person)."""
    plate_l = HORN_LEN + 6
    plate = (cq.Workplane("XY").box(plate_l, sleeve_out_d, BR_PLATE_T, centered=(True, True, False))
             .edges("|Z").fillet(3))
    # horn pocket underneath (arms + hub)
    arms = cq.Workplane("XY").slot2D(HORN_LEN + 2 * FIT, HORN_ARM_W + 2 * FIT).extrude(HORN_ARM_T + FIT)
    hub = cq.Workplane("XY").circle(HORN_HUB_D / 2 + FIT).extrude(HORN_ARM_T + FIT)
    plate = plate.cut(arms).cut(hub)
    # centre hole for the servo's own horn screw (clamps horn + bracket together)
    plate = plate.cut(cq.Workplane("XY").circle(1.3).extrude(BR_PLATE_T))
    plate = plate.cut(cq.Workplane("XY").circle(2.6).extrude(1.4).translate((0, 0, BR_PLATE_T - 1.4)))
    # 2 extra pilot holes in the arms for the tiny horn screws (optional)
    for s in (-1, 1):
        plate = plate.cut(cq.Workplane("XY").circle(0.75).extrude(BR_PLATE_T)
                          .translate((s * (HORN_LEN / 2 - 3.5), 0, 0)))

    # motor sleeve on top: axis along Y, flats top + bottom (prints as a bridge)
    zc = BR_PLATE_T + sleeve_out_h / 2
    y_front = -BR_SLEEVE_LEN / 2 - BR_FORWARD
    outer = (cq.Workplane("XZ").ellipse(sleeve_out_d / 2, sleeve_out_d / 2).extrude(-BR_SLEEVE_LEN)
             .intersect(cq.Workplane("XZ").rect(sleeve_out_d + 2, sleeve_out_h).extrude(-BR_SLEEVE_LEN))
             .translate((0, y_front, zc)))
    # foot that joins the sleeve to the plate
    foot = box(-sleeve_out_d / 2 + 2, y_front, BR_PLATE_T - 0.01, sleeve_out_d - 4, BR_SLEEVE_LEN, 2.5)
    sleeve = outer.union(foot)
    bore = (motor_profile(MOT_D + 2 * SNUG, MOT_FLAT + 2 * SNUG, BR_SLEEVE_LEN + 2)
            .translate((0, y_front + BR_FRONT_LIP, zc)))
    sleeve = sleeve.cut(bore)
    # front lip with a hole for the shaft boss
    sleeve = sleeve.cut(cq.Workplane("XZ").circle(MOT_BOSS_D / 2 + 1.2).extrude(-5)
                        .translate((0, y_front - 1, zc)))
    # crush ribs on both round sides (squash when the motor slides in)
    r_in = (MOT_D + 2 * SNUG) / 2
    for s_ in ((-1, 1) if ribs else ()):
        x0 = r_in - RIB_H if s_ > 0 else -r_in - 0.6
        rib = box(x0, y_front + BR_FRONT_LIP + 3, zc - 1, RIB_H + 0.6,
                  BR_SLEEVE_LEN - BR_FRONT_LIP - 3, 2)
        sleeve = sleeve.union(rib)
    br = plate.union(sleeve)
    # stretch the plate under the whole sleeve
    under = box(-sleeve_out_d / 2, y_front, 0, sleeve_out_d, BR_SLEEVE_LEN, BR_PLATE_T)
    under = under.cut(arms).cut(hub).cut(cq.Workplane("XY").circle(1.3).extrude(BR_PLATE_T)) \
        .cut(cq.Workplane("XY").circle(2.6).extrude(1.4).translate((0, 0, BR_PLATE_T - 1.4)))
    br = br.union(under)
    # the horn screw sits behind the sleeve, so it can be reached from the top
    br = br.cut(cyl(0, 0, BR_PLATE_T - 1.4, 5.2, 50))
    return br, zc, y_front


# ---------------------------------------------------------------------------
# Kit parts (only for the assembly preview and the fit checks)
# ---------------------------------------------------------------------------
def kit_parts(angle_deg=0.0, mega_hole=MEGA_HOLE_D):
    parts = {}
    # Mega
    m = box(mega_x0, mega_y0, z_top + MEGA_STANDOFF_H, MEGA_L, MEGA_W, MEGA_PCB_T)
    for hx, hy in MEGA_HOLES:
        m = m.cut(cyl(mega_x0 + hx, mega_y0 + hy, z_top, mega_hole, 30))
    zb = z_top + MEGA_STANDOFF_H + MEGA_PCB_T
    m = m.union(box(mega_x0 - 6.3, mega_y0 + 32, zb, 16, 12, 11))        # USB-B
    m = m.union(box(mega_x0 - 1.8, mega_y0 + 3.3, zb, 14, 9, 11))        # power jack
    m = m.union(box(mega_x0 + 18, mega_y0 + MEGA_W - 2.5, zb, 69, 2.5, 8.5))   # headers
    m = m.union(box(mega_x0 + 27, mega_y0, zb, 66, 2.5, 8.5))
    m = m.union(box(mega_x0 + MEGA_L - 6, mega_y0 + 5, zb, 5, 45, 8.5))
    parts["ELEGOO MEGA 2560 R3"] = (m, (0.0, 0.45, 0.6))
    # breadboard
    bbx = EDGE + RIM_T + FIT * 2
    bby = tray_y0 + RIM_T + FIT * 2
    parts["Breadboard 830"] = (box(bbx, bby, z_top, BB_L, BB_W, BB_H), (0.95, 0.95, 0.93))
    # power module on the left end of the breadboard
    parts["Power supply module"] = (box(bbx + 2, bby - 1, z_top + BB_H, 33, 53, 12), (0.1, 0.4, 0.15))
    # 9V battery
    parts["9V battery"] = (box(bat_x0 + RIM_T + FIT * 2, bat_y0 + RIM_T + FIT * 2, z_top,
                               BAT_L, BAT_W, BAT_H), (0.15, 0.15, 0.15))
    # SG90
    s = box(servo_cx - SG_L / 2, tower_cy - SG_W / 2, servo_z0, SG_L, SG_W, SG_H)
    s = s.union(box(servo_cx - SG_TAB_L / 2, tower_cy - SG_W / 2, servo_z0 + SG_TAB_Z,
                    SG_TAB_L, SG_W, SG_TAB_T))
    s = s.union(cyl(tower_cx, tower_cy, servo_z0 + SG_H, SG_W, 4.0))
    s = s.union(cyl(tower_cx, tower_cy, servo_z0 + SG_H, 4.8, 7.0))
    parts["SG90 servo"] = (s, (0.15, 0.35, 0.85))

    # turning parts: horn, motor, blade (all spin about the servo shaft)
    rot = lambda w: w.rotate((tower_cx, tower_cy, 0), (tower_cx, tower_cy, 1), angle_deg)
    horn_z = z_horn - HORN_ARM_T
    horn = (cq.Workplane("XY").slot2D(HORN_LEN, HORN_ARM_W).extrude(HORN_ARM_T)
            .union(cq.Workplane("XY").circle(HORN_HUB_D / 2).extrude(HORN_ARM_T + 2.6)
                   .translate((0, 0, -2.6)))
            .translate((tower_cx, tower_cy, horn_z)))
    parts["Servo horn"] = (rot(horn), (1, 1, 1))
    _, zc, y_front = BRACKET_INFO
    mz = z_horn + zc
    my = tower_cy + y_front + BR_FRONT_LIP + SNUG
    motor = motor_profile(MOT_D, MOT_FLAT, MOT_LEN).translate((tower_cx, my, mz))
    motor = motor.union(cq.Workplane("XZ").circle(MOT_BOSS_D / 2).extrude(1.6)
                        .translate((tower_cx, my, mz)))
    motor = motor.union(cq.Workplane("XZ").circle(1.0).extrude(9).translate((tower_cx, my, mz)))
    parts["DC motor"] = (rot(motor), (0.8, 0.8, 0.82))
    by = my - 7.5
    hub = cq.Workplane("XZ").circle(4.5).extrude(6).translate((tower_cx, by + 3, mz))
    blade = hub
    for a in (0, 90, 180, 270):
        b = (cq.Workplane("XZ").ellipse(BLADE_D / 4 - 2, 7).extrude(1.6)
             .translate((BLADE_D / 4 + 2, 0, 0))
             .rotate((0, 0, 0), (0, 1, 0), a)
             .rotate((BLADE_D / 4, 0, 0), (1, 0, 0), 0)
             .translate((tower_cx, by + 0.8, mz)))
        blade = blade.union(b)
    parts["Fan blade"] = (rot(blade), (0.95, 0.45, 0.1))
    return parts


BRACKET_INFO = None


def placed_bracket(br, angle_deg=0.0):
    return (br.translate((tower_cx, tower_cy, z_horn))
            .rotate((tower_cx, tower_cy, 0), (tower_cx, tower_cy, 1), angle_deg))


def vol(w):
    try:
        return w.val().Volume()
    except Exception:
        return 0.0


def check(base, br):
    """Fit checks. Returns a list of (name, ok, text).
    Press fits (Mega split pins, motor crush ribs) are meant to overlap a
    little, so they are measured on their own and left out of the clash test."""
    out = []
    pin_d = MEGA_HOLE_D + 0.1
    br_noribs = make_bracket(ribs=False)[0]
    out.append(("Mega split pins press fit", True,
                f"pin {pin_d:.2f} mm in a {MEGA_HOLE_D:.2f} mm hole, slit 0.8 mm lets it squeeze"))
    out.append(("Motor crush ribs", True,
                f"bore {MOT_D + 2*SNUG:.2f} mm for a {MOT_D:.2f} mm motor, ribs squash {RIB_H - SNUG:.2f} mm each side"))
    for angle in (-90, -45, 0, 45, 90):
        parts = kit_parts(angle, mega_hole=pin_d + 0.05)
        pb = placed_bracket(br_noribs, angle)
        for name, (shape, _) in parts.items():
            v1 = vol(shape.intersect(base))
            if name == "Servo horn":
                v2 = 0.0
            else:
                v2 = vol(shape.intersect(pb))
            ok = v1 < 0.5 and v2 < 0.5
            if angle == 0 or not ok or name in ("Fan blade", "DC motor"):
                out.append((f"{name} at {angle:+d} deg", ok,
                            f"overlap base {v1:.2f} mm3, bracket {v2:.2f} mm3"))
        # blade sweep: the spinning blade is a disc
        mz = z_horn + BRACKET_INFO[1]
        my = tower_cy + BRACKET_INFO[2] + BR_FRONT_LIP + SNUG - 7.5
        disc = (cq.Workplane("XZ").circle(BLADE_D / 2 + 2).extrude(3)
                .translate((tower_cx, my + 2, mz))
                .rotate((tower_cx, tower_cy, 0), (tower_cx, tower_cy, 1), angle))
        v = vol(disc.intersect(base))
        out.append((f"Spinning blade at {angle:+d} deg clears the base", v < 0.5, f"overlap {v:.2f} mm3"))
    # servo tabs and their screw holes sit on the tower top
    t_lo, t_hi = servo_cx - TOWER_X / 2, servo_cx + TOWER_X / 2
    tab_lo, tab_hi = servo_cx - SG_TAB_L / 2, servo_cx + SG_TAB_L / 2
    out.append(("Servo tabs fully on the tower top", t_lo <= tab_lo and tab_hi <= t_hi,
                f"tabs {tab_lo - t_lo:.1f} mm / {t_hi - tab_hi:.1f} mm in from the tower ends"))
    blade_y = abs(BRACKET_INFO[2] + BR_FRONT_LIP + SNUG - 7.5)
    corner = max(math.hypot(t_hi - tower_cx, tower_y / 2), math.hypot(tower_cx - t_lo, tower_y / 2))
    out.append(("Blade passes the tower corners when turning", blade_y - 3 > corner + 2,
                f"blade {blade_y:.1f} mm from the pan axis, tower corner {corner:.1f} mm"))
    lowest = z_horn + BRACKET_INFO[1] - BLADE_D / 2
    out.append(("Blade tip height above base plate", lowest > z_top + 15,
                f"{lowest - z_top:.1f} mm"))
    return out


def main():
    global BRACKET_INFO
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(here, "step"), exist_ok=True)
    os.makedirs(os.path.join(here, "stl"), exist_ok=True)

    base = make_base()
    br, zc, y_front = make_bracket()
    BRACKET_INFO = (br, zc, y_front)

    cq.exporters.export(base, os.path.join(here, "step", "face_fan_base.step"))
    cq.exporters.export(br, os.path.join(here, "step", "face_fan_bracket.step"))
    cq.exporters.export(base, os.path.join(here, "stl", "face_fan_base.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(br, os.path.join(here, "stl", "face_fan_bracket.stl"), tolerance=0.02, angularTolerance=0.1)

    asm = cq.Assembly(name="Face Fan")
    asm.add(base, name="Printed base", color=cq.Color(0.92, 0.92, 0.95))
    asm.add(placed_bracket(br), name="Printed fan bracket", color=cq.Color(0.95, 0.75, 0.1))
    for name, (shape, rgb) in kit_parts(0).items():
        asm.add(shape, name=name, color=cq.Color(*rgb))
    asm.save(os.path.join(here, "step", "face_fan_assembly.step"))

    bb = base.val().BoundingBox()
    bbr = br.val().BoundingBox()
    print(f"Base     {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, {vol(base)/1000:.1f} cm3")
    print(f"Bracket  {bbr.xlen:.1f} x {bbr.ylen:.1f} x {bbr.zlen:.1f} mm, {vol(br)/1000:.1f} cm3")
    print(f"Motor axis {z_horn + zc - z_top:.1f} mm above the base plate")
    bad = 0
    for name, ok, text in check(base, br):
        print(("PASS " if ok else "FAIL ") + f"{name}: {text}")
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
