"""Preview pictures of the face fan model (needs cadquery, which brings VTK).

python cad/render_previews.py   ->  cad/renders/*.png
"""

import os
import sys

import cadquery as cq
import vtk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face_fan_cad as f  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "renders")


def actor(shape, rgb, opacity=1.0):
    path = os.path.join(OUT, "_tmp.stl")
    cq.exporters.export(shape, path, tolerance=0.05, angularTolerance=0.15)
    r = vtk.vtkSTLReader()
    r.SetFileName(path)
    r.Update()
    n = vtk.vtkPolyDataNormals()
    n.SetInputConnection(r.GetOutputPort())
    n.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper()
    m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor()
    a.SetMapper(m)
    p = a.GetProperty()
    p.SetColor(*rgb)
    p.SetOpacity(opacity)
    p.SetSpecular(0.25)
    p.SetSpecularPower(25)
    p.SetAmbient(0.18)
    p.SetDiffuse(0.85)
    os.remove(path)
    return a


def render(actors, name, cam_pos, focal, up=(0, 0, 1), size=(2200, 1600), zoom=1.0):
    ren = vtk.vtkRenderer()
    ren.SetBackground(0.96, 0.97, 0.99)
    ren.SetBackground2(0.80, 0.85, 0.92)
    ren.GradientBackgroundOn()
    for a in actors:
        ren.AddActor(a)
    light = vtk.vtkLight()
    light.SetLightTypeToSceneLight()
    light.SetPosition(-200, -300, 500)
    light.SetFocalPoint(*focal)
    light.SetIntensity(0.55)
    ren.AddLight(light)
    ren.SetAutomaticLightCreation(True)
    cam = ren.GetActiveCamera()
    cam.SetPosition(*cam_pos)
    cam.SetFocalPoint(*focal)
    cam.SetViewUp(*up)
    ren.ResetCamera()
    cam.Zoom(zoom)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.SetScale(1)
    w2i.Update()
    png = vtk.vtkPNGWriter()
    png.SetFileName(os.path.join(OUT, name))
    png.SetInputConnection(w2i.GetOutputPort())
    png.Write()
    crop(os.path.join(OUT, name))
    print("wrote", name)


def crop(path, margin=60):
    """Cut the empty background away so the model fills the picture."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((im.width - 1, 0)))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 40 else 0)
    box = diff.getbbox()
    if box:
        l, t, r, b = box
        im = im.crop((max(l - margin, 0), max(t - margin, 0),
                      min(r + margin, im.width), min(b + margin, im.height)))
    if im.width > 1400:   # keep the pictures small for GitHub
        im = im.resize((1400, int(im.height * 1400 / im.width)), Image.LANCZOS)
    im.convert("P", palette=Image.ADAPTIVE, colors=256).save(path, optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    br, zc, yf = f.make_bracket()
    f.BRACKET_INFO = (br, zc, yf)
    split = f.make_split()
    printed_br = (1.0, 0.78, 0.15)
    cx, cy = f.BASE_W / 2, f.BASE_D / 2

    def printed(lift=0.0):
        acts = []
        for i, (n, sh) in enumerate(split.items()):
            dz = 0 if n == "Base plate" else lift * (1 + 0.5 * (i % 2))
            acts.append(actor(sh.translate((0, 0, dz)), f.SPLIT_COLOURS[n]))
        return acts

    # 1. everything assembled, fan turned a little
    acts = printed() + [actor(f.placed_bracket(br, 25), printed_br)]
    for name, e in f.kit_parts(25).items():
        acts += [actor(shape, rgb) for _, shape, rgb in e["bodies"]]
    render(acts, "assembly.png", (cx - 260, -230, 260), (cx, cy - 10, 30), zoom=1.25)
    render(acts, "assembly_back.png", (cx + 260, f.BASE_D + 230, 230), (cx, cy, 30), zoom=1.25)
    render(acts, "wiring_closeup.png", (40, f.tray_y0 - 60, 150), (45, f.tray_y0 + 45, 15), zoom=1.0)
    render(acts, "mega_closeup.png", (f.mega_x0 + 50, f.BASE_D + 90, 120), (f.mega_x0 + 50, f.mega_y0 + 25, 10), zoom=1.0)

    # 2. printed parts: put together, pulled apart, the bracket
    render(printed() + [actor(f.placed_bracket(br, 0), printed_br)], "printed_parts.png",
           (cx - 220, -220, 260), (cx, cy, 15), zoom=1.3)
    render(printed(lift=35) + [actor(f.placed_bracket(br, 0).translate((0, 0, 95)), printed_br)],
           "printed_parts_exploded.png", (cx - 240, -240, 230), (cx, cy, 40), zoom=1.25)
    render([actor(br, printed_br)], "printed_bracket.png", (-90, -110, 90), (0, -12, 10), zoom=1.2)
    flip = br.rotate((0, 0, 0), (1, 0, 0), 180)
    render([actor(flip, printed_br)], "printed_bracket_under.png", (-80, -60, 110), (0, 12, -10), zoom=1.2)

    # 3. close-up of the fan head
    acts = printed() + [actor(f.placed_bracket(br, 0), printed_br)]
    for name, e in f.kit_parts(0).items():
        if name.startswith(("SG90", "DC motor", "Fan blade", "Servo horn", "Screw M2", "Screw M3x8")) \
                and e["kind"] != "wire":
            acts += [actor(shape, rgb) for _, shape, rgb in e["bodies"]]
    tcx, tcy = f.tower_cx, f.tower_cy
    render(acts, "fan_head.png", (tcx - 160, tcy - 140, 130), (tcx, tcy - 10, 60), zoom=1.6)


if __name__ == "__main__":
    main()
