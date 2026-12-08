# Lux Map Simulator - Lux Map component - Grasshopper Python 3 Script component (Rhino 8).
#
# Takes each frame of the LED Wall component (shared through sc.sticky, key
# "luxmap_frame"), places every LED on a 3D facade surface, and estimates how much
# light reaches each neighbouring window. Windows are drawn green / yellow / red.
#
# The LED Wall component keeps running as before (it can stay in the Front view);
# this component draws the same animation on the 3D street.
#
# Inputs (set these names and type hints on the Script component):
#   run      bool       True = follow the LED Wall animation, False = pause
#   facade   Surface    the surface the LEDs are mapped onto (flat or curved)
#   windows  Brep, list neighbouring windows (surfaces are fine)
#   cd       float      light of one LED at full brightness, candela (estimate, e.g. 1.0)
#   limit    float      allowed light at a window, lux (CIE 150 guidance: ~10 before curfew)
#   watt     float      power of one LED at full brightness, W (e.g. 0.2)
#   flip     bool       True = swap the facade's directions if the picture is sideways
#   reset    bool       True = clear the peak values
#   distance float      street width in metres: LED facade -> neighbours' windows
#                       (model: 10 m). Moves the windows, and a preview of the
#                       buildings on layer "Buildings" across the street, in this
#                       simulation only; street.3dm is not changed. Empty = as modelled.
#
# Outputs:
#   report   text summary
#   lux      light at each window right now (lux, estimate)
#   peak     highest light at each window since the last reset
#   leds     LED points on the facade (only while paused)
#   colors   one colour per LED (only while paused)
#
# Light model (simple, for early design): for every lit LED and every window,
#   E += cd * brightness * cos(angle at LED) * cos(angle at window) / distance^2
# No reflections and no buildings blocking the light.
import math

import System
import Rhino
import Rhino.Geometry as rg
import Grasshopper
import scriptcontext as sc

GREEN = System.Drawing.Color.FromArgb(60, 200, 90)
YELLOW = System.Drawing.Color.FromArgb(240, 190, 40)
RED = System.Drawing.Color.FromArgb(230, 60, 50)
OFF = System.Drawing.Color.FromArgb(18, 18, 22)
BUILDING = System.Drawing.Color.FromArgb(150, 150, 155)


def _window_info(brep):
    """Centre point, facing direction and display mesh of one window."""
    amp = rg.AreaMassProperties.Compute(brep)
    c = amp.Centroid if amp else brep.GetBoundingBox(True).Center
    face = brep.Faces[0]
    ok, u, v = face.ClosestPoint(c)
    if not ok:
        u, v = face.Domain(0).Mid, face.Domain(1).Mid
    n = face.NormalAt(u, v)
    mesh = rg.Mesh()
    for m in rg.Mesh.CreateFromBrep(brep, rg.MeshingParameters.FastRenderMesh) or []:
        mesh.Append(m)
    return c, n, mesh


def _surface_key(srf, nx, nz, flip):
    """Changes when the facade, the LED grid or flip change (then we re-map)."""
    bb = srf.GetBoundingBox(True)
    p = srf.PointAt(srf.Domain(0).ParameterAt(0.3), srf.Domain(1).ParameterAt(0.7))
    return (nx, nz, bool(flip),
            round(bb.Min.X, 3), round(bb.Min.Y, 3), round(bb.Min.Z, 3),
            round(bb.Max.X, 3), round(bb.Max.Y, 3), round(bb.Max.Z, 3),
            round(p.X, 3), round(p.Y, 3), round(p.Z, 3))


def _street_axis(srf, wins):
    """Facade normal at its middle, turned toward the windows, and the modelled
    distance from the facade to the nearest window (measured along that normal)."""
    u, v = srf.Domain(0).Mid, srf.Domain(1).Mid
    o, n = srf.PointAt(u, v), srf.NormalAt(u, v)
    cs = [w.GetBoundingBox(True).Center for w in wins]
    if not cs:
        return n, 0.0
    mid = rg.Point3d(sum(c.X for c in cs) / len(cs), sum(c.Y for c in cs) / len(cs),
                     sum(c.Z for c in cs) / len(cs))
    if (mid - o) * n < 0:
        n = -n
    return n, min(abs((c - o) * n) for c in cs)


def _moved_buildings(o, n, shift):
    """Meshes of the buildings on layer 'Buildings' that stand across the street
    (on the windows' side of the facade), moved by `shift` along n. Read only."""
    doc = Rhino.RhinoDoc.ActiveDoc
    if doc is None:
        return []
    layer = doc.Layers.FindByFullPath("Buildings", -1)
    if layer < 0:
        return []
    xf = rg.Transform.Translation(n * shift)
    out = []
    for ob in doc.Objects.FindByLayer(doc.Layers[layer]) or []:
        g = ob.Geometry
        if not isinstance(g, rg.Brep) or (g.GetBoundingBox(True).Center - o) * n <= 0:
            continue
        mesh = rg.Mesh()
        for m in rg.Mesh.CreateFromBrep(g, rg.MeshingParameters.FastRenderMesh) or []:
            mesh.Append(m)
        mesh.Transform(xf)
        out.append(mesh)
    return out


def _map_leds(srf, nx, nz, flip, toward=None):
    """LED (ix, iz) on the flat wall -> point and normal on the facade.
    Same order as the LED Wall component: index = iz * nx + ix.
    Normals are turned to face `toward` (the windows), and each LED sits 3 cm in
    front of the surface so it is drawn on top of it."""
    du, dv = srf.Domain(0), srf.Domain(1)
    pts, nrm = [], []
    for iz in range(nz):
        b = iz / (nz - 1.0) if nz > 1 else 0.0
        for ix in range(nx):
            a = ix / (nx - 1.0) if nx > 1 else 0.0
            s, t = (b, a) if flip else (a, b)
            u, v = du.ParameterAt(s), dv.ParameterAt(t)
            p, n = srf.PointAt(u, v), srf.NormalAt(u, v)
            if toward is not None and (toward - p) * n < 0:
                n = -n
            pts.append(p + n * 0.03)
            nrm.append(n)
    return pts, nrm


class MyComponent(Grasshopper.Kernel.GH_ScriptInstance):

    def _state(self):
        key = "luxmap_v1_" + str(ghenv.Component.InstanceGuid)
        st = sc.sticky.get(key)
        if st is None:
            st = {"map_key": None, "peak": [], "win_key": None, "wins": []}
            sc.sticky[key] = st
        return st

    def RunScript(self,
            run: bool,
            facade: Rhino.Geometry.Surface,
            windows: list[Rhino.Geometry.Brep],
            cd: float,
            limit: float,
            watt: float,
            flip: bool,
            reset: bool,
            distance: float):
        cd = 1.0 if cd is None else cd
        limit = 10.0 if limit is None else limit
        watt = 0.2 if watt is None else watt
        st = self._state()
        self.ready = False

        frame = sc.sticky.get("luxmap_frame")
        if frame is None:
            return "Waiting for the LED Wall component: open LED_Wall.gh and set its run = True.", None, None, None, None
        if facade is None:
            return "Connect a facade surface (layer 'LED Facade').", None, None, None, None

        nx, nz = frame["nx"], frame["nz"]
        if "cols" in frame:                      # LED Wall v3: colour + brightness per LED
            frame_cols, frame_bright = frame["cols"], frame["bright"]
        else:                                    # older LED Wall code: rebuild the colours
            energy, spark = frame["energy"], frame["spark"]
            br, bg, bb = frame["rgb"]
            frame_cols, frame_bright = {}, {}
            for i in set(energy) | set(spark):
                e, s_ = energy.get(i, 0.0), spark.get(i, 0.0)
                frame_cols[i] = (min(int(18 + (br - 18) * e + 255 * s_), 255),
                                 min(int(18 + (bg - 18) * e + 255 * s_), 255),
                                 min(int(22 + (bb - 22) * e + 255 * s_), 255))
                frame_bright[i] = min(max(e, s_), 1.0)

        # 1) windows: centre, direction, mesh (only when the windows or the distance change)
        wins = [w for w in (windows or []) if w is not None]
        axis, model_dist = _street_axis(facade, wins)
        street = model_dist if not distance or distance <= 0 else max(distance, 1.0)
        shift = street - model_dist
        wkey = tuple((round(w.GetBoundingBox(True).Center.X, 3),
                      round(w.GetBoundingBox(True).Center.Y, 3),
                      round(w.GetBoundingBox(True).Center.Z, 3)) for w in wins) + (round(shift, 3),)
        if st["win_key"] != wkey:
            st["win_key"] = wkey
            xf = rg.Transform.Translation(axis * shift)
            moved = []
            for w in wins:
                w = w.DuplicateBrep()
                w.Transform(xf)
                moved.append(w)
            st["wins"] = [_window_info(w) for w in moved]
            st["peak"] = [0.0] * len(wins)
            o = facade.PointAt(facade.Domain(0).Mid, facade.Domain(1).Mid)
            st["buildings"] = _moved_buildings(o, axis, shift) if abs(shift) > 0.05 else []
        if reset:
            st["peak"] = [0.0] * len(st["wins"])

        # 2) map the LED grid onto the facade (only when something changed)
        toward = None
        if st["wins"]:
            sx = sum(c.X for c, _, _ in st["wins"]) / float(len(st["wins"]))
            sy = sum(c.Y for c, _, _ in st["wins"]) / float(len(st["wins"]))
            sz = sum(c.Z for c, _, _ in st["wins"]) / float(len(st["wins"]))
            toward = rg.Point3d(sx, sy, sz)
        key = _surface_key(facade, nx, nz, flip) + (st["win_key"],)
        if st["map_key"] != key:
            st["map_key"] = key
            st["pts"], st["nrm"] = _map_leds(facade, nx, nz, flip, toward)
            off_cloud = rg.PointCloud()
            off_cloud.AddRange(st["pts"])
            st["off_cloud"] = off_cloud
            fm = rg.Mesh()
            for m in rg.Mesh.CreateFromBrep(facade.ToBrep(), rg.MeshingParameters.FastRenderMesh) or []:
                fm.Append(m)
            st["facade_mesh"] = fm
            # LED screen: one mesh vertex per LED, coloured every frame
            sm = rg.Mesh()
            for q, nn in zip(st["pts"], st["nrm"]):
                sm.Vertices.Add(q.X + nn.X * 0.01, q.Y + nn.Y * 0.01, q.Z + nn.Z * 0.01)
            for iz in range(nz - 1):
                for ix in range(nx - 1):
                    a = iz * nx + ix
                    sm.Faces.AddFace(a, a + 1, a + 1 + nx, a + nx)
            st["screen"] = sm
        P, N = st["pts"], st["nrm"]

        # 3) lit LEDs of this frame: position, direction, brightness and colour
        lit = []
        lit_cloud = rg.PointCloud()
        for i, c in frame_cols.items():
            if i >= len(P):
                continue
            col = System.Drawing.Color.FromArgb(c[0], c[1], c[2])
            lit_cloud.Add(P[i], col)
            lit.append((P[i], N[i], frame_bright.get(i, 0.0), i, col))

        # 4) light at each window (sum over the lit LEDs).
        #    Many LEDs (picture from led_show.py): neighbours are added together in
        #    small blocks first (same total light, ~20x faster).
        blk = 1 if len(lit) < 1500 else 3
        cells = {}
        for p, nl, b, i, _ in lit:
            if b <= 0:
                continue
            ck = ((i % nx) // blk, (i // nx) // blk)
            cc = cells.get(ck)
            if cc is None:
                cells[ck] = [p.X * b, p.Y * b, p.Z * b, b, nl.X, nl.Y, nl.Z]
            else:
                cc[0] += p.X * b; cc[1] += p.Y * b; cc[2] += p.Z * b; cc[3] += b
        src = [(cc[0] / cc[3], cc[1] / cc[3], cc[2] / cc[3], cc[3], cc[4], cc[5], cc[6])
               for cc in cells.values()]
        lux, cols = [], []
        for k, (c, n, _) in enumerate(st["wins"]):
            E = 0.0
            cx, cy, cz, wx, wy, wz = c.X, c.Y, c.Z, n.X, n.Y, n.Z
            for px, py, pz, b, lx, ly, lz in src:
                dx, dy, dz = cx - px, cy - py, cz - pz
                d2 = dx * dx + dy * dy + dz * dz
                if d2 < 1e-4:
                    continue
                E += b * abs(lx * dx + ly * dy + lz * dz) * abs(wx * dx + wy * dy + wz * dz) / (d2 * d2)
            E *= cd
            lux.append(E)
            if E > st["peak"][k]:
                st["peak"][k] = E
            cols.append(GREEN if E < 0.7 * limit else (YELLOW if E < limit else RED))
        peak = list(st["peak"])

        # 5) report
        power = sum(x[2] for x in lit) * watt
        over_now = sum(1 for e in lux if e >= limit)
        over_ever = sum(1 for e in peak if e >= limit)
        report = "\n".join([
            "Lux Map Simulator",
            "LEDs on facade: %d (lit now: %d)" % (nx * nz, len(lit)),
            "Street width (facade to nearest window): %.1f m (model: %.1f m)" % (street, model_dist),
            "Windows over %.1f lux now: %d of %d" % (limit, over_now, len(lux)),
            "Brightest window now: %.2f lux" % (max(lux) if lux else 0.0),
            "Windows over the limit at any time since reset: %d" % over_ever,
            "Highest peak: %.2f lux" % (max(peak) if peak else 0.0),
            "Facade power now: %.0f W (about %.1f kWh for 5 hours at this level)" % (power, power * 5 / 1000.0),
            "(estimate: no reflections, no blocking by other buildings)"])

        # keep for drawing
        self.off_cloud = st["off_cloud"]
        self.lit_cloud = lit_cloud
        self.facade_mesh = st["facade_mesh"]
        screen = st["screen"]
        vc = [OFF] * screen.Vertices.Count
        for _, _, _, i, col in lit:
            if i < len(vc):
                vc[i] = col
        screen.VertexColors.SetColors(System.Array[System.Drawing.Color](vc))
        self.screen = screen
        self.win_meshes = [(w[2], col) for w, col in zip(st["wins"], cols)]
        self.buildings = st.get("buildings", [])
        box = facade.GetBoundingBox(True)
        for w in st["wins"]:
            box.Union(w[2].GetBoundingBox(True))
        for m in self.buildings:
            box.Union(m.GetBoundingBox(True))
        self.box = box
        self.dot = 4
        self.ready = True

        # keep animating together with the LED Wall component
        if run:
            comp = ghenv.Component
            doc = comp.OnPingDocument()
            if doc is not None:
                def _again(d):
                    comp.ExpireSolution(False)
                doc.ScheduleSolution(40, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_again))
            return report, lux, peak, None, None

        all_cols = [OFF] * len(P)
        for _, _, _, i, col in lit:
            all_cols[i] = col
        return report, lux, peak, P, all_cols

    # ------------------------------------------------------------- drawing
    def get_ClippingBox(self):
        return getattr(self, "box", rg.BoundingBox.Empty)

    def DrawViewportMeshes(self, args):
        if not getattr(self, "ready", False):
            return
        d = args.Display
        d.DrawMeshShaded(self.facade_mesh, Rhino.Display.DisplayMaterial(System.Drawing.Color.FromArgb(10, 10, 12)))
        d.DrawMeshFalseColors(self.screen)          # smooth LED screen
        for mesh in self.buildings:
            d.DrawMeshShaded(mesh, Rhino.Display.DisplayMaterial(BUILDING, 0.5))
        for mesh, col in self.win_meshes:
            d.DrawMeshShaded(mesh, Rhino.Display.DisplayMaterial(col))

    def DrawViewportWires(self, args):
        if not getattr(self, "ready", False):
            return
        d = args.Display
        # bright LED dots on top of the screen (dots only when there are few LEDs)
        if self.lit_cloud.Count < 2500:
            d.DrawPointCloud(self.off_cloud, self.dot, OFF)
            d.DrawPointCloud(self.lit_cloud, self.dot + 2)
        else:
            d.DrawPointCloud(self.lit_cloud, 3)
