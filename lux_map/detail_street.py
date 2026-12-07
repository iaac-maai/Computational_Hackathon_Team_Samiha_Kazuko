# Lux Map Simulator - adds real-building details and Barcelona Christmas lights
# to the street made by make_street.py (run style_street.py before this one).
#
# Run it in Rhino 8: ScriptEditor > open this file > Run. Run it again any time:
# it deletes and rebuilds everything on its own layers. It never touches the
# layers the Lux Map component reads (LED Facade, Windows).
#
# Buildings, like an Eixample block:
#   - balconies with iron railings under every neighbour window
#   - stone window frames and open green shutters (persianes)
#   - floor bands, a big roof cornice and a parapet
#   - lit shop windows on the ground floor
#   - a frame around the LED screen, shop windows and a top floor with balconies
# Street: sidewalks with kerbs, Barcelona-style street lamps, plane trees.
# Christmas lights (layer "Garlands"):
#   - cables hanging across the street, full of small warm bulbs
#   - icicle strings hanging from each cable
#   - a glowing star in the middle of every cable
#   - strings of bulbs running along the street
# Everything is made of meshes joined per layer, so Rhino stays fast.
import math
import random

import System
import Rhino
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import scriptcontext as sc

# ---- must match make_street.py -------------------------------------------------------
STREET_WIDTH = 10.0
FACADE_WIDTH = 20.0
FACADE_BOTTOM = 3.0
FACADE_TOP = 15.0
BUILDING_HEIGHT = 21.0
NEIGHBOURS = [(-6.0, 6.0), (7.0, 15.0), (16.0, 26.0)]
FLOORS = [3.5, 6.7, 9.9, 13.1]
WINDOW_W, WINDOW_H, WINDOW_GAP = 1.2, 1.8, 4.0

# ---- choices ----------------------------------------------------------------------------
SIDEWALK = 2.5                       # sidewalk width on each side
GARLAND_XS = [1.0, 5.5, 10.0, 14.5, 19.0]
GARLAND_HEIGHTS = [(7.5, 0.9), (10.5, 1.1)]   # (height at the walls, sag in the middle)
BULB_GAP = 0.28                      # distance between bulbs on a cable
TREES = True
SEED = 3

random.seed(SEED)
Y_N = -STREET_WIDTH                  # face of the neighbour buildings


# ---- mesh helpers -------------------------------------------------------------------------
class Parts(object):
    """Collects meshes for one layer and adds them as ONE object at the end."""

    def __init__(self):
        self.mesh = rg.Mesh()

    def box(self, x0, y0, z0, x1, y1, z1):
        bb = rg.BoundingBox(rg.Point3d(min(x0, x1), min(y0, y1), min(z0, z1)),
                            rg.Point3d(max(x0, x1), max(y0, y1), max(z0, z1)))
        self.mesh.Append(rg.Mesh.CreateFromBox(bb, 1, 1, 1))

    def sphere(self, x, y, z, r, res=8):
        self.mesh.Append(rg.Mesh.CreateFromSphere(rg.Sphere(rg.Point3d(x, y, z), r), res, max(4, res - 2)))

    def rod(self, a, b, r, sides=6):
        a, b = rg.Point3d(*a), rg.Point3d(*b)
        axis = b - a
        if axis.Length < 1e-6:
            return
        circle = rg.Circle(rg.Plane(a, axis), r)
        self.mesh.Append(rg.Mesh.CreateFromCylinder(rg.Cylinder(circle, axis.Length), 1, sides))

    def polyline_rod(self, pts, r, sides=6):
        for i in range(len(pts) - 1):
            self.rod(pts[i], pts[i + 1], r, sides)


def layer(name, rgb):
    if not rs.IsLayer(name):
        rs.AddLayer(name, System.Drawing.Color.FromArgb(*rgb))
    else:
        objs = rs.ObjectsByLayer(name)
        if objs:
            rs.DeleteObjects(objs)
    rs.LayerColor(name, System.Drawing.Color.FromArgb(*rgb))
    return name


def set_material(name, rgb, glow=False):
    idx = sc.doc.Layers.FindByFullPath(name, -1)
    m = Rhino.DocObjects.Material()
    m.Name = "LuxMap " + name
    m.DiffuseColor = System.Drawing.Color.FromArgb(*rgb)
    m.Reflectivity = 0.0
    if glow:
        m.EmissionColor = System.Drawing.Color.FromArgb(*rgb)
    try:
        rm = Rhino.Render.RenderMaterial.CreateBasicMaterial(m, sc.doc)
    except Exception:
        rm = Rhino.Render.RenderMaterial.CreateBasicMaterial(m)
    sc.doc.RenderMaterials.Add(rm)
    lay = sc.doc.Layers[idx]
    lay.RenderMaterial = rm
    sc.doc.Layers.Modify(lay, idx, True)


def add(parts, name):
    if parts.mesh.Vertices.Count == 0:
        return
    parts.mesh.Normals.ComputeNormals()
    parts.mesh.Compact()
    attr = Rhino.DocObjects.ObjectAttributes()
    attr.LayerIndex = sc.doc.Layers.FindByFullPath(name, -1)
    sc.doc.Objects.AddMesh(parts.mesh, attr)


def window_xs(x0, x1):
    xs, x = [], x0 + 1.5
    while x + WINDOW_W <= x1 - 1.0:
        xs.append(x)
        x += WINDOW_GAP
    return xs


rs.EnableRedraw(False)

# layers: name -> (colour, glows?)
LAYERS = {
    "Stone":      ((150, 136, 116), False),   # frames, cornices, bands (Eixample sandstone)
    "Ironwork":   ((32, 32, 36), False),      # balcony railings, lamp posts
    "Shutters":   ((52, 92, 70), False),      # green persianes
    "Shopfronts": ((255, 214, 150), True),    # lit shop windows
    "Sidewalk":   ((95, 95, 100), False),
    "Trees":      ((40, 62, 44), False),
    "Lamps":      ((255, 220, 160), True),    # street lamp glass
    "Garlands":   ((255, 205, 120), True),    # bulbs and stars
    "Cables":     ((25, 25, 28), False),
}
P = {}
for name, (rgb, glow) in LAYERS.items():
    layer(name, rgb)
    P[name] = Parts()

# remove the simple people made by style_street.py (they hide the sidewalks)
if rs.IsLayer("People"):
    old = rs.ObjectsByLayer("People")
    if old:
        rs.DeleteObjects(old)

# ---- neighbour buildings -------------------------------------------------------------------
for x0, x1 in NEIGHBOURS:
    # floor bands and roof cornice
    for z in FLOORS:
        P["Stone"].box(x0, Y_N, z - 0.45, x1, Y_N + 0.12, z - 0.3)
    P["Stone"].box(x0 - 0.1, Y_N, BUILDING_HEIGHT - 0.9, x1 + 0.1, Y_N + 0.6, BUILDING_HEIGHT - 0.5)
    P["Stone"].box(x0, Y_N, BUILDING_HEIGHT - 0.5, x1, Y_N + 0.2, BUILDING_HEIGHT + 0.6)   # parapet
    P["Stone"].box(x0, Y_N, 2.9, x1, Y_N + 0.25, 3.15)                                       # above shops
    # ground floor: lit shop windows between stone piers
    x = x0 + 0.4
    while x + 2.6 <= x1 - 0.4:
        P["Shopfronts"].box(x, Y_N + 0.01, 0.15, x + 2.6, Y_N + 0.03, 2.6)
        P["Stone"].box(x - 0.4, Y_N, 0.0, x, Y_N + 0.15, 2.9)
        x += 3.0
    P["Stone"].box(x - 0.4, Y_N, 0.0, x1, Y_N + 0.15, 2.9)
    # every window: frame, balcony, railing, shutters
    for wx in window_xs(x0, x1):
        for z in FLOORS:
            f = 0.12
            P["Stone"].box(wx - f, Y_N, z - f, wx + WINDOW_W + f, Y_N + 0.08, z)                       # sill
            P["Stone"].box(wx - f, Y_N, z + WINDOW_H, wx + WINDOW_W + f, Y_N + 0.1, z + WINDOW_H + 0.25)  # lintel
            P["Stone"].box(wx - f, Y_N, z, wx, Y_N + 0.08, z + WINDOW_H)
            P["Stone"].box(wx + WINDOW_W, Y_N, z, wx + WINDOW_W + f, Y_N + 0.08, z + WINDOW_H)
            # open shutters, folded against the wall on both sides
            P["Shutters"].box(wx - f - 0.62, Y_N + 0.01, z, wx - f - 0.02, Y_N + 0.05, z + WINDOW_H)
            P["Shutters"].box(wx + WINDOW_W + f + 0.02, Y_N + 0.01, z, wx + WINDOW_W + f + 0.62, Y_N + 0.05, z + WINDOW_H)
            # balcony slab
            bx0, bx1, depth = wx - 0.35, wx + WINDOW_W + 0.35, 0.75
            P["Stone"].box(bx0, Y_N, z - 0.15, bx1, Y_N + depth, z)
            # iron railing: bars + top rail on three sides
            top = z + 1.0
            yf = Y_N + depth - 0.05
            n = int((bx1 - bx0) / 0.12)
            for k in range(n + 1):
                xx = bx0 + (bx1 - bx0) * k / float(n)
                P["Ironwork"].rod((xx, yf, z), (xx, yf, top), 0.012, 4)
            for xx in (bx0 + 0.03, bx1 - 0.03):
                for k in range(1, 6):
                    yy = Y_N + (depth - 0.05) * k / 6.0
                    P["Ironwork"].rod((xx, yy, z), (xx, yy, top), 0.012, 4)
            P["Ironwork"].polyline_rod([(bx0 + 0.03, Y_N, top), (bx0 + 0.03, yf, top),
                                        (bx1 - 0.03, yf, top), (bx1 - 0.03, Y_N, top)], 0.025, 6)

# ---- the LED building ----------------------------------------------------------------------
fx0, fx1 = 0.0, FACADE_WIDTH
# frame around the LED screen (it sits just in front of the facade)
P["Stone"].box(fx0 - 0.4, -0.25, FACADE_BOTTOM - 0.4, fx1 + 0.4, 0.1, FACADE_BOTTOM - 0.05)
P["Stone"].box(fx0 - 0.4, -0.25, FACADE_TOP + 0.05, fx1 + 0.4, 0.1, FACADE_TOP + 0.4)
P["Stone"].box(fx0 - 0.4, -0.25, FACADE_BOTTOM - 0.05, fx0 - 0.05, 0.1, FACADE_TOP + 0.05)
P["Stone"].box(fx1 + 0.05, -0.25, FACADE_BOTTOM - 0.05, fx1 + 0.4, 0.1, FACADE_TOP + 0.05)
# shop windows under the screen
x = fx0
while x + 3.6 <= fx1 + 0.01:
    P["Shopfronts"].box(x + 0.3, -0.05, 0.15, x + 3.5, -0.03, 2.4)
    P["Stone"].box(x, -0.1, 0.0, x + 0.3, 0.1, 2.6)
    x += 4.0
# top floor above the screen: windows with balconies, then the cornice
for wx in [fx0 + 1.0 + 3.0 * k for k in range(7)]:
    z = FACADE_TOP + 1.4
    P["Shopfronts"].box(wx, -0.02, z, wx + 1.2, 0.0, z + 1.8)            # lit room
    P["Stone"].box(wx - 0.3, -0.7, z - 0.15, wx + 1.5, 0.1, z)          # balcony slab
    for k in range(13):
        xx = wx - 0.3 + 1.8 * k / 12.0
        P["Ironwork"].rod((xx, -0.65, z), (xx, -0.65, z + 1.0), 0.012, 4)
    P["Ironwork"].rod((wx - 0.3, -0.65, z + 1.0), (wx + 1.5, -0.65, z + 1.0), 0.025, 6)
P["Stone"].box(-2.1, -0.6, BUILDING_HEIGHT - 0.9, FACADE_WIDTH + 2.1, 0.1, BUILDING_HEIGHT - 0.5)
P["Stone"].box(-2.0, -0.2, BUILDING_HEIGHT - 0.5, FACADE_WIDTH + 2.0, 0.1, BUILDING_HEIGHT + 0.6)

# ---- street: sidewalks, lamps, trees -------------------------------------------------------
X0, X1 = -8.0, 28.0
P["Sidewalk"].box(X0, -SIDEWALK, 0.0, X1, 0.1, 0.15)                  # LED side
P["Sidewalk"].box(X0, Y_N - 0.1, 0.0, X1, Y_N + SIDEWALK, 0.15)       # neighbour side
for x in [X0 + 3.0 + 9.0 * k for k in range(4)]:
    for (y, arm) in ((-SIDEWALK + 0.4, -1.2), (Y_N + SIDEWALK - 0.4, 1.2)):
        P["Ironwork"].rod((x, y, 0.15), (x, y, 4.8), 0.07, 8)                     # pole
        P["Ironwork"].rod((x, y, 4.6), (x, y + arm, 4.9), 0.04, 6)                # arm
        P["Lamps"].sphere(x, y + arm, 4.75, 0.22, 10)                             # lamp
        P["Ironwork"].box(x - 0.25, y + arm - 0.25, 4.95, x + 0.25, y + arm + 0.25, 5.0)  # little roof
if TREES:
    for x in [X0 + 7.5 + 9.0 * k for k in range(3)]:
        y = Y_N + SIDEWALK - 0.7
        P["Trees"].rod((x, y, 0.15), (x, y, 3.2), 0.13, 8)
        for _ in range(5):
            P["Trees"].sphere(x + random.uniform(-0.8, 0.8), y + random.uniform(-0.5, 0.4),
                              3.9 + random.uniform(-0.4, 0.6), random.uniform(0.7, 1.1), 10)


# ---- Christmas lights ------------------------------------------------------------------------
def catenary(x, h, sag, t):
    """Point at t (0..1) on a cable across the street at x, hanging between the walls."""
    y = -t * STREET_WIDTH
    z = h - sag * 4.0 * t * (1.0 - t)
    return (x + 0.15 * math.sin(t * math.pi), y, z)


def star(cx, cy, cz, r_out, r_in):
    pts = []
    for k in range(11):
        a = math.pi / 2 + k * math.pi / 5
        r = r_out if k % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a), cy, cz + r * math.sin(a)))
    return pts


n_bulbs = int(STREET_WIDTH / BULB_GAP)
for x in GARLAND_XS:
    for (h, sag) in GARLAND_HEIGHTS:
        cable = [catenary(x, h, sag, k / 40.0) for k in range(41)]
        P["Cables"].polyline_rod(cable, 0.012, 4)
        for k in range(1, n_bulbs):
            bx, by, bz = catenary(x, h, sag, k / float(n_bulbs))
            P["Garlands"].sphere(bx, by, bz - 0.03, 0.035, 6)
            # icicle string under every other bulb, longer near the middle
            if k % 2 == 0:
                mid = 1.0 - abs(k / float(n_bulbs) - 0.5) * 2.0
                length = 0.25 + 0.75 * mid * random.uniform(0.6, 1.0)
                P["Cables"].rod((bx, by, bz), (bx, by, bz - length), 0.006, 3)
                for j in range(1, 4):
                    P["Garlands"].sphere(bx, by, bz - length * j / 3.0, 0.028, 6)
        # glowing star in the middle, hanging under the cable
        mx, my, mz = catenary(x, h, sag, 0.5)
        P["Cables"].rod((mx, my, mz), (mx, my, mz - 0.4), 0.008, 3)
        outline = star(mx, my, mz - 1.05, 0.6, 0.26)
        P["Garlands"].polyline_rod(outline, 0.035, 6)
        for (sx, sy, sz) in outline[::2]:
            P["Garlands"].sphere(sx, sy, sz, 0.06, 6)

# strings of bulbs running ALONG the street, just under the cables
for y in [-2.0, -STREET_WIDTH / 2.0, -STREET_WIDTH + 2.0]:
    pts = [(X0 + 2.0 + 0.3 * k, y, 8.6 + 0.25 * math.sin(k * 0.21)) for k in range(int((X1 - X0 - 4.0) / 0.3))]
    P["Cables"].polyline_rod(pts[::4], 0.01, 4)
    for (px, py, pz) in pts[::2]:
        P["Garlands"].sphere(px, py, pz - 0.04, 0.03, 6)

# ---- add everything ---------------------------------------------------------------------------
for name, (rgb, glow) in LAYERS.items():
    add(P[name], name)
    set_material(name, rgb, glow)
sc.doc.Views.Redraw()
rs.EnableRedraw(True)
print("Details added: balconies, frames, shutters, cornices, shops, sidewalks, lamps, trees, Christmas lights.")
