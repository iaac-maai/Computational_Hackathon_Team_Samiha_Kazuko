# Kazuko: what you do, step by step

Hi Kazuko! We are turning our LED Wall into **Lux Map Simulator** (*Mapping where every lux goes*).
The idea: the LED animation goes onto a **3D Barcelona street**, and the tool measures how much light
reaches each **neighbour's window** across the street. Windows turn **green** (OK), **yellow**
(close to the limit) or **red** (too bright). It's about Christmas lights in Barcelona's narrow streets.

**Your job:** the Grasshopper part (Steps 1–4) and sending back test results (Step 5).
**Samiha's job:** the 3D street in Rhino, the video, the presentation, GitHub at the end.

We share **files by WhatsApp / email / Drive**, not GitHub. Samiha sends you:
- `LED_Wall.gh` (our Grasshopper file)
- `street.3dm` (the Barcelona street in Rhino)

> ⚠️ **Rule:** only **you** change `LED_Wall.gh` from now on, and only Samiha changes `street.3dm`.
> When you change `LED_Wall.gh`, send Samiha the newest copy with the date in the name
> (e.g. `LED_Wall_8dec_evening.gh`).

---

## Step 1: Open the files (5 min)

Put both files in one folder. Then **always in this order**:
1. Open **Rhino 8** → **File > Open** → `street.3dm`.
2. Type `Grasshopper`, press **Enter** → **File > Open Document** → `LED_Wall.gh`.
3. The dancer should move as before (Front view).

---

## Step 2: Add 7 lines to the LED Wall component (10 min)

The LED Wall must now **share** each frame, so the new component can read it.

1. In Grasshopper, double-click the **LED Wall** component to open its code.
2. Press **Ctrl + F** and search for this line (near the end of `RunScript`):
   ```python
           info = "LEDs: %d x %d = %d | lit: %d | particles: %d | body: %s" % (
   ```
3. Click at the start of that line and paste these lines **just above it**
   (keep the 8 spaces at the start of each line, the same as the `info` line):

```python
        # share this frame with the Lux Map component (lux_map/lux_map_component.py).
        # Only the lit LEDs are copied, so this stays cheap.
        sc.sticky["luxmap_frame"] = {
            "nx": nx, "nz": nz, "W": W, "H": H,
            "energy": dict(energy), "spark": spark,
            "rgb": (br, bg, bb), "t": now}
```

4. Close the editor. The dancer should move exactly as before.

*What this does: `sc.sticky` is a shared memory inside Rhino. The webcam code already uses it.
Now the LED Wall puts "which LEDs are lit, and how bright" there every frame.*

✅ Done when: the dancer still moves. **Save** `LED_Wall.gh`.

---

## Step 3: Make the new Lux Map component (45 min)

### 3a. Add the component
1. Double-click an empty spot on the canvas, type `Script`, add the **Script** component (Rhino 8).
2. Right-click its name → rename it **Lux Map**.
3. Double-click it → choose **Python 3** → delete everything inside → paste **all** of the code
   at the end of this message (section "The Lux Map code") → close.

### 3b. Inputs and outputs
Zoom in on the component and use the **+** / **−** signs to get **8 inputs** and **5 outputs**.
Right-click each input to rename it and set **Type hint** and **access**:

| Input | Type hint | Access | Connect to |
|---|---|---|---|
| `run` | bool | Item | **Boolean Toggle**, True |
| `facade` | Surface | Item | **Geometry Pipeline**, layer filter `LED Facade` |
| `windows` | Brep | **List** | **Geometry Pipeline**, layer filter `Windows` |
| `cd` | float | Item | **Number Slider** 0.1 to 5, start 1.0 |
| `limit` | float | Item | **Number Slider** 1 to 20, start 10 |
| `watt` | float | Item | **Number Slider** 0.05 to 1, start 0.2 |
| `flip` | bool | Item | **Boolean Toggle**, False |
| `reset` | bool | Item | **Button** |

Outputs, in this order: `report`, `lux`, `peak`, `leds`, `colors`.
Connect `report` to a **Panel** (make it big enough for 8 lines).

> 💡 **Geometry Pipeline:** Params tab → Geometry → **Geometry Pipeline**. Double-click it,
> type the layer name in **Layer filter** (`LED Facade` or `Windows`, exactly), tick
> **Surface** and **Brep**. It picks up Samiha's objects automatically, even when she
> sends a new street.

### 3c. Look at it
- In Rhino, maximise the **Perspective** view (`ZE` to zoom to everything).
- The dancer now also appears on the **building facade**, and the windows across the
  street are **coloured**.
- The Panel shows something like (your numbers will be different):
  ```
  Lux Map Simulator
  LEDs on facade: 5959 (lit now: 1210)
  Windows over 10.0 lux now: 3 of 28
  Brightest window now: 14.20 lux
  Windows over the limit at any time since reset: 5
  Highest peak: 18.40 lux
  Facade power now: 180 W (about 0.9 kWh for 5 hours at this level)
  (estimate: no reflections, no blocking by other buildings)
  ```

✅ Done when: the dancer moves on the 3D facade and the windows change colour.
**Save** `LED_Wall.gh` and **send it to Samiha**.

---

## Step 4: If something is wrong

| Problem | Fix |
|---|---|
| Panel says "Waiting for the LED Wall component" | The LED Wall's `run` must be True, and Step 2 must be done. |
| "Connect a facade surface" | Check the pipeline layer name is exactly `LED Facade` and `street.3dm` is open. |
| Dancer sideways / upside down on the facade | Set `flip` to True. |
| All windows always green | Move `cd` up, or check the windows pipeline finds 28 items (hover over its output). |
| All windows always red | Move `cd` down. |
| Very slow | On the LED Wall, increase `spacing` (e.g. 0.08). |
| Nothing draws | `ZE` in the Perspective view; check the component isn't grey (disabled). |
| Red error on the component | Hover over the red balloon, copy the message, send it to Samiha (she can ask Claude). |

---

## Step 5: Test it and send the results to Samiha (45 min)

Try each test and write down what you see. It goes into the documentation and the
presentation ("we tested it"). Send Samiha the filled table and 2–3 screenshots.

| Test | Do this | Expected | What you saw |
|---|---|---|---|
| 1 Brightness | `cd` 0.5 → 1 → 3 | more red windows as `cd` grows | |
| 2 Street width | Lux Map `distance` slider 6 → 10 → 20 m | fewer red windows as the street gets wider (20 m: none red) | |
| 3 Trail | LED Wall `trail` 0.7 → 0.95 | longer trails = more light = more red | |
| 4 Peak | press `reset`, wait 30 s | "at any time" count grows, then stays | |
| 5 Curved facade | ask Samiha for a street with `CURVED = True` | LEDs follow the curve | |
| 6 Webcam | LED Wall `webcam` = True, run `body_tracker.py` | your body on the facade | |
| 7 Speed | LED Wall `spacing` 0.06 → 0.1 | faster, fewer LEDs | |

**Screenshot:** in Rhino type `ViewCaptureToFile`, width 1920, height 1080.

---

## Step 6: Video and rehearsal (Tuesday evening, with Samiha)

- Samiha has the shot list. You run Grasshopper and do the webcam dance part.
- Rehearsal: about 10 minutes in total. Samiha: problem → objectives → architecture.
  **You: inside the components → demo → limits.** Samiha closes.

### What you say about the Lux Map (for the presentation)
1. "Each LED keeps its place in the grid: column and row become the same position on the facade
   surface, so it works on flat and curved facades."
2. "For every lit LED and every window we add up:
   brightness × angle at the LED × angle at the window ÷ distance². Twice as far means
   four times less light."
3. "Windows are green below 70 % of the limit, yellow below the limit, red above it.
   The limit is 10 lux, based on CIE 150 guidance for city centres before curfew."
4. "It's an estimate for early design: no reflections, and other buildings don't block the light."

---

## The Lux Map code

> ℹ️ **Newest code:** the files `lux_map/lux_map_component.py` and `led_wall/led_wall_component.py`
> are always the current version (merged with Samiha's GitHub update on 8 December). The copy below is older.

Copy all the code below, from the first line `# Lux Map Simulator - Lux Map component` to the last
line `d.DrawPointCloud(self.lit_cloud, self.dot + 2)`, and paste it into the Lux Map component (Step 3a).

```python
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

    def RunScript(self, run: bool, facade: rg.Surface, windows: list,
                  cd: float, limit: float, watt: float, flip: bool, reset: bool):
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
        energy, spark = frame["energy"], frame["spark"]
        br, bg, bb = frame["rgb"]

        # 1) windows: centre, direction, mesh (only when the windows change)
        wins = [w for w in (windows or []) if w is not None]
        wkey = tuple((round(w.GetBoundingBox(True).Center.X, 3),
                      round(w.GetBoundingBox(True).Center.Y, 3),
                      round(w.GetBoundingBox(True).Center.Z, 3)) for w in wins)
        if st["win_key"] != wkey:
            st["win_key"] = wkey
            st["wins"] = [_window_info(w) for w in wins]
            st["peak"] = [0.0] * len(wins)
        if reset:
            st["peak"] = [0.0] * len(st["wins"])

        # 2) map the LED grid onto the facade (only when something changed)
        toward = None
        if st["wins"]:
            toward = rg.Point3d(0, 0, 0)
            for c, _, _ in st["wins"]:
                toward += c
            toward /= len(st["wins"])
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
        P, N = st["pts"], st["nrm"]

        # 3) lit LEDs of this frame: position, direction, brightness and colour
        lit = []
        lit_cloud = rg.PointCloud()
        for i in set(energy) | set(spark):
            if i >= len(P):
                continue
            e = energy.get(i, 0.0)
            s_ = spark.get(i, 0.0)
            col = System.Drawing.Color.FromArgb(
                min(int(18 + (br - 18) * e + 255 * s_), 255),
                min(int(18 + (bg - 18) * e + 255 * s_), 255),
                min(int(22 + (bb - 22) * e + 255 * s_), 255))
            lit_cloud.Add(P[i], col)
            lit.append((P[i], N[i], min(max(e, s_), 1.0), i, col))

        # 4) light at each window (sum over the lit LEDs)
        lux, cols = [], []
        for k, (c, n, _) in enumerate(st["wins"]):
            E = 0.0
            for p, nl, b, _, _ in lit:
                d = c - p
                d2 = d.SquareLength
                if d2 < 1e-4:
                    continue
                inv = 1.0 / math.sqrt(d2)
                E += b * abs(nl * d) * inv * abs(n * d) * inv / d2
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
        self.win_meshes = [(w[2], col) for w, col in zip(st["wins"], cols)]
        box = facade.GetBoundingBox(True)
        for w in st["wins"]:
            box.Union(w[2].GetBoundingBox(True))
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
        for mesh, col in self.win_meshes:
            d.DrawMeshShaded(mesh, Rhino.Display.DisplayMaterial(col))

    def DrawViewportWires(self, args):
        if not getattr(self, "ready", False):
            return
        d = args.Display
        d.DrawPointCloud(self.off_cloud, self.dot, OFF)
        d.DrawPointCloud(self.lit_cloud, self.dot + 2)
```
