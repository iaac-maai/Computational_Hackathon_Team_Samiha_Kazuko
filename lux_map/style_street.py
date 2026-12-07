# Lux Map Simulator - makes the street from make_street.py look like a Barcelona
# Christmas night. Run it in Rhino 8 (ScriptEditor > open this file > Run) with
# street.3dm open. You can run it again; it replaces what it made before.
#
# It does:
#   1. layer colours + materials (Rendered mode uses materials, not layer colours)
#   2. Christmas garlands hanging across the street (layer "Garlands")
#   3. a few people for scale (layer "People")
#   4. deletes the empty template layers (Layer 01 ... Layer 05)
#   5. three named views: street, neighbour, bird
#   6. Perspective view in Rendered mode, showing the "street" view
#
# The garlands are decoration only: the Lux Map component does not count their light.
import System
import Rhino
import rhinoscriptsyntax as rs
import scriptcontext as sc

STREET_WIDTH = 10.0    # same as in make_street.py
FACADE_WIDTH = 20.0


def color(rgb):
    return System.Drawing.Color.FromArgb(rgb[0], rgb[1], rgb[2])


def layer(name, rgb):
    """Make the layer if needed, set its colour, and empty it."""
    if not rs.IsLayer(name):
        rs.AddLayer(name, color(rgb))
    rs.LayerColor(name, color(rgb))
    return name


def clear(name):
    objs = rs.ObjectsByLayer(name)
    if objs:
        rs.DeleteObjects(objs)


def set_material(name, rgb, glow=False):
    """Give a layer a simple render material of this colour."""
    idx = sc.doc.Layers.FindByFullPath(name, -1)
    if idx < 0:
        print("Layer not found: " + name)
        return
    m = Rhino.DocObjects.Material()
    m.Name = "LuxMap " + name
    m.DiffuseColor = color(rgb)
    m.Reflectivity = 0.0
    if glow:
        m.EmissionColor = color(rgb)
    try:
        rm = Rhino.Render.RenderMaterial.CreateBasicMaterial(m, sc.doc)
    except Exception:
        rm = Rhino.Render.RenderMaterial.CreateBasicMaterial(m)
    sc.doc.RenderMaterials.Add(rm)
    lay = sc.doc.Layers[idx]
    lay.RenderMaterial = rm
    sc.doc.Layers.Modify(lay, idx, True)


rs.EnableRedraw(False)

# 1) colours and materials ------------------------------------------------------
LOOK = {
    "Buildings":  ((90, 92, 100), False),
    "LED Facade": ((10, 10, 12), False),
    "Windows":    ((255, 235, 200), True),    # glows like a lit room
    "Street":     ((45, 47, 52), False),
}
for name, (rgb, glow) in LOOK.items():
    if rs.IsLayer(name):
        rs.LayerColor(name, color(rgb))
        set_material(name, rgb, glow)
    else:
        print("Missing layer %s: run make_street.py first." % name)

# 2) Christmas garlands across the street ---------------------------------------
g = layer("Garlands", (255, 196, 90))
clear(g)
for x in [1.0, 5.5, 10.0, 14.5, 19.0]:
    for k, (h, sag) in enumerate([(7.5, 1.0), (10.5, 1.2)]):
        crv = rs.AddInterpCurve([(x, 0.0, h),
                                 (x + 0.3, -STREET_WIDTH * 0.5, h - sag),
                                 (x, -STREET_WIDTH, h)])
        pipe = rs.AddPipe(crv, 0, 0.06)
        rs.DeleteObject(crv)
        if pipe:
            rs.ObjectLayer(pipe, g)
set_material(g, (255, 196, 90), glow=True)

# 3) people for scale --------------------------------------------------------------
p = layer("People", (200, 200, 205))
clear(p)
for (x, y) in [(3.0, -3.5), (4.0, -4.2), (9.5, -6.0), (15.0, -2.5), (16.0, -7.0)]:
    body = rs.AddCylinder((x, y, 0), 1.75, 0.22)
    if body:
        rs.ObjectLayer(body, p)
set_material(p, (200, 200, 205))

# 4) delete the empty template layers -------------------------------------------------
for name in ["Layer 01", "Layer 02", "Layer 03", "Layer 04", "Layer 05"]:
    if rs.IsLayer(name) and not rs.ObjectsByLayer(name) and rs.CurrentLayer() != name:
        rs.DeleteLayer(name)

# 5) named views ---------------------------------------------------------------------
VIEWS = {
    # name: (camera, target, lens in mm)
    "street":    ((FACADE_WIDTH / 2, -STREET_WIDTH + 1.5, 1.7), (FACADE_WIDTH / 2, 0, 9.0), 18),
    "neighbour": ((4.1, -STREET_WIDTH + 0.3, 7.6), (FACADE_WIDTH / 2, 0, 9.0), 24),
    "bird":      ((-18.0, -40.0, 34.0), (FACADE_WIDTH / 2, -STREET_WIDTH / 2, 6.0), 35),
}
view = "Perspective"
if view not in rs.ViewNames():
    view = rs.CurrentView()
rs.ViewProjection(view, 2)          # 2 = perspective
for name, (cam, tgt, lens) in VIEWS.items():
    if name in (rs.NamedViews() or []):
        rs.DeleteNamedView(name)
    rs.ViewCameraLens(view, lens)
    rs.ViewCameraTarget(view, cam, tgt)
    rs.AddNamedView(name, view)

# 6) show the street view in Rendered mode -------------------------------------------
rs.ViewCameraLens(view, VIEWS["street"][2])
rs.ViewCameraTarget(view, VIEWS["street"][0], VIEWS["street"][1])
try:
    rs.ViewDisplayMode(view, "Rendered")
except Exception:
    print("Set the view to Rendered by hand: the arrow next to the view name > Rendered.")
rs.CurrentView(view)
rs.EnableRedraw(True)
print("Street styled: materials, garlands, people, and named views street / neighbour / bird.")
