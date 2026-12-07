# Lux Map Simulator - builds a simple Barcelona street in Rhino 8 for testing.
#
# Run it in Rhino: type ScriptEditor, open this file, press the green Run button.
# It makes these layers:
#   LED Facade   the surface the LEDs are placed on (shop + building front)
#   Buildings    the LED building and the neighbours across the street
#   Windows      neighbours' windows facing the LEDs (one surface each)
#   Street       the ground
#
# The LED facade stands at y = 0, facing the street (towards -Y), like the
# LED wall in the Front view. The neighbours stand across the street.
# Change the numbers below and run it again (it clears these layers first).
import rhinoscriptsyntax as rs

STREET_WIDTH = 10.0      # metres between the LED facade and the neighbours
FACADE_WIDTH = 20.0      # width of the LED area
FACADE_BOTTOM = 3.0      # LEDs start above the shop doors
FACADE_TOP = 15.0        # top of the LED area
BUILDING_HEIGHT = 21.0   # Eixample blocks are about 6-7 floors
CURVED = False           # True = a curved LED facade, to show "any surface"

NEIGHBOURS = [(-6.0, 6.0), (7.0, 15.0), (16.0, 26.0)]   # x from / to of each block
FLOORS = [3.5, 6.7, 9.9, 13.1]                          # window sill heights
WINDOW_W, WINDOW_H, WINDOW_GAP = 1.2, 1.8, 4.0


def layer(name, rgb):
    if not rs.IsLayer(name):
        rs.AddLayer(name, rgb)
    else:
        objs = rs.ObjectsByLayer(name)
        if objs:
            rs.DeleteObjects(objs)
    return name


def box(x0, y0, z0, x1, y1, z1):
    return rs.AddBox([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                      (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])


rs.EnableRedraw(False)
lf = layer("LED Facade", (20, 20, 24))
lb = layer("Buildings", (90, 92, 100))
lw = layer("Windows", (230, 230, 220))
ls = layer("Street", (45, 47, 52))

# ground
g = rs.AddSrfPt([(-10, -STREET_WIDTH - 15, 0), (30, -STREET_WIDTH - 15, 0),
                 (30, 15, 0), (-10, 15, 0)])
rs.ObjectLayer(g, ls)

# the building that carries the LEDs
b = box(-2, 0.1, 0, FACADE_WIDTH + 2, 15, BUILDING_HEIGHT)
rs.ObjectLayer(b, lb)

# the LED facade surface (first direction = width, second = height)
if CURVED:
    bottom = rs.AddInterpCurve([(0, 0, FACADE_BOTTOM), (FACADE_WIDTH / 2, -2.5, FACADE_BOTTOM),
                                (FACADE_WIDTH, 0, FACADE_BOTTOM)])
    top = rs.AddInterpCurve([(0, 0, FACADE_TOP), (FACADE_WIDTH / 2, -2.5, FACADE_TOP),
                             (FACADE_WIDTH, 0, FACADE_TOP)])
    srf = rs.AddLoftSrf([bottom, top])[0]
    rs.DeleteObjects([bottom, top])
else:
    srf = rs.AddSrfPt([(0, 0, FACADE_BOTTOM), (FACADE_WIDTH, 0, FACADE_BOTTOM),
                       (FACADE_WIDTH, 0, FACADE_TOP), (0, 0, FACADE_TOP)])
rs.ObjectLayer(srf, lf)
rs.ObjectName(srf, "LED facade")

# neighbours across the street, with windows facing the LEDs
y = -STREET_WIDTH
count = 0
for x0, x1 in NEIGHBOURS:
    nb = box(x0, y - 15, 0, x1, y, BUILDING_HEIGHT)
    rs.ObjectLayer(nb, lb)
    x = x0 + 1.5
    while x + WINDOW_W <= x1 - 1.0:
        for z in FLOORS:
            w = rs.AddSrfPt([(x, y + 0.02, z), (x + WINDOW_W, y + 0.02, z),
                             (x + WINDOW_W, y + 0.02, z + WINDOW_H), (x, y + 0.02, z + WINDOW_H)])
            count += 1
            rs.ObjectLayer(w, lw)
            rs.ObjectName(w, "window %02d" % count)
        x += WINDOW_GAP

rs.EnableRedraw(True)
rs.ZoomExtents()
print("Street ready: LED facade %.0f x %.0f m, street %.0f m wide, %d windows."
      % (FACADE_WIDTH, FACADE_TOP - FACADE_BOTTOM, STREET_WIDTH, count))
