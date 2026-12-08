"""Export the CAD model to the ROS 2 package: coloured meshes + URDF.

Run:   pip install cadquery numpy
       python cad/export_ros_meshes.py

Writes into ros2/face_fan_ros/:
  meshes/<link>_<colour>.stl   one mesh per link and colour (metres, ROS axes)
  urdf/face_fan.urdf           links + joints in the same places as the Fusion model

So RViz shows exactly what is in Fusion: the printed base and bracket, the
Mega, breadboard, power module, L293D, battery, servo, motor, blade, every
jumper wire, the cables and the screws. Run it again after changing the CAD.

Axes: CAD is X right, Y back, Z up, mm, and the fan blows towards -Y.
ROS (base_link) is X forward (where the fan blows), Y left, Z up, metres,
with its origin on the floor under the servo shaft.
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_fan_cad as fc  # noqa: E402

PKG = os.path.join(HERE, "..", "ros2", "face_fan_ros")
TOL = 0.25          # mm, mesh accuracy (coarser = smaller files, faster RViz)
ANG = 0.5           # rad


def to_ros(p, origin):
    """CAD mm -> ROS m: rotate +90 deg about Z so CAD -Y becomes ROS +X."""
    x, y, z = (np.asarray(p, float) - origin).T
    return np.stack([-y, x, z], axis=-1) / 1000.0


def tessellate(shape):
    verts, tris = [], []
    for solid in shape.vals():
        v, t = solid.tessellate(TOL, ANG)
        off = sum(len(a) for a in verts)
        verts.append(np.array([(q.x, q.y, q.z) for q in v]))
        tris.append(np.array(t, dtype=np.int64) + off)
    if not verts:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    return np.concatenate(verts), np.concatenate(tris)


def write_stl(path, verts, tris):
    tri = verts[tris]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as fh:
        fh.write(b"face fan mesh".ljust(80, b" "))
        fh.write(struct.pack("<I", len(tris)))
        rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = n, tri
        fh.write(rec.tobytes())


def hexcol(rgb):
    return "".join(f"{int(round(c * 255)):02x}" for c in rgb)


def main():
    br, zc, y_front = fc.make_bracket()
    fc.BRACKET_INFO = (br, zc, y_front)
    # same parts as the Fusion assembly (face_fan_cad.main)
    if getattr(fc, "PRINT_STYLE", "one") == "split":
        entries = {f"Printed {n.lower()}": {"bodies": [("Body", sh, fc.SPLIT_COLOURS[n])], "group": "fixed"}
                   for n, sh in fc.make_split().items()}
    else:
        entries = {"Printed base": {"bodies": [("Body", fc.make_base(), (0.92, 0.92, 0.95))], "group": "fixed"}}
    entries["Printed fan bracket"] = {"bodies": [("Body", fc.placed_bracket(br), (1.0, 0.78, 0.15))],
                                      "group": "turn"}
    entries.update(fc.kit_parts(0))
    print(f"{len(entries)} components: " + ", ".join(n for n in entries if n.startswith("Printed")))

    pivot = np.array([fc.tower_cx, fc.tower_cy, fc.z_horn])          # servo shaft, top of horn seat
    spin = np.array([fc.tower_cx, fc.tower_cy + y_front, fc.z_horn + zc])  # motor shaft
    floor = np.array([fc.tower_cx, fc.tower_cy, 0.0])
    origin = {"fixed": floor, "turn": pivot, "blade": spin}
    link = {"fixed": "base_link", "turn": "horn_link", "blade": "blade_link"}

    # gather triangles per (link, colour)
    groups = {}
    for name, e in entries.items():
        for _, shape, rgb in e["bodies"]:
            v, t = tessellate(shape)
            if not len(t):
                continue
            key = (link[e["group"]], tuple(round(c, 3) for c in rgb))
            v = to_ros(v, origin[e["group"]])
            g = groups.setdefault(key, [[], [], 0])
            g[0].append(v)
            g[1].append(t + g[2])
            g[2] += len(v)

    mesh_dir = os.path.join(PKG, "meshes")
    os.makedirs(mesh_dir, exist_ok=True)
    for f in os.listdir(mesh_dir):
        if f.endswith(".stl"):
            os.remove(os.path.join(mesh_dir, f))
    visuals = {"base_link": [], "horn_link": [], "blade_link": []}
    total = 0
    for (lk, rgb), (vs, ts, _) in sorted(groups.items()):
        fname = f"{lk.replace('_link', '')}_{hexcol(rgb)}.stl"
        v, t = np.concatenate(vs), np.concatenate(ts)
        write_stl(os.path.join(mesh_dir, fname), v, t)
        total += len(t)
        visuals[lk].append((fname, rgb))

    pan_xyz = to_ros([pivot], floor)[0]
    fan_xyz = to_ros([spin], pivot)[0]
    print(f"{len(groups)} meshes, {total} triangles")
    print(f"pan joint at {pan_xyz.round(4)}, fan joint at {fan_xyz.round(4)} (m)")
    write_urdf(visuals, pan_xyz, fan_xyz)


def vis_xml(fname, rgb):
    r, g, b = rgb
    return (f'    <visual>\n      <geometry><mesh filename="package://face_fan_ros/meshes/{fname}"/></geometry>\n'
            f'      <material name="c{hexcol(rgb)}"><color rgba="{r:.3f} {g:.3f} {b:.3f} 1"/></material>\n'
            f'    </visual>\n')


def write_urdf(visuals, pan_xyz, fan_xyz):
    px, py, pz = pan_xyz
    fx, fy, fz = fan_xyz
    out = ['<?xml version="1.0"?>',
           '<!-- GENERATED by cad/export_ros_meshes.py from the Fusion / CadQuery model. Do not edit by hand:',
           '     change cad/face_fan_cad.py or cad/kit_models.py and run the script again.',
           '     pan_joint = SG90 servo (0 = looking forward, + = turned to the fan\'s left)',
           '     fan_joint = DC motor spinning the blade -->',
           '<robot name="face_fan">', '']
    # RViz paints every visual of a link in the first visual's colour, so each
    # colour gets its own small link, fixed to base_link / horn_link / blade_link
    for lk in ("base_link", "horn_link", "blade_link"):
        out.append(f'  <link name="{lk}"/>')
        for f, c in visuals[lk]:
            sub = f[:-4] + "_link"
            out.append(f'  <link name="{sub}">\n' + vis_xml(f, c) + '  </link>')
            out.append(f'  <joint name="{f[:-4]}_fixed" type="fixed">\n'
                       f'    <parent link="{lk}"/>\n    <child link="{sub}"/>\n  </joint>')
    out += [f'''
  <joint name="pan_joint" type="revolute">
    <parent link="base_link"/>
    <child link="horn_link"/>
    <origin xyz="{px:.4f} {py:.4f} {pz:.4f}"/>
    <axis xyz="0 0 1"/>
    <limit lower="-1.5708" upper="1.5708" effort="0.18" velocity="10.5"/>
  </joint>

  <joint name="fan_joint" type="continuous">
    <parent link="horn_link"/>
    <child link="blade_link"/>
    <origin xyz="{fx:.4f} {fy:.4f} {fz:.4f}"/>
    <axis xyz="1 0 0"/>
  </joint>

  <!-- laptop behind the fan: its webcam looks the same way as the fan -->
  <link name="laptop_link">
    <visual>
      <origin xyz="0 0 0.004"/>
      <geometry><box size="0.22 0.32 0.008"/></geometry>
      <material name="laptop"><color rgba="0.25 0.25 0.28 1"/></material>
    </visual>
    <visual>
      <origin xyz="-0.12 0 0.11" rpy="0 -0.25 0"/>
      <geometry><box size="0.008 0.32 0.21"/></geometry>
      <material name="laptop"/>
    </visual>
    <visual>
      <origin xyz="-0.114 0 0.11" rpy="0 -0.25 0"/>
      <geometry><box size="0.002 0.30 0.18"/></geometry>
      <material name="screen"><color rgba="0.05 0.10 0.20 1"/></material>
    </visual>
  </link>
  <joint name="laptop_mount" type="fixed">
    <parent link="base_link"/>
    <child link="laptop_link"/>
    <origin xyz="-0.30 0 0"/>
  </joint>

  <link name="camera">
    <visual>
      <geometry><sphere radius="0.005"/></geometry>
      <material name="lens"><color rgba="0.1 0.9 0.2 1"/></material>
    </visual>
  </link>
  <joint name="camera_mount" type="fixed">
    <parent link="laptop_link"/>
    <child link="camera"/>
    <origin xyz="-0.138 0 0.205" rpy="0 -0.25 0"/>
  </joint>
</robot>
''']
    path = os.path.join(PKG, "urdf", "face_fan.urdf")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print("wrote", os.path.relpath(path))


if __name__ == "__main__":
    main()
