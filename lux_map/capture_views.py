# Lux Map Simulator - saves a 1920 x 1080 picture of each named view, for the slides.
#
# Use it when the LEDs are running on the facade:
#   1. open street.3dm in Rhino, then LED_Wall.gh in Grasshopper (with the Lux Map component)
#   2. let the dancer move, then set run = False on BOTH components (LED Wall and Lux Map)
#      so the picture is taken at a nice moment
#   3. ScriptEditor > open this file > Run
# The pictures go into the repo's media folder:
#   media/lux_map_street.png, media/lux_map_neighbour.png, media/lux_map_bird.png
# Run it again after changing a slider to take a new set (it overwrites them).
import os

import System
import Rhino
import rhinoscriptsyntax as rs

VIEWS = ["street", "neighbour", "bird"]
WIDTH, HEIGHT = 1920, 1080

# street.3dm is saved in lux_map/, so the media folder is next to it
doc_folder = rs.DocumentPath()
if not doc_folder:
    raise Exception("Save street.3dm first (in the lux_map folder), then run this again.")
media = os.path.normpath(os.path.join(doc_folder, "..", "media"))
if not os.path.isdir(media):
    os.makedirs(media)

view_name = "Perspective" if "Perspective" in rs.ViewNames() else rs.CurrentView()
view = Rhino.RhinoDoc.ActiveDoc.Views.Find(view_name, False)
named = rs.NamedViews() or []

saved = []
for name in VIEWS:
    if name not in named:
        print("Named view '%s' not found: run style_street.py first." % name)
        continue
    rs.RestoreNamedView(name, view_name)
    view.Redraw()
    cap = Rhino.Display.ViewCapture()
    cap.Width, cap.Height = WIDTH, HEIGHT
    cap.ScaleScreenItems = False
    cap.DrawAxes = False
    cap.DrawGrid = False
    cap.DrawGridAxes = False
    cap.TransparentBackground = False
    bmp = cap.CaptureToBitmap(view)
    if bmp is None:
        print("Could not capture '%s'." % name)
        continue
    path = os.path.join(media, "lux_map_%s.png" % name)
    bmp.Save(path, System.Drawing.Imaging.ImageFormat.Png)
    saved.append(path)

rs.RestoreNamedView("street", view_name) if "street" in named else None
print("Saved %d pictures:" % len(saved))
for p in saved:
    print("  " + p)
