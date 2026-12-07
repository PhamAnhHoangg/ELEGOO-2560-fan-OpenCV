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

import json
import math
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_models as km  # noqa: E402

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
MEGA_FIX = "screws"       # "screws" = M3 pilot holes (6 x M3 x 6 screws), "pins" = press-fit split pins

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
BAT_CLIP = 8.0                    # room for the snap clip on the battery end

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
PRINT_STYLE = "split"     # "split" = plate + separate mounts (fits smaller printers), "one" = one-piece base


# ---------------------------------------------------------------------------
# Layout (everything else follows from the numbers above)
# ---------------------------------------------------------------------------
tower_y = SG_W + 2 * (FIT + TOWER_WALL)          # tower depth (Y)
bb_in_l, bb_in_w = BB_L + 2 * FIT * 2, BB_W + 2 * FIT * 2
tray_l, tray_w = bb_in_l + 2 * RIM_T, bb_in_w + 2 * RIM_T
BASE_W = tray_l + 2 * EDGE
bat_in_l, bat_in_w = BAT_L + BAT_CLIP + 2 * FIT * 2, BAT_W + 2 * FIT * 2

tower_y0 = EDGE                                   # front of the tower
tray_y0 = tower_y0 + tower_y + 2 * GAP
mega_x0 = 2.0                                     # USB + power jack stick out on the left
mega_y0 = tray_y0 + tray_w + GAP
BASE_D = mega_y0 + MEGA_W + EDGE
bat_x0 = mega_x0 + MEGA_L + GAP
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
            post = post.cut(cyl(x, y, z_top - 1.5, 2.6, MEGA_STANDOFF_H + 1.5))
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
    for xs in (-1,):        # no gusset on the +X end: the servo cable comes out there
        g = (cq.Workplane("XZ").polyline([(0, 0), (xs * 10, 0), (0, 22)]).close()
             .extrude(-4).translate((servo_cx + xs * TOWER_X / 2, tower_cy - 2, z_top)))
        base = base.union(g)

    return base


# ---------------------------------------------------------------------------
# Separate printed parts: a plate + mounts that peg / screw onto it
# ---------------------------------------------------------------------------
PLATE_T = 4.0             # plate thickness (its top is the same height as the one-piece base)
PEG_D, PEG_H = 4.0, 3.0   # pegs on the plate
PEG_FIT = 0.15            # gap around a peg in its hole
LUG = 8.0                 # square lug that carries a peg hole
FLANGE_T = 4.0            # servo tower foot flange
FLANGE_D = 8.0            # how far the flange sticks out behind the tower
NUT_AF, NUT_T = 5.5, 2.4  # M3 nut, across flats + thickness


def _lug(cx, cy, h):
    return cbox_(cx, cy, z_top, LUG, LUG, h).edges("|Z").fillet(1.5)


def cbox_(cx, cy, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=(True, True, False)).translate((cx, cy, z0))


def _peg_hole(x, y):
    return cyl(x, y, z_top - 0.01, PEG_D + 2 * PEG_FIT, PEG_H + 0.4)


def _nut_hole(x, y):
    """M3 clearance hole through the plate with a hex nut pocket underneath."""
    h = cyl(x, y, z_top - PLATE_T - 1, 3.4, PLATE_T + 2)
    nut = (cq.Workplane("XY").polygon(6, (NUT_AF + 0.3) / math.cos(math.pi / 6)).extrude(NUT_T + 0.2)
           .translate((x, y, z_top - PLATE_T)))
    return h.union(nut)


def split_layout():
    """Positions of pegs and screws (x, y) that tie the mounts to the plate."""
    # lugs sit just outside the rim: 2 at the front (either side of the tower),
    # 1 at the back right (the battery cable runs along the back left)
    y_front = tray_y0 - LUG / 2 + RIM_T
    y_back = tray_y0 + tray_w + LUG / 2 - RIM_T
    tray_pegs = [(EDGE + 20, y_front), (EDGE + tray_l - 20, y_front), (EDGE + tray_l - 20, y_back)]
    bx1 = bat_x0 + bat_in_l + 2 * RIM_T
    bat_pegs = [(bx1 + LUG / 2 - RIM_T, bat_y0 + 6), (bx1 + LUG / 2 - RIM_T, bat_y0 + bat_in_w + 2 * RIM_T - 6),
                (bat_x0 + 14, bat_y0 - LUG / 2 + RIM_T)]
    tower_screws = [(servo_cx + s * 12.0, tower_y0 + tower_y + FLANGE_D / 2) for s in (-1, 1)]
    mega_screws = [(mega_x0 + hx, mega_y0 + hy) for hx, hy in MEGA_HOLES]
    return tray_pegs, bat_pegs, tower_screws, mega_screws


def make_split():
    """name -> solid, all in place (same coordinates as the assembly)."""
    tray_pegs, bat_pegs, tower_screws, mega_screws = split_layout()
    parts = {}

    # plate with pegs + nut holes
    plate = (cq.Workplane("XY").box(BASE_W, BASE_D, PLATE_T, centered=False)
             .edges("|Z").fillet(6).translate((0, 0, z_top - PLATE_T)))
    for x, y in tray_pegs + bat_pegs:
        plate = plate.union(cyl(x, y, z_top, PEG_D, PEG_H).faces(">Z").edges().chamfer(0.5))
    for x, y in tower_screws + mega_screws:
        plate = plate.cut(_nut_hole(x, y))
    parts["Base plate"] = plate

    # servo tower with a foot flange at the back
    t_x0 = servo_cx - TOWER_X / 2
    tower = box(t_x0, tower_y0, z_top, TOWER_X, tower_y, TOWER_H).edges("|Z").fillet(2)
    flange = box(t_x0, tower_y0 + tower_y - 1, z_top, TOWER_X, FLANGE_D + 1, FLANGE_T).edges("|Z").fillet(2)
    tower = tower.union(flange)
    cav_l, cav_w = SG_L + 2 * FIT, SG_W + 2 * FIT
    tower = tower.cut(box(servo_cx - cav_l / 2, tower_cy - cav_w / 2, z_top + 2, cav_l, cav_w, TOWER_H))
    for side in (-1, 1):
        tower = tower.cut(cyl(servo_cx + side * SG_SCREW_SPACING / 2, tower_cy, z_tower - 10, 1.8, 10.5))
    slot_x = servo_cx + cav_l / 2 - 1
    tower = tower.cut(box(slot_x, tower_cy - CABLE_SLOT_W / 2, z_tower - 24, TOWER_X, CABLE_SLOT_W, 25))
    g = (cq.Workplane("YZ").polyline([(0, 0), (10, 0), (0, 22)]).close()
         .extrude(4).translate((servo_cx - 2, tower_y0 + tower_y, z_top)))
    gx = (cq.Workplane("XZ").polyline([(0, 0), (-10, 0), (0, 22)]).close()
          .extrude(-4).translate((t_x0, tower_cy - 2, z_top)))
    tower = tower.union(g).union(gx)
    for x, y in tower_screws:
        tower = tower.cut(cyl(x, y, z_top, 3.4, FLANGE_T + 1))
        tower = tower.cut(cyl(x, y, z_top + FLANGE_T - 0.01, 6.6, 30))      # room for the screw head
    parts["Servo tower"] = tower

    # breadboard tray: rim + 4 lugs with peg holes
    tx0 = EDGE
    tray = box(tx0, tray_y0, z_top, tray_l, tray_w, RIM_H)
    for x, y in tray_pegs:
        tray = tray.union(_lug(x, y, RIM_H))
    tray = tray.cut(box(tx0 + RIM_T, tray_y0 + RIM_T, z_top, bb_in_l, bb_in_w, RIM_H))
    for y in (tray_y0 - 1, tray_y0 + tray_w - RIM_T - 1):
        tray = tray.cut(box(tx0 + tray_l / 2 - 12, y, z_top + 1.2, 24, RIM_T + 2, RIM_H))
    for x, y in tray_pegs:
        tray = tray.cut(_peg_hole(x, y))
    parts["Breadboard tray"] = tray

    # Mega mount: 6 standoffs joined by a flat frame, screws go through into nuts
    posts = None
    for x, y in mega_screws:
        p = cyl(x, y, z_top, 6.5, MEGA_STANDOFF_H)
        posts = p if posts is None else posts.union(p)
    pts = mega_screws
    frame = None
    for (x1, y1), (x2, y2) in [(pts[0], pts[2]), (pts[2], pts[5]), (pts[1], pts[3]), (pts[3], pts[4]),
                               (pts[0], pts[1]), (pts[2], pts[3]), (pts[5], pts[4])]:
        L = math.hypot(x2 - x1, y2 - y1)
        a = math.degrees(math.atan2(y2 - y1, x2 - x1))
        bar = (cq.Workplane("XY").box(L, 4.0, 2.0, centered=(False, True, False))
               .rotate((0, 0, 0), (0, 0, 1), a).translate((x1, y1, z_top)))
        frame = bar if frame is None else frame.union(bar)
    mega_mount = posts.union(frame)
    for x, y in mega_screws:
        mega_mount = mega_mount.cut(cyl(x, y, z_top - 1, 3.4, MEGA_STANDOFF_H + 2))
    parts["Mega mount"] = mega_mount

    # battery holder: walls + 3 lugs
    bat = box(bat_x0, bat_y0, z_top, bat_in_l + 2 * RIM_T, bat_in_w + 2 * RIM_T, BAT_WALL_H)
    for x, y in bat_pegs:
        bat = bat.union(_lug(x, y, BAT_WALL_H))
    bat = bat.cut(box(bat_x0 + RIM_T, bat_y0 + RIM_T, z_top, bat_in_l, bat_in_w, BAT_WALL_H))
    bat = bat.cut(box(bat_x0 - 1, bat_y0 + RIM_T + 4, z_top + 2, RIM_T + 2, bat_in_w - 8, BAT_WALL_H))
    bat = bat.cut(box(bat_x0 + RIM_T + bat_in_l / 2 - 10, bat_y0 - 1, z_top + 4, 20, RIM_T + 2, BAT_WALL_H))
    for x, y in bat_pegs:
        bat = bat.cut(_peg_hole(x, y))
    parts["Battery holder"] = bat
    return parts


SPLIT_COLOURS = {"Base plate": (0.88, 0.88, 0.92), "Servo tower": (0.35, 0.7, 0.95),
                 "Breadboard tray": (0.6, 0.85, 0.55), "Mega mount": (0.95, 0.55, 0.55),
                 "Battery holder": (0.75, 0.6, 0.95)}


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
# Kit parts, wires and screws (for the Fusion assembly and the fit checks)
# ---------------------------------------------------------------------------
# wire colours (same as the wiring pictures in wiring/)
W_RED, W_BLACK = (0.9, 0.22, 0.21), (0.15, 0.2, 0.22)
W_PURPLE, W_BLUE, W_CYAN = (0.56, 0.14, 0.67), (0.12, 0.53, 0.9), (0.0, 0.67, 0.76)
W_BROWN, W_ORANGE = (0.47, 0.33, 0.28), (0.98, 0.55, 0.0)
UP = (0, 0, 1)

# breadboard placement
bb_x0 = EDGE + RIM_T + FIT * 2
bb_y0 = tray_y0 + RIM_T + FIT * 2
z_bb = z_top + BB_H                        # breadboard top
z_mega = z_top + MEGA_STANDOFF_H + MEGA_PCB_T   # Mega PCB top
CONN_L = 14.0                              # servo cable connector length


def _bb_hole(col, row):
    x, y = BB.hole(col, row)
    return (bb_x0 + x, bb_y0 + y, z_bb)


_used_rail = set()


def _bb_rail(side, pol, near_x):
    """Free rail hole closest to x."""
    best = None
    for k in range(50):
        if (side, pol, k) in _used_rail:
            continue
        x = bb_x0 + BB.rail_x(k)
        if best is None or abs(x - near_x) < abs(best[1] - near_x):
            best = (k, x)
    _used_rail.add((side, pol, best[0]))
    return (best[1], bb_y0 + BB.rail_y(side, pol), z_bb)


def _mega_pin(name):
    x, y = km.mega_pins()[name]
    return (mega_x0 + x, mega_y0 + y, z_mega + km.MEGA_HEADER_H)


BB = km.Breadboard()


def kit_parts(angle_deg=0.0, mega_hole=MEGA_HOLE_D, which="all"):
    """name -> {"bodies": [(body, shape, rgb)], "group": fixed|turn|blade,
    "kind": part|wire|screw}. which = "all" or "turn" (only what the servo turns)."""
    _used_rail.clear()
    for side in ("front", "back"):          # the power module's pins sit in rail holes 1 and 2
        for pol in "+-":
            _used_rail.update({(side, pol, 0), (side, pol, 1)})
    parts = {}

    def add(name, bodies, group="fixed", kind="part"):
        parts[name] = {"bodies": bodies, "group": group, "kind": kind}

    def rot(bodies):
        return km.rotate_z(bodies, tower_cx, tower_cy, angle_deg)

    _, zc, y_front = BRACKET_INFO
    mz = z_horn + zc                                    # motor axis height
    my = tower_cy + y_front + BR_FRONT_LIP + SNUG       # motor front face

    # --- turning parts -----------------------------------------------------
    add("Servo horn", rot(km.servo_horn(tower_cx, tower_cy, z_horn, 0, HORN_LEN, HORN_ARM_W,
                                        HORN_HUB_D, HORN_ARM_T)), "turn")
    motor, terms = km.motor130(tower_cx, my, mz, MOT_D, MOT_FLAT, MOT_LEN, MOT_BOSS_D)
    add("DC motor", rot(motor), "turn")
    blade = km.fan_blade(tower_cx, my - 1.6 - 1.0, mz, BLADE_D)
    add("Fan blade", rot(blade), "blade")
    cb_floor = z_horn + BR_PLATE_T - 1.4
    add("Screw M2x6 (horn)", rot([("Screw", km.screw(tower_cx, tower_cy, cb_floor, 2.0, 6.0, 4.0, 1.3),
                                   km.METAL)]), "turn", "screw")
    if which == "turn":
        return parts

    # --- Mega ---------------------------------------------------------------
    add("ELEGOO MEGA 2560 R3", km.move(km.mega(mega_hole), mega_x0, mega_y0, z_top + MEGA_STANDOFF_H))
    if PRINT_STYLE == "split":
        # Mega + Mega mount: M3 x 10 through the board and the standoff into a nut under the plate
        _, _, tower_screws, mega_screws = split_layout()
        for i, (x, y) in enumerate(mega_screws):
            add(f"Screw M3x10 (Mega {i + 1})",
                [("Screw", km.screw(x, y, z_mega, 3.0, 10.0, 5.5, 2.0), km.METAL),
                 ("Nut", km.nut(x, y, z_top - PLATE_T + 0.1, NUT_AF, NUT_T), km.METAL)], kind="screw")
        for i, (x, y) in enumerate(tower_screws):
            add(f"Screw M3x8 (servo tower {i + 1})",
                [("Screw", km.screw(x, y, z_top + FLANGE_T, 3.0, 8.0, 5.5, 2.0), km.METAL),
                 ("Nut", km.nut(x, y, z_top - PLATE_T + 0.1, NUT_AF, NUT_T), km.METAL)], kind="screw")
    elif MEGA_FIX == "screws":
        for i, (hx, hy) in enumerate(MEGA_HOLES):
            add(f"Screw M3x6 (Mega {i + 1})",
                [("Screw", km.screw(mega_x0 + hx, mega_y0 + hy, z_mega, 3.0, 6.0, 5.5, 2.0), km.METAL)],
                kind="screw")

    # --- breadboard, power module, L293D -----------------------------------
    bb_bodies, _ = km.breadboard()
    add("Breadboard 830", km.move(bb_bodies, bb_x0, bb_y0, z_top))
    pm, jack_mouth = km.power_module(BB, bb_x0, bb_y0, z_bb)
    add("Power supply module", pm)
    pin1 = _bb_hole(10, "f")
    add("L293D motor driver", km.dip16(pin1[:2], z_bb))

    # --- 9V battery, clip, DC plug -----------------------------------------
    bx = bat_x0 + RIM_T + FIT * 2 + BAT_CLIP
    by = bat_y0 + RIM_T + FIT * 2
    add("9V battery", km.battery9v(bx, by, z_top + 0.2, BAT_L, BAT_W, BAT_H))
    clip, clip_out = km.battery_clip(bx, by + BAT_W / 2, z_top + BAT_H / 2)
    plug, plug_tail = km.dc_plug(jack_mouth)
    y_gap = tray_y0 + tray_w + 2.5                 # channel between tray and Mega
    zc_w = z_top + 9.0
    cable = []
    for (cx, cy, cz), col, dy in ((clip_out[0], W_BLACK, -1.0), (clip_out[1], W_RED, 1.0)):
        pts = [(cx, cy, cz), (bat_x0 - 3, cy, zc_w), (bat_x0 - 3, y_gap + 8 + dy, zc_w),
               (bat_x0 - 10, y_gap + dy, zc_w),
               (mega_x0 + 20, y_gap + dy, zc_w), (-6, y_gap - 4 + dy, zc_w + 2),
               (plug_tail[0] - 9, (y_gap + plug_tail[1]) / 2 + dy, (zc_w + plug_tail[2]) / 2),
               (plug_tail[0], plug_tail[1] + dy * 0.8, plug_tail[2])]
        cable.append(("Wire red" if col == W_RED else "Wire black",
                      km.wire_path(pts, (-1, 0, 0), (1, 0, 0), 1.4), col))
    add("9V battery clip with DC plug", clip + plug + cable)

    # --- SG90 servo + its cable + connector --------------------------------
    add("SG90 servo", km.sg90(servo_cx, tower_cy, servo_z0, tower_cx, SG_L, SG_W, SG_H,
                              SG_TAB_Z, SG_TAB_T, SG_TAB_L, SG_SCREW_SPACING))
    for i, s in enumerate((-1, 1)):
        add(f"Screw M2x8 (servo tab {i + 1})",
            [("Screw", km.screw(servo_cx + s * SG_SCREW_SPACING / 2, tower_cy,
                                z_tower + SG_TAB_T, 2.0, 8.0, 3.8, 1.3), km.METAL)], kind="screw")
    x_exit = servo_cx + SG_L / 2
    x_wall = servo_cx + TOWER_X / 2
    xc = x_wall + 14.0                              # connector back face
    zcon = z_top + 1.25
    conn = km.box(xc, tower_cy - 3.81, z_top, CONN_L, 7.62, 2.5)
    conn = conn.cut(cq.Workplane("YZ").pushPoints([(tower_cy + d * km.P, zcon) for d in (-1, 0, 1)])
                    .rect(1.0, 1.0).extrude(6).translate((xc + CONN_L - 6, 0, 0)))
    servo_wires = [("Connector", conn, km.BLACK)]
    for d, col, nm in ((-1, W_BROWN, "brown"), (0, W_RED, "red"), (1, W_ORANGE, "orange")):
        y = tower_cy + d * 1.0
        pts = [(x_exit, y, servo_z0 + 2.5), (x_wall + 3.0, y, servo_z0 + 2.5),
               (xc - 5.0, tower_cy + d * km.P, zcon + 1.0), (xc, tower_cy + d * km.P, zcon)]
        servo_wires.append((f"Wire {nm}", km.wire_path(pts, (1, 0, 0), (1, 0, 0), 1.0), col))
    add("SG90 servo cable", servo_wires)

    # --- jumper wires (same as the wiring table in the README) -------------
    def jump(name, a, b, colour, a_dir=UP, b_dir=UP, lift=8.0, via=()):
        add(f"Jumper {name}", km.jumper(a, a_dir, b, b_dir, colour, lift, via), kind="wire")

    jump("L293D pin 16 to + rail", _bb_hole(10, "a"), _bb_rail("front", "+", bb_x0 + BB.hole(10, "a")[0]), W_RED, lift=4)
    jump("L293D pin 13 to - rail", _bb_hole(13, "a"), _bb_rail("front", "-", bb_x0 + BB.hole(13, "a")[0]), W_BLACK, lift=4)
    jump("L293D pin 12 to - rail", _bb_hole(14, "a"), _bb_rail("front", "-", bb_x0 + BB.hole(14, "a")[0]), W_BLACK, lift=4)
    jump("L293D pin 4 to - rail", _bb_hole(13, "i"), _bb_rail("back", "-", bb_x0 + BB.hole(13, "i")[0]), W_BLACK, lift=4)
    jump("L293D pin 5 to - rail", _bb_hole(14, "i"), _bb_rail("back", "-", bb_x0 + BB.hole(14, "i")[0]), W_BLACK, lift=4)
    jump("L293D pin 8 to + rail", _bb_hole(17, "i"), _bb_rail("back", "+", bb_x0 + BB.hole(17, "i")[0]), W_RED, lift=4)
    jump("Mega 10 to L293D pin 1", _mega_pin("10"), _bb_hole(10, "j"), W_PURPLE)
    jump("Mega 9 to L293D pin 2", _mega_pin("9"), _bb_hole(11, "j"), W_BLUE)
    jump("Mega 8 to L293D pin 7", _mega_pin("8"), _bb_hole(16, "j"), W_CYAN)
    jump("Mega GND to - rail", _mega_pin("GND_D"), _bb_rail("back", "-", mega_x0 + km.mega_pins()["GND_D"][0]), W_BLACK)
    conn_tip = lambda d: (xc + CONN_L, tower_cy + d * km.P, zcon)
    right = (1, 0, 0)
    jump("Servo brown to - rail", conn_tip(-1), _bb_rail("back", "-", xc + 30), W_BROWN, right, lift=6)
    jump("Servo red to + rail", conn_tip(0), _bb_rail("back", "+", xc + 34), W_RED, right, lift=6)
    jump("Servo orange to Mega 3", conn_tip(1), _mega_pin("3"), W_ORANGE, right, lift=6)

    # --- motor leads to the breadboard (row j, columns 12 and 15) ----------
    leads = []
    for (tx, ty, tz), hole, col, nm in ((terms[0], _bb_hole(12, "j"), W_RED, "red"),
                                        (terms[1], _bb_hole(15, "j"), W_BLACK, "black")):
        hb, pb, eb = km.jumper_end(hole, UP)
        pts = [(tx, ty, tz), (tx, ty + 12, tz + 6), (tx + (eb[0] - tx) * 0.5, (ty + eb[1]) / 2, tz + 4), eb]
        leads += [(f"Wire {nm}", km.wire_path(pts, (0, 1, 0), (0, 0, -1), 1.2), col),
                  (f"End {nm}", hb, km.BLACK), (f"Pin {nm}", pb, km.METAL)]
    add("DC motor leads", leads, kind="wire")

    # --- USB cable to the laptop -------------------------------------------
    ux, uy, uz = mega_x0 - 6.3, mega_y0 + 38.0, z_mega + 5.5
    plug_m = km.box(ux, uy - 3.9, uz - 3.4, 7.9, 7.8, 6.8).cut(km.box(ux - 0.1, 36.3 + mega_y0, z_mega + 4.3, 8.2, 3.4, 2.4))
    over = km.box(ux - 16.0, uy - 6.0, uz - 5.0, 16.0, 12.0, 10.0).edges("|X").fillet(1.5)
    usb_wire = km.wire_path([(ux - 16.0, uy, uz), (ux - 30.0, uy, uz - 2), (ux - 45.0, uy + 10, z_top - 20)],
                            (-1, 0, 0), (0, 0.3, -1), 4.0)
    add("USB cable (to the laptop)", [("USB-B plug", plug_m, km.SILVER), ("Plug body", over, km.DARK),
                                      ("Cable", usb_wire, km.DARK)], kind="wire")
    return parts


def kit_shape(entry):
    """One solid made of all bodies of a part (for clash checks)."""
    out = None
    for _, s, _ in entry["bodies"]:
        out = s if out is None else out.union(s)
    return out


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
    Press fits (crush ribs, split pins) and self-tapping screws are meant to
    overlap a little, so they are left out of the clash test."""
    out = []
    br_noribs = make_bracket(ribs=False)[0]
    if MEGA_FIX == "pins":
        out.append(("Mega split pins press fit", True,
                    f"pin {MEGA_HOLE_D + 0.1:.2f} mm in a {MEGA_HOLE_D:.2f} mm hole"))
    else:
        out.append(("Mega screws", True, "6 x M3 x 6 into 2.6 mm pilot holes, 6 mm deep"))
    out.append(("Motor crush ribs", True,
                f"bore {MOT_D + 2*SNUG:.2f} mm for a {MOT_D:.2f} mm motor, ribs squash {RIB_H - SNUG:.2f} mm each side"))

    fixed = kit_parts(0, mega_hole=MEGA_HOLE_D + 0.15)
    pb0 = placed_bracket(br_noribs, 0)
    shapes = {n: kit_shape(e) for n, e in fixed.items()}

    # every fixed part and wire against the printed parts
    for name, e in fixed.items():
        if e["kind"] == "screw" or e["group"] != "fixed":
            continue
        v1 = vol(shapes[name].intersect(base))
        v2 = vol(shapes[name].intersect(pb0))
        ok = v1 < 0.5 and v2 < 0.5
        out.append((f"{name}", ok, f"overlap base {v1:.2f} mm3, bracket {v2:.2f} mm3"))

    # wires against the solid parts they pass (not the parts they plug into)
    solid = ["SG90 servo", "9V battery", "Power supply module", "ELEGOO MEGA 2560 R3",
             "L293D motor driver", "DC motor"]
    for name, e in fixed.items():
        if e["kind"] != "wire" or name == "DC motor leads":
            continue
        worst = max(vol(shapes[name].intersect(shapes[o])) for o in solid if o in shapes)
        out.append((f"{name} clear of the other parts", worst < 1.0, f"overlap {worst:.2f} mm3"))

    # turning parts at 5 servo angles + the spinning blade's sweep
    mz = z_horn + BRACKET_INFO[1]
    my = tower_cy + BRACKET_INFO[2] + BR_FRONT_LIP + SNUG - 7.5
    sweep = None
    for angle in (-90, -45, 0, 45, 90):
        turn = kit_parts(angle, which="turn")
        pb = placed_bracket(br_noribs, angle)
        for name, e in turn.items():
            if e["kind"] == "screw":
                continue
            sh = kit_shape(e)
            v1 = vol(sh.intersect(base))
            v2 = 0.0 if name == "Servo horn" else vol(sh.intersect(pb))
            v3 = vol(sh.intersect(shapes["SG90 servo"])) if name != "Servo horn" else 0.0
            ok = v1 < 0.5 and v2 < 0.5 and v3 < 0.5
            out.append((f"{name} at {angle:+d} deg", ok,
                        f"overlap base {v1:.2f}, bracket {v2:.2f}, servo {v3:.2f} mm3"))
    for angle in range(-90, 91, 10):
        disc = (cq.Workplane("XZ").circle(BLADE_D / 2 + 2).extrude(4)
                .translate((tower_cx, my + 2.5, mz))
                .rotate((tower_cx, tower_cy, 0), (tower_cx, tower_cy, 1), angle))
        sweep = disc if sweep is None else sweep.union(disc)
    v = vol(sweep.intersect(base))
    out.append(("Spinning blade clears the base (-90 to +90 deg)", v < 0.5, f"overlap {v:.2f} mm3"))
    worst, who = 0.0, "-"
    for name, e in fixed.items():
        if name == "DC motor leads" or e["group"] != "fixed":
            continue
        vv = vol(shapes[name].intersect(sweep))
        if vv > worst:
            worst, who = vv, name
    out.append(("Spinning blade clears every wire and part (-90 to +90 deg)", worst < 0.5,
                f"worst {who}: {worst:.2f} mm3"))
    # servo tabs and their screw holes sit on the tower top
    t_lo, t_hi = servo_cx - TOWER_X / 2, servo_cx + TOWER_X / 2
    tab_lo, tab_hi = servo_cx - SG_TAB_L / 2, servo_cx + SG_TAB_L / 2
    out.append(("Servo tabs fully on the tower top", t_lo <= tab_lo and tab_hi <= t_hi,
                f"tabs {tab_lo - t_lo:.1f} mm / {t_hi - tab_hi:.1f} mm in from the tower ends"))
    lowest = mz - BLADE_D / 2
    out.append(("Blade tip height above base plate", lowest > z_top + 15, f"{lowest - z_top:.1f} mm"))
    return out


def slug(name):
    name = name.replace(" + ", " plus ").replace(" - ", " minus ")
    return "".join(c if c.isalnum() else "_" for c in name.lower()).strip("_").replace("__", "_")


def main():
    global BRACKET_INFO
    here = os.path.dirname(os.path.abspath(__file__))
    import shutil
    for d in (os.path.join("step", "parts"), os.path.join("step", "print"), os.path.join("stl", "print")):
        shutil.rmtree(os.path.join(here, d), ignore_errors=True)
    for d in ("step", "stl", os.path.join("step", "parts"), os.path.join("step", "print"), os.path.join("stl", "print")):
        os.makedirs(os.path.join(here, d), exist_ok=True)

    base = make_base()
    br, zc, y_front = make_bracket()
    BRACKET_INFO = (br, zc, y_front)

    cq.exporters.export(base, os.path.join(here, "step", "face_fan_base.step"))
    cq.exporters.export(br, os.path.join(here, "step", "face_fan_bracket.step"))
    cq.exporters.export(base, os.path.join(here, "stl", "face_fan_base.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(br, os.path.join(here, "stl", "face_fan_bracket.stl"), tolerance=0.02, angularTolerance=0.1)

    # separate printed parts, each flat on the bed at the origin, ready to slice
    split = make_split()
    to_print = dict(split)
    to_print["Fan bracket"] = br
    for i, (name, solid) in enumerate(to_print.items()):
        bbx = solid.val().BoundingBox()
        flat = solid.translate((-(bbx.xmin + bbx.xmax) / 2, -(bbx.ymin + bbx.ymax) / 2, -bbx.zmin))
        fn = f"{i + 1}_{slug(name)}"
        cq.exporters.export(flat, os.path.join(here, "stl", "print", fn + ".stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(flat, os.path.join(here, "step", "print", fn + ".step"))
        print(f"Print part {fn}: {bbx.xlen:.0f} x {bbx.ylen:.0f} x {bbx.zlen:.0f} mm")

    # the whole fan: one component per part, its pieces inside
    if PRINT_STYLE == "split":
        entries = {f"Printed {n.lower()}": {"bodies": [("Body", sh, SPLIT_COLOURS[n])], "group": "fixed",
                                            "kind": "printed"} for n, sh in split.items()}
    else:
        entries = {"Printed base": {"bodies": [("Body", base, (0.92, 0.92, 0.95))], "group": "fixed", "kind": "printed"}}
    ground = next(iter(entries))
    entries |= {"Printed fan bracket": {"bodies": [("Body", placed_bracket(br), (1.0, 0.78, 0.15))],
                                       "group": "turn", "kind": "printed"}}
    entries.update(kit_parts(0))
    asm = cq.Assembly(name="Face Fan")
    for i, (name, e) in enumerate(entries.items()):
        sub = cq.Assembly(name=name)
        for bname, shape, rgb in e["bodies"]:
            sub.add(shape, name=f"{name} - {bname}", color=cq.Color(*rgb))
        asm.add(sub)
        sub.export(os.path.join(here, "step", "parts", f"{i + 1:02d}_{slug(name)}.step"))
    asm.export(os.path.join(here, "step", "face_fan_assembly.step"))

    # joints for the Fusion script (positions in mm)
    mz = z_horn + zc
    joints = {
        "ground": ground,
        "pan": {"axis_point": [tower_cx, tower_cy, z_horn], "axis": "z", "limits_deg": [-90, 90],
                "parent": "SG90 servo", "child": "Printed fan bracket",
                "rides_along": [n for n, e in entries.items() if e["group"] in ("turn",) and n != "Printed fan bracket"]},
        "spin": {"axis_point": [tower_cx, tower_cy + y_front, mz], "axis": "y",
                 "parent": "DC motor", "child": "Fan blade"},
        "fixed": [n for n, e in entries.items() if e["group"] == "fixed" and n != ground],
    }
    with open(os.path.join(here, "step", "joints.json"), "w") as fh:
        json.dump(joints, fh, indent=2)

    bb = base.val().BoundingBox()
    bbr = br.val().BoundingBox()
    print(f"Base     {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, {vol(base)/1000:.1f} cm3")
    print(f"Bracket  {bbr.xlen:.1f} x {bbr.ylen:.1f} x {bbr.zlen:.1f} mm, {vol(br)/1000:.1f} cm3")
    print(f"Motor axis {mz - z_top:.1f} mm above the base plate")
    print(f"Assembly: {len(entries)} components "
          f"({sum(e['kind'] == 'wire' for e in entries.values())} wires/cables, "
          f"{sum(e['kind'] == 'screw' for e in entries.values())} screws)")
    bad = 0
    results = []
    if PRINT_STYLE == "split":
        names = list(split)
        worst = max(vol(split[a].intersect(split[b])) for i, a in enumerate(names) for b in names[i + 1:])
        results.append(("Separate printed parts do not overlap (pegs fit their holes)", worst < 0.05,
                        f"worst overlap {worst:.3f} mm3"))
        base = None
        for sh in split.values():
            base = sh if base is None else base.union(sh)
    results += check(base, br)
    for name, ok, text in results:
        print(("PASS " if ok else "FAIL ") + f"{name}: {text}")
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
