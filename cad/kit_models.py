"""Detailed 3D models of the kit parts, wires and screws for the face fan.

Every builder returns a list of (body name, cadquery Workplane, (r, g, b)).
Sizes are millimetres. The parts are close to the real ones so the assembly
looks right and the fit checks mean something, but they are not factory CAD.
"""

from __future__ import annotations

import math

import cadquery as cq

MIL = 0.0254          # 1/1000 inch in mm (Arduino drawings use mils)
P = 2.54              # pin pitch

# colours
BLACK = (0.08, 0.08, 0.08)
DARK = (0.18, 0.18, 0.2)
METAL = (0.78, 0.78, 0.8)
GOLD = (0.85, 0.7, 0.25)
WHITE = (0.95, 0.95, 0.93)
SILVER = (0.7, 0.72, 0.75)
PCB_BLUE = (0.05, 0.42, 0.62)
PCB_GREEN = (0.08, 0.45, 0.2)
RED = (0.9, 0.22, 0.21)
WIRE_BLACK = (0.15, 0.2, 0.22)
YELLOW = (0.98, 0.85, 0.1)


def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


def cbox(cx, cy, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=(True, True, False)).translate((cx, cy, z0))


def cyl(x, y, z0, d, h):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def move(bodies, dx=0, dy=0, dz=0):
    return [(n, s.translate((dx, dy, dz)), c) for n, s, c in bodies]


def rotate_z(bodies, cx, cy, deg):
    return [(n, s.rotate((cx, cy, 0), (cx, cy, 1), deg), c) for n, s, c in bodies]


# ---------------------------------------------------------------------------
# headers
# ---------------------------------------------------------------------------
def female_header(points, z0, h=8.5):
    """Black socket strip(s) with a square hole per pin. points = [(x, y)]."""
    body = None
    for x, y in points:
        b = cbox(x, y, z0, P, P, h)
        body = b if body is None else body.union(b)
    return body.cut(
        cq.Workplane("XY").pushPoints(points).rect(1.0, 1.0).extrude(h).translate((0, 0, z0 + 1.5)))


def male_header(points, z0, plastic=2.5, up=6.0, down=0.0):
    plastic_b = None
    pins = None
    for x, y in points:
        b = cbox(x, y, z0, P, P, plastic)
        plastic_b = b if plastic_b is None else plastic_b.union(b)
        p = cbox(x, y, z0 - down, 0.64, 0.64, down + plastic + up)
        pins = p if pins is None else pins.union(p)
    return plastic_b, pins


# ---------------------------------------------------------------------------
# ELEGOO MEGA 2560 R3
# ---------------------------------------------------------------------------
MEGA_L, MEGA_W, MEGA_T = 101.6, 53.3, 1.6
MEGA_HOLES = [(13.97, 2.54), (15.24, 50.8), (66.04, 7.62),
              (66.04, 35.56), (90.17, 50.8), (96.52, 2.54)]

# top edge (y = 2.0 in) sockets, in mils, left to right
_TOP = (["SCL", "SDA", "AREF", "GND_D", "13", "12", "11", "10", "9", "8"], 740)
_TOP2 = (["7", "6", "5", "4", "3", "2", "1", "0"], 1800)
_TOP3 = (["14", "15", "16", "17", "18", "19", "20", "21"], 2600)
_BOT = (["NC", "IOREF", "RESET", "3V3", "5V", "GND", "GND2", "VIN"], 1040)
_BOT2 = (["A%d" % i for i in range(8)], 2000)
_BOT3 = (["A%d" % i for i in range(8, 16)], 2800)


def mega_pins():
    """Pin name -> (x, y) on the board (mm, board lower-left = 0,0)."""
    pins = {}
    for names, x0 in (_TOP, _TOP2, _TOP3):
        for i, n in enumerate(names):
            pins[n] = ((x0 + 100 * i) * MIL, 2000 * MIL)
    for names, x0 in (_BOT, _BOT2, _BOT3):
        for i, n in enumerate(names):
            pins[n] = ((x0 + 100 * i) * MIL, 100 * MIL)
    for r in range(18):                                   # 2 x 18 double row
        for c in range(2):
            pins[f"D{22 + 2 * r + c}"] = ((3850 + 100 * c) * MIL, (350 + 100 * r) * MIL)
    return pins


MEGA_HEADER_H = 8.5


def mega(hole_d=3.2):
    pcb = box(0, 0, 0, MEGA_L, MEGA_W, MEGA_T).edges("|Z").fillet(1.0)
    pcb = pcb.cut(cq.Workplane("XY").pushPoints(MEGA_HOLES).circle(hole_d / 2).extrude(MEGA_T))
    z = MEGA_T
    pins = mega_pins()
    sockets = female_header(list(pins.values()), z, MEGA_HEADER_H)
    # USB-B (sticks out of the left edge), DC jack
    usb = box(-6.3, 32.0, z, 16.0, 12.0, 10.9).cut(box(-6.4, 34.0, z + 2.0, 8.0, 8.0, 7.0))
    usb_tongue = box(-6.4, 36.5, z + 4.5, 8.0, 3.0, 2.0)
    jack = (box(-1.8, 3.3, z, 13.5, 9.0, 11.0)
            .cut(cq.Workplane("YZ").circle(3.2).extrude(6).translate((-2.0, 7.8, z + 6.5))))
    jack_pin = cq.Workplane("YZ").circle(1.0).extrude(5).translate((-1.5, 7.8, z + 6.5))
    # chips
    mcu = cbox(60, 22, z, 14, 14, 1.2).edges("|Z").chamfer(0.6)
    mcu_legs = cbox(60, 22, z, 16, 16, 0.3)
    u2 = cbox(22, 44, z, 7, 7, 1.0)
    xtal = cbox(40, 40, z, 11, 4.5, 3.6).edges("|Z").fillet(2.0)
    reset = cbox(8, 47, z, 6, 6, 3.5).union(cyl(8, 47, z + 3.5, 3.5, 1.0))
    icsp_p, icsp_pins = male_header([(92 + c * P, 27 + r * P) for r in range(3) for c in range(2)], z)
    reg = cbox(5, 18, z, 6.5, 7, 2.2)
    caps = cyl(10, 25, z, 6.3, 7.5).union(cyl(18, 25, z, 6.3, 7.5))
    leds = cbox(30, 36, z, 1.6, 0.8, 0.6).union(cbox(30, 33, z, 1.6, 0.8, 0.6))
    return [
        ("PCB", pcb, PCB_BLUE),
        ("Header sockets", sockets, BLACK),
        ("USB-B socket", usb.union(usb_tongue), SILVER),
        ("DC jack", jack, BLACK),
        ("DC jack pin", jack_pin, METAL),
        ("ATmega2560", mcu, DARK),
        ("ATmega2560 legs", mcu_legs.cut(cbox(60, 22, z, 14, 14, 1)), METAL),
        ("ATmega16U2", u2, DARK),
        ("Crystal", xtal, SILVER),
        ("Reset button", reset, SILVER),
        ("ICSP header", icsp_p, BLACK),
        ("ICSP pins", icsp_pins, GOLD),
        ("Regulator", reg, DARK),
        ("Capacitors", caps, (0.2, 0.2, 0.25)),
        ("LEDs", leds, YELLOW),
    ]


# ---------------------------------------------------------------------------
# 830-point breadboard
# ---------------------------------------------------------------------------
BB_L, BB_W, BB_H = 165.0, 55.0, 8.5
ROWS = "abcdefghij"


class Breadboard:
    """Hole positions; (0, 0, 0) = lower-left-bottom corner of the board.
    Row a is at the front (small y), row j at the back. Rails: 'front' pair
    (outer +, inner -) and 'back' pair (inner -, outer +)."""

    def __init__(self):
        self.x_off = (BB_L - 62 * P) / 2
        self.cy = BB_W / 2

    def hole(self, col, row):
        i = ROWS.index(row)
        y = self.cy - 3.81 - P * (4 - i) if i < 5 else self.cy + 3.81 + P * (i - 5)
        return self.x_off + (col - 1) * P, y

    def rail_y(self, side, pol):
        outer, inner = 24.0, 24.0 - P
        if side == "front":
            return self.cy - (outer if pol == "+" else inner)
        return self.cy + (outer if pol == "+" else inner)

    def rail_x(self, k):
        start = (BB_L - 58 * P) / 2
        return start + (k + k // 5) * P

    def rail(self, side, pol, k):
        return self.rail_x(k), self.rail_y(side, pol)

    def all_holes(self):
        pts = [self.hole(c, r) for c in range(1, 64) for r in ROWS]
        for side in ("front", "back"):
            for pol in "+-":
                pts += [self.rail(side, pol, k) for k in range(50)]
        return pts


def breadboard():
    bb = Breadboard()
    body = box(0, 0, 0, BB_L, BB_W, BB_H).edges("|Z").fillet(1.0)
    body = body.cut(cq.Workplane("XY").pushPoints(bb.all_holes()).circle(0.6)
                    .extrude(5).translate((0, 0, BB_H - 5)))
    body = body.cut(box(0, bb.cy - 1.2, BB_H - 2.5, BB_L, 2.4, 2.5))          # middle gap
    lines = []
    for side in ("front", "back"):
        for pol, col in (("+", RED), ("-", (0.15, 0.35, 0.85))):
            y = bb.rail_y(side, pol)
            outward = -1 if y < bb.cy else 1          # + line on the outer side, - on the inner
            yy = y + (2.0 * outward if pol == "+" else -2.0 * outward)
            lines.append((f"Rail line {side} {pol}", box(8, yy - 0.3, BB_H, BB_L - 16, 0.6, 0.05), col))
    return [("Body", body, WHITE)] + lines, bb


# ---------------------------------------------------------------------------
# L293D (DIP-16)
# ---------------------------------------------------------------------------
def dip16(pin1_xy, z_surface):
    """pin1_xy = hole of pin 1 (row f side, +y); pins 1-8 run +x on that row,
    pins 9-16 come back on the row 7.62 mm towards -y. Notch at the pin 1 end."""
    x1, y1 = pin1_xy
    cx, cy = x1 + 3.5 * P, y1 - 3.81
    z0 = z_surface + 0.8
    body = cbox(cx, cy, z0, 19.3, 6.35, 3.3).edges("|X").chamfer(0.4)
    body = body.cut(cq.Workplane("XY").circle(1.0).extrude(1).translate((cx - 19.3 / 2, cy, z0 + 2.4)))
    body = body.cut(cyl(cx - 7.5, cy + 1.6, z0 + 3.1, 1.0, 0.3))               # pin 1 dot
    legs = None
    for i in range(8):
        for yy, s in ((y1, 1), (y1 - 7.62, -1)):
            x = x1 + i * P
            leg = cbox(x, yy - s * 0.6, z0 + 0.9, 0.5, 1.6, 0.3)               # shoulder
            leg = leg.union(cbox(x, yy, z_surface - 3.0, 0.5, 0.3, z0 + 1.2 - z_surface + 3.0))
            legs = leg if legs is None else legs.union(leg)
    return [("Chip", body, BLACK), ("Legs", legs, METAL)]


# ---------------------------------------------------------------------------
# breadboard power supply module (MB102 style)
# ---------------------------------------------------------------------------
PM_L, PM_W = 33.0, 53.0      # along x, along y (it spans the breadboard)


def power_module(bb, bbx, bby, z_bb_top):
    """Sits on the left end of the breadboard, pins in all 4 rails."""
    xs = [bb.rail_x(0) , bb.rail_x(1)]
    pin_pts = []
    for side in ("front", "back"):
        for pol in "+-":
            for x in xs:
                pin_pts.append((bbx + x, bby + bb.rail_y(side, pol)))
    x0 = bbx + xs[1] + 8.0 - PM_L        # hangs off the end, like the real one
    y0 = bby + bb.cy - PM_W / 2
    zp = z_bb_top + 8.5                                       # PCB bottom
    pcb = box(x0, y0, zp, PM_L, PM_W, 1.6).edges("|Z").fillet(1.0)
    hdr, pins = male_header(pin_pts, zp - 2.5, plastic=2.5, up=1.0 + 1.6, down=6.0 + 0.0)
    z = zp + 1.6
    jy = y0 + PM_W / 2 + 8
    jack = (box(x0 - 3.0, jy - 4.5, z, 14.0, 9.0, 11.0)
            .cut(cq.Workplane("YZ").circle(3.2).extrude(8).translate((x0 - 3.1, jy, z + 6.5))))
    jack_pin = cq.Workplane("YZ").circle(1.0).extrude(7).translate((x0 - 2.5, jy, z + 6.5))
    usb = box(x0 - 2.0, y0 + PM_W / 2 - 15, z, 14.0, 13.0, 5.8).cut(box(x0 - 2.1, y0 + PM_W / 2 - 14, z + 0.8, 10, 11, 4.2))
    btn = cbox(x0 + 22, y0 + PM_W / 2 + 10, z, 6.0, 6.0, 3.5)
    cap = cyl(x0 + 22, y0 + PM_W / 2 + 10, z + 3.5, 3.5, 1.5)
    reg = cbox(x0 + 22, y0 + PM_W / 2 - 4, z, 6.5, 3.5, 1.6).union(cbox(x0 + 22, y0 + PM_W / 2 - 1, z, 3, 1.5, 0.2))
    caps = cyl(x0 + 12, y0 + PM_W / 2 - 4, z, 5.0, 7.0).union(cyl(x0 + 12, y0 + PM_W / 2 + 3, z, 5.0, 7.0))
    led = cbox(x0 + 28, y0 + PM_W / 2 + 4, z, 1.6, 0.8, 0.6)
    # 5V / 3.3V selector: 3-pin header + jumper on each side (jumper on 5V)
    sel_hdr = None
    sel_pins = None
    jumpers = None
    for yy in (y0 + 7.0, y0 + PM_W - 7.0):
        h, p = male_header([(x0 + 18 + i * P, yy) for i in range(3)], z, plastic=2.5, up=6.0)
        sel_hdr = h if sel_hdr is None else sel_hdr.union(h)
        sel_pins = p if sel_pins is None else sel_pins.union(p)
        j = cbox(x0 + 18 + 0.5 * P, yy, z + 4.0, 5.0, 2.5, 6.0)
        jumpers = j if jumpers is None else jumpers.union(j)
    return [
        ("PCB", pcb, PCB_GREEN),
        ("Rail pin headers", hdr, BLACK),
        ("Rail pins", pins, GOLD),
        ("DC jack", jack, BLACK),
        ("DC jack pin", jack_pin, METAL),
        ("USB-A socket", usb, SILVER),
        ("Power button", btn, BLACK),
        ("Power button cap", cap, (0.9, 0.9, 0.9)),
        ("Regulator", reg, DARK),
        ("Capacitors", caps, (0.2, 0.2, 0.25)),
        ("LED", led, (0.2, 0.95, 0.3)),
        ("Voltage headers", sel_hdr, BLACK),
        ("Voltage header pins", sel_pins, GOLD),
        ("Jumpers on 5V", jumpers, YELLOW),
    ], (x0 - 3.0, jy, z + 6.5)          # jack mouth (for the battery plug)


# ---------------------------------------------------------------------------
# SG90 servo
# ---------------------------------------------------------------------------
def sg90(cx, cy, z0, shaft_x, L=22.8, W=12.3, H=22.7, tab_z=15.9, tab_t=2.5, tab_l=32.5,
         screw_spacing=27.8):
    case = cbox(cx, cy, z0, L, W, H).edges("|Z").fillet(0.5)
    tabs = cbox(cx, cy, z0 + tab_z, tab_l, W, tab_t)
    for s in (-1, 1):
        tabs = tabs.cut(cyl(cx + s * screw_spacing / 2, cy, z0 + tab_z, 2.2, tab_t))
        tabs = tabs.cut(cbox(cx + s * (tab_l / 2), cy, z0 + tab_z, 2.4, 1.2, tab_t))
    top = cyl(shaft_x, cy, z0 + H, W, 4.0).union(cyl(shaft_x + 5.5, cy, z0 + H, 5.5, 2.0))
    spline = cyl(shaft_x, cy, z0 + H + 4.0, 4.8, 3.2)
    label = cbox(cx, cy - W / 2 - 0.01, z0 + 3, 15, 0.05, 9)
    return [("Case", case.union(tabs), (0.15, 0.35, 0.85)),
            ("Gear top", top, (0.15, 0.35, 0.85)),
            ("Output spline", spline, WHITE),
            ("Label", label, (0.92, 0.92, 0.95))]


def servo_horn(cx, cy, z_top, angle=0.0, length=35.0, arm_w=5.5, hub_d=7.0, arm_t=1.8, hub_h=4.4):
    arms = (cq.Workplane("XY").polyline([(-length / 2, -arm_w / 2 + 1.2), (0, -arm_w / 2 - 0.3),
                                          (length / 2, -arm_w / 2 + 1.2), (length / 2, arm_w / 2 - 1.2),
                                          (0, arm_w / 2 + 0.3), (-length / 2, arm_w / 2 - 1.2)]).close()
            .extrude(arm_t))
    arms = arms.union(cq.Workplane("XY").pushPoints([(-length / 2, 0), (length / 2, 0)])
                      .circle(arm_w / 2 - 1.2).extrude(arm_t))
    hub = cq.Workplane("XY").circle(hub_d / 2).extrude(hub_h).translate((0, 0, arm_t - hub_h))
    horn = arms.union(hub)
    pts = [(s * r, 0) for s in (-1, 1) for r in (7, 9, 11, 13, 15)]
    horn = horn.cut(cq.Workplane("XY").pushPoints(pts).circle(0.5).extrude(arm_t))
    horn = horn.cut(cq.Workplane("XY").circle(1.1).extrude(10).translate((0, 0, -5)))
    horn = horn.translate((0, 0, z_top - arm_t)).rotate((0, 0, 0), (0, 0, 1), angle).translate((cx, cy, 0))
    return [("Horn", horn, WHITE)]


# ---------------------------------------------------------------------------
# 130-size DC motor + fan blade (motor along -Y, shaft at the front)
# ---------------------------------------------------------------------------
def motor130(x, y_front, z, d=20.4, flat=15.2, length=25.2, boss_d=6.2):
    def prof(dd, ff, ll):
        return (cq.Workplane("XZ").circle(dd / 2).extrude(-ll)
                .intersect(cq.Workplane("XZ").rect(dd + 2, ff).extrude(-ll)))
    can = prof(d, flat, length - 3).translate((x, y_front, z))
    cap = prof(d - 0.4, flat - 0.4, 3.0).translate((x, y_front + length - 3, z))
    boss = cq.Workplane("XZ").circle(boss_d / 2).extrude(1.6).translate((x, y_front, z))
    shaft = cq.Workplane("XZ").circle(1.0).extrude(9.5).translate((x, y_front, z))
    vents = None
    for s in (-1, 1):
        v = cbox(x + s * 4.5, y_front + length - 3.2, z - 1.5, 2.0, 0.4, 3.0)
        vents = v if vents is None else vents.union(v)
    terms = None
    for s in (-1, 1):
        t = cbox(x + s * 5.0, y_front + length + 2.0, z + 3.5, 2.0, 4.0, 0.4)
        t = t.cut(cyl(x + s * 5.0, y_front + length + 3.0, z + 3.5, 1.0, 0.4))
        terms = t if terms is None else terms.union(t)
    return [("Can", can, METAL), ("End cap", cap.cut(vents), (0.95, 0.95, 0.95)),
            ("Front bush", boss, METAL), ("Shaft", shaft, METAL),
            ("Terminals", terms, GOLD)], [(x + s * 5.0, y_front + length + 3.5, z + 3.7) for s in (1, -1)]


def fan_blade(x, y_hub_back, z, d=75.0, blades=4, pitch=22.0):
    hub = (cq.Workplane("XZ").circle(4.5).extrude(6).translate((x, y_hub_back, z))
           .cut(cq.Workplane("XZ").circle(1.0).extrude(5).translate((x, y_hub_back, z))))
    nose = cq.Workplane("XZ").sphere(4.5).translate((x, y_hub_back - 6, z)).intersect(
        box(x - 5, y_hub_back - 12, z - 5, 10, 6, 10))
    out = hub.union(nose)
    for i in range(blades):
        a = 360.0 / blades * i
        b = (cq.Workplane("XZ").ellipse(d / 4 - 2.5, 8.0).extrude(1.4)
             .translate((d / 4 + 2.0, 0.7, 0))
             .rotate((0, 0, 0), (1, 0, 0), pitch)
             .rotate((0, 0, 0), (0, 1, 0), a)
             .translate((x, y_hub_back - 3.0, z)))
        out = out.union(b)
    return [("Blade", out, (0.95, 0.45, 0.1))]


# ---------------------------------------------------------------------------
# 9V battery + snap clip with DC plug
# ---------------------------------------------------------------------------
def battery9v(x0, y0, z0, L=48.5, W=26.5, H=17.5):
    """Lies along x, snaps at the -x end."""
    body = box(x0 + 4.0, y0, z0, L - 4.0, W, H).edges("|X").fillet(2.0)
    band = box(x0 + 4.0 + 6, y0 - 0.2, z0 - 0.2, L - 4.0 - 12, W + 0.4, H + 0.4).edges("|X").fillet(2.2)
    top = box(x0 + 2.5, y0 + 0.5, z0 + 0.5, 1.5, W - 1, H - 1)
    c = (y0 + W / 2, z0 + H / 2)
    snap_m = cq.Workplane("YZ").circle(3.0).extrude(2.5).translate((x0, c[0] - 6.35, c[1]))
    snap_f = cq.Workplane("YZ").polygon(6, 8.0).extrude(2.5).translate((x0, c[0] + 6.35, c[1]))
    snap_f = snap_f.cut(cq.Workplane("YZ").circle(2.6).extrude(2.0).translate((x0, c[0] + 6.35, c[1])))
    return [("Case", body, BLACK),
            ("Wrap", band.cut(body), (0.95, 0.75, 0.1)),
            ("Top", top, DARK),
            ("Snaps", snap_m.union(snap_f), METAL)]


def battery_clip(x_snap, cy, cz):
    """Clip on the battery snaps (battery at +x of x_snap). Wires leave towards -x."""
    cap = box(x_snap - 7.0, cy - 12.0, cz - 5.0, 7.0, 24.0, 10.0).edges("|X").fillet(2.0)
    return [("Clip", cap, BLACK)], [(x_snap - 7.0, cy - 2.0, cz), (x_snap - 7.0, cy + 2.0, cz)]


def dc_plug(mouth, length=22.0):
    """5.5 mm barrel plug in a jack whose mouth faces -x."""
    x, y, z = mouth
    barrel = cq.Workplane("YZ").circle(2.75).extrude(9.0).translate((x - 1.0, y, z))
    body = cq.Workplane("YZ").circle(4.8).extrude(-12.0).translate((x - 1.0, y, z))
    relief = cq.Workplane("YZ").circle(2.8).extrude(-(length - 12.0)).translate((x - 13.0, y, z))
    return [("Barrel", barrel, METAL), ("Plug", body.union(relief), BLACK)], (x - length - 1.0, y, z)


# ---------------------------------------------------------------------------
# wires
# ---------------------------------------------------------------------------
def _vec(p):
    return cq.Vector(*p)


def wire_path(points, t0, t1, d=1.6):
    """Round wire through points, leaving along t0 and arriving along t1."""
    pts = [_vec(p) for p in points]
    prof = cq.Wire.makeCircle(d / 2, pts[0], _vec(t0).normalized())
    for scale in (True, False):
        edge = cq.Edge.makeSpline(pts, tangents=[_vec(t0), _vec(t1)], scale=scale)
        path = cq.Wire.assembleEdges([edge])
        for frenet in (False, True):
            try:
                solid = cq.Solid.sweep(prof, [], path, True, frenet)
                if solid.isValid():
                    return cq.Workplane("XY").add(solid)
            except Exception:
                pass
    # fallback: short straight pieces with round joints along the curve
    edge = cq.Edge.makeSpline(pts, tangents=[_vec(t0), _vec(t1)], scale=True)
    n = 24
    samples = [edge.positionAt(i / n) for i in range(n + 1)]
    out = None
    for a, b in zip(samples, samples[1:]):
        v = b - a
        if v.Length < 1e-6:
            continue
        seg = cq.Solid.makeCylinder(d / 2, v.Length, a, v.normalized())
        out = seg if out is None else out.fuse(seg)
    for c in samples[1:-1]:
        out = out.fuse(cq.Solid.makeSphere(d / 2, c, angleDegrees1=-90, angleDegrees2=90))
    return cq.Workplane("XY").add(out.clean())


def jumper_end(tip, direction):
    """Male jumper end. tip = where the pin goes in (socket/hole top),
    direction = unit vector pointing out of the socket. Returns
    (housing, pin, wire start point)."""
    dx, dy, dz = direction
    tx, ty, tz = tip
    plane = cq.Plane(origin=(tx, ty, tz), xDir=(1, 0, 0) if abs(dx) < 0.9 else (0, 1, 0),
                     normal=direction)
    housing = cq.Workplane(plane).rect(2.5, 2.5).extrude(14.0)
    pin = cq.Workplane(plane).rect(0.64, 0.64).extrude(-6.0)
    end = (tx + 14.0 * dx, ty + 14.0 * dy, tz + 14.0 * dz)
    return housing, pin, end


def jumper(a_tip, a_dir, b_tip, b_dir, colour, lift=10.0, via=()):
    """Male-to-male jumper wire from a to b."""
    ha, pa, ea = jumper_end(a_tip, a_dir)
    hb, pb, eb = jumper_end(b_tip, b_dir)
    mid = []
    if not via:
        dist = math.dist(ea, eb)
        m = [(ea[i] + eb[i]) / 2 for i in range(3)]
        m[2] = max(ea[2], eb[2]) + lift + 0.05 * dist
        mid = [tuple(m)]
    else:
        mid = list(via)
    w = wire_path([ea] + mid + [eb], a_dir, tuple(-v for v in b_dir))
    return [("Wire", w, colour), ("Ends", ha.union(hb), BLACK), ("Pins", pa.union(pb), METAL)]


def screw(x, y, z_under_head, d, length, head_d, head_h, colour=METAL, down=(0, 0, -1)):
    """Pan-head cross screw pointing down. z_under_head = surface the head sits on."""
    pitch = 0.4 if d <= 2 else 0.5
    r = d / 2
    pts = [(0, 0), (r * 0.82, 0)]
    n = int((length - 0.8) / pitch)
    for i in range(n):
        pts += [(r, -(i + 0.5) * pitch), (r * 0.82, -(i + 1) * pitch)]
    pts += [(r * 0.5, -length), (0, -length)]
    shank = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))
    head = (cq.Workplane("XY").circle(head_d / 2).extrude(head_h)
            .faces(">Z").edges().fillet(head_h * 0.45))
    slot_l = head_d * 0.6
    cross = (cq.Workplane("XY").rect(slot_l, head_d * 0.14).extrude(head_h)
             .union(cq.Workplane("XY").rect(head_d * 0.14, slot_l).extrude(head_h))
             .translate((0, 0, head_h * 0.45)))
    s = shank.union(head.cut(cross))
    return s.translate((x, y, z_under_head))


def nut(x, y, z0, af=5.5, t=2.4, d=3.0):
    """Hex nut lying flat, bottom at z0."""
    n = cq.Workplane("XY").polygon(6, af / math.cos(math.pi / 6)).extrude(t)
    n = n.edges("not |Z").chamfer(0.3).cut(cq.Workplane("XY").circle(d / 2 * 0.85).extrude(t))
    return n.translate((x, y, z0))
