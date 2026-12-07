"""Fusion script: build the Face Fan assembly with every part joined.

How to run (Fusion, Windows or Mac):
  1. Download this repository (green Code button > Download ZIP) and unzip it.
  2. Fusion: Utilities > Add-Ins > Scripts and Add-Ins (Shift+S).
  3. Next to "My Scripts" press "+" and pick the folder
     cad/fusion/FaceFanAssembly from the unzipped repository.
  4. Select FaceFanAssembly and press Run.

The script opens a new design called "Face Fan", imports
cad/step/face_fan_assembly.step (one component per part: printed base plate,
servo tower, breadboard tray, Mega mount, battery holder, fan bracket, Mega, breadboard, power module, L293D, servo, horn, motor, blade,
battery, battery clip, every jumper wire, servo cable, motor leads, USB cable
and every screw) and joins them:
  - Printed base plate is grounded.
  - Every part that does not move gets a rigid joint to the base.
  - Fan bracket: revolute joint on the servo shaft, -90 to +90 degrees.
    Horn, motor and horn screw are fixed to the bracket, so they turn with it.
  - Fan blade: revolute joint on the motor shaft (spins freely).
Drag the bracket to turn the fan, drag the blade to spin it.
"""

import json
import math
import os
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(os.path.dirname(HERE))
STEP = os.path.join(CAD, "step", "face_fan_assembly.step")
JOINTS = os.path.join(CAD, "step", "joints.json")
DESIGN_NAME = "Face Fan"
MM = 0.1   # Fusion works in centimetres


def find(occs, name):
    """Occurrence whose component is called name (Fusion may add ' (1)')."""
    for o in occs:
        n = o.component.name
        if n == name or n.startswith(name + " ("):
            return o
    return None


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        if not os.path.exists(STEP):
            ui.messageBox(f"Can't find\n{STEP}\n\nRun the script from the unzipped repository.")
            return
        with open(JOINTS) as fh:
            info = json.load(fh)

        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        saved = False
        try:
            if app.data.activeHub.dataProjects.count > 0:
                doc.saveAs(DESIGN_NAME, app.data.activeProject.rootFolder, "Face fan: all parts", "")
                saved = True
        except Exception:
            saved = False

        root = design.rootComponent
        im = app.importManager
        im.importToTarget(im.createSTEPImportOptions(STEP), root)
        occs = [root.allOccurrences.item(i) for i in range(root.allOccurrences.count)]

        problems = []
        base = find(occs, info["ground"])
        if base is None:
            ui.messageBox("The printed base was not found in the STEP file.")
            return
        base.isGrounded = True
        joints = root.asBuiltJoints

        def rigid(child, parent, label):
            try:
                inp = joints.createInput(child, parent, None)
                inp.setAsRigidJointMotion()
                j = joints.add(inp)
                j.name = label
                return j
            except Exception as e:  # keep going, report at the end
                problems.append(f"{label}: {e}")

        def axis_point(xyz):
            sk = root.sketches.add(root.xYConstructionPlane)
            sk.name = "Joint points"
            sk.isVisible = False
            p = sk.sketchPoints.add(adsk.core.Point3D.create(*(v * MM for v in xyz)))
            return adsk.fusion.JointGeometry.createByPoint(p)

        n_rigid = 0
        for name in info["fixed"]:
            o = find(occs, name)
            if o is None:
                problems.append(f"{name}: not found")
                continue
            if rigid(o, base, f"Fix {name}"):
                n_rigid += 1

        # servo pan joint
        pan = info["pan"]
        bracket, servo = find(occs, pan["child"]), find(occs, pan["parent"])
        try:
            inp = joints.createInput(bracket, servo, axis_point(pan["axis_point"]))
            inp.setAsRevoluteJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
            j = joints.add(inp)
            j.name = "Servo turns the fan"
            lim = adsk.fusion.RevoluteJointMotion.cast(j.jointMotion).rotationLimits
            lim.isMinimumValueEnabled = True
            lim.minimumValue = math.radians(pan["limits_deg"][0])
            lim.isMaximumValueEnabled = True
            lim.maximumValue = math.radians(pan["limits_deg"][1])
        except Exception as e:
            problems.append(f"Servo joint: {e}")
        for name in pan["rides_along"]:
            o = find(occs, name)
            if o is None:
                problems.append(f"{name}: not found")
            elif rigid(o, bracket, f"Fix {name} to the bracket"):
                n_rigid += 1

        # blade spin joint
        spin = info["spin"]
        try:
            inp = joints.createInput(find(occs, spin["child"]), find(occs, spin["parent"]),
                                     axis_point(spin["axis_point"]))
            inp.setAsRevoluteJointMotion(adsk.fusion.JointDirections.YAxisJointDirection)
            j = joints.add(inp)
            j.name = "Motor spins the blade"
        except Exception as e:
            problems.append(f"Blade joint: {e}")

        app.activeViewport.fit()
        if saved:
            try:
                doc.save("All parts imported and joined")
            except Exception:
                pass

        msg = (f"Face Fan built: {len(occs)} components, base grounded, {n_rigid} rigid joints, "
               "servo joint (-90 to +90) and blade joint.\n\n"
               "Drag the yellow bracket to turn the fan, drag the blade to spin it.")
        if not saved:
            msg += "\n\nThe design is not saved yet: File > Save, name it Face Fan."
        if problems:
            msg += "\n\nCould not do:\n" + "\n".join(problems[:15])
        ui.messageBox(msg)
    except Exception:
        if ui:
            ui.messageBox("Failed:\n{}".format(traceback.format_exc()))
