# Kazuko: what you do, step by step

> 🆕 **Updated version (7 December).** The LED Wall now looks like our reference video:
> a white glowing body, rainbow "silk" streams pouring off the limbs that move, a twinkling
> starfield and a blue glow line on the floor. If you already did Steps 2 and 3, just
> **paste the two new codes again** (Step 2 = LED Wall code, Step 3a = Lux Map code).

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

## Step 2: Replace the LED Wall code (10 min)

The LED Wall gets a **new look** (like our reference video) and now **shares** each frame,
so the new Lux Map component can read it.

1. In Grasshopper, double-click the **LED Wall** component to open its code.
2. Press **Ctrl + A** (select everything) and **Delete**.
3. Paste **all** of the code in the section **"The LED Wall code"** at the end of this message.
4. Close the editor. You should see:
   - the body glowing **white**, with a coloured halo
   - **coloured streams** pouring off the arms and legs when they move, curling slowly
   - small **twinkling stars** all over the wall
   - a **blue glow line** along the bottom

The sliders work as before. Two of them mean something new:
- `hue`: the **start colour** of the rainbow (try 0.55 cyan, 0.8 purple, 0.0 red)
- `sparkle`: how many stream particles are born per frame (try 25–60; more = thicker streams, slower)

**To tune the look without new sliders**, change the numbers near the top of the code
(section "the look"): `STAR_DENSITY`, `STAR_LEVEL`, `FLOOR_ROWS`, `FLOW` (how much the streams
curl), `PARTICLE_LIFE` (how long the streams are), `RAINBOW` (how colourful).

*What "shares each frame" means: `sc.sticky` is a shared memory inside Rhino. The webcam code
already uses it. Now the LED Wall also puts "which LEDs are on, their colour and brightness"
there every frame, under the name `luxmap_frame`.*

✅ Done when: the new look is moving. **Save** `LED_Wall.gh`.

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
| 2 Street width | ask Samiha for a street with `STREET_WIDTH` = 20 | fewer red windows | |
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

## The LED Wall code

For Step 2. Copy everything from the first line `# Lux Map Simulator - LED Wall component` to the
last line `d.DrawPointCloud(self.lit, self.dot)`.

```python
# Lux Map Simulator - LED Wall component - Grasshopper Python 3 Script component (Rhino 8).
#
# A grid of LEDs on a vertical wall (XZ plane, look at it in the Front view).
# The look: a glowing white body with a coloured halo, rainbow "silk" streams that
# pour off the limbs that MOVE and curl in a slow flow field, a twinkling starfield
# over the whole wall, and a blue glow line along the floor.
#
# Body source:
#   - nothing connected to `body`  -> a built-in dancing stick figure
#   - curves connected to `body`   -> your own curves from Rhino (draw them in the
#                                     Front view, then move them with Gumball)
#
# Inputs (all have sliders on the canvas):
#   run       True = animate, False = pause
#   speed     animation speed
#   width     wall width  (model units, e.g. m)
#   height    wall height
#   spacing   distance between LEDs (smaller = more LEDs, slower)
#   glow      radius of the soft glow around the body
#   sparkle   how many stream particles are born per frame (more when you move fast)
#   hue       start colour of the rainbow (0..1 around the colour wheel)
#   trail     how long lit LEDs keep glowing (0 = none, 0.95 = long)
#   body      optional curves (list)
#   webcam    True = listen to webcam/body_tracker.py (UDP port 6000);
#             your body from the camera replaces the dancer
#
# Outputs:
#   info      text summary
#   leds      LED points (for baking / later steps)
#   colors    one colour per LED (same order as leds)
import math
import random
import time

import System
import Rhino
import Rhino.Geometry as rg
import Grasshopper
import scriptcontext as sc

# ---------------------------------------------------------------- the look
# Change these numbers to tune the effect (no new sliders needed).
STAR_DENSITY = 0.035     # share of LEDs that are twinkling stars (0 = no stars)
STAR_LEVEL = 0.35        # star brightness (0..1)
FLOOR_ROWS = 3           # rows of the blue glow line at the bottom (0 = none)
FLOOR_LEVEL = 0.7        # brightness of the floor line
FLOOR_HUE = 0.62         # colour of the floor line (0.62 = blue)
FLOW = 0.9               # how strongly the streams curl (0 = straight lines)
PARTICLE_LIFE = 2.2      # seconds a stream particle lives
RAINBOW = 0.45           # how much the colour changes across the wall (0 = one colour)
MAX_PARTICLES = 4000


def _hsv(h, s, v):
    """HSV (0..1) -> System.Drawing.Color"""
    h = h % 1.0
    i = int(h * 6.0)
    f = h * 6.0 - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return System.Drawing.Color.FromArgb(int(r * 255), int(g * 255), int(b * 255))


def _rgb(h, s, v):
    """HSV (0..1) -> (r, g, b) tuple of 0..255"""
    c = _hsv(h, s, min(max(v, 0.0), 1.0))
    return (c.R, c.G, c.B)


def _seg_dist(px, pz, ax, az, bx, bz):
    """Distance from point P to segment AB (2D, in the wall plane)."""
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-12:
        return math.hypot(px - ax, pz - az)
    t = ((px - ax) * dx + (pz - az) * dz) / L2
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def dancer(t, W, H):
    """Built-in stick-figure dancer. Returns list of (ax, az, bx, bz, thickness)."""
    s = H / 2.3                                   # figure scale relative to wall
    cx = W * 0.5 + W * 0.3 * math.sin(t * 0.35)   # walks left/right
    hip = (cx + 0.05 * s * math.sin(t * 2.0), 0.95 * s + 0.08 * s * math.sin(t * 4.0))
    lean = 0.18 * s * math.sin(t * 1.3)
    neck = (hip[0] + lean, hip[1] + 0.62 * s)
    head = (neck[0] + 0.05 * s * math.sin(t * 2.6), neck[1] + 0.2 * s)
    segs = [(hip[0], hip[1], neck[0], neck[1], 0.13 * s),        # torso
            (neck[0], neck[1], head[0], head[1], 0.05 * s),      # neck
            (head[0], head[1], head[0], head[1], 0.13 * s)]      # head (a dot)
    # arms
    for side, ph in ((-1, 0.0), (1, math.pi)):
        sh = (neck[0] + side * 0.17 * s, neck[1] - 0.04 * s)
        a1 = math.pi / 2 + side * (1.0 + 0.9 * math.sin(t * 2.2 + ph))
        el = (sh[0] + 0.3 * s * math.cos(a1), sh[1] + 0.3 * s * math.sin(a1))
        a2 = a1 + side * (0.6 + 0.7 * math.sin(t * 3.1 + ph))
        ha = (el[0] + 0.28 * s * math.cos(a2), el[1] + 0.28 * s * math.sin(a2))
        segs += [(sh[0], sh[1], el[0], el[1], 0.05 * s), (el[0], el[1], ha[0], ha[1], 0.04 * s),
                 (neck[0], neck[1] - 0.04 * s, sh[0], sh[1], 0.05 * s)]
    # legs
    for side, ph in ((-1, 0.0), (1, math.pi)):
        hp = (hip[0] + side * 0.1 * s, hip[1])
        a1 = -math.pi / 2 + side * 0.25 + 0.45 * math.sin(t * 2.0 + ph)
        kn = (hp[0] + 0.45 * s * math.cos(a1), hp[1] + 0.45 * s * math.sin(a1))
        a2 = -math.pi / 2 + 0.35 * math.sin(t * 2.0 + ph + 0.8)
        ft = (kn[0] + 0.45 * s * math.cos(a2), max(0.02, kn[1] + 0.45 * s * math.sin(a2)))
        segs += [(hp[0], hp[1], kn[0], kn[1], 0.07 * s), (kn[0], kn[1], ft[0], ft[1], 0.055 * s)]
    return segs


def curves_to_segs(curves, thickness):
    """Turn Rhino curves into short segments in the wall plane (X, Z)."""
    segs = []
    for c in curves:
        if c is None:
            continue
        pl = c.ToPolyline(0.02, 0.1, 0.02, 0.5)
        if pl is None:
            continue
        pl = pl.ToPolyline()
        for i in range(pl.Count - 1):
            a, b = pl[i], pl[i + 1]
            segs.append((a.X, a.Z, b.X, b.Z, thickness))
    return segs


# ---------------------------------------------------------------- webcam (UDP)
UDP_PORT = 6000
# body landmarks of MediaPipe Pose: (start, end, thickness factor)
POSE_LIMBS = [(11, 12, 1.0), (11, 23, 1.0), (12, 24, 1.0), (23, 24, 1.0),     # torso outline
              (11, 13, 0.5), (13, 15, 0.45), (12, 14, 0.5), (14, 16, 0.45),  # arms
              (23, 25, 0.6), (25, 27, 0.5), (24, 26, 0.6), (26, 28, 0.5),    # legs
              (0, 0, 1.1)]                                                   # head (nose dot)


def read_webcam():
    """Read all waiting UDP messages from body_tracker.py, keep the newest.
    Returns (data or None, status text)."""
    import json
    import socket
    sock = sc.sticky.get("ledwall_udp")
    if sock is None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("127.0.0.1", UDP_PORT))
        except OSError as e:
            sock.close()
            return None, "webcam: cannot open port %d (%s)" % (UDP_PORT, e)
        sock.setblocking(False)
        sc.sticky["ledwall_udp"] = sock
    latest = None
    while True:
        try:
            pkt, _ = sock.recvfrom(65535)
            latest = pkt
        except (BlockingIOError, OSError):
            break
    if latest is not None:
        try:
            sc.sticky["ledwall_udp_last"] = (time.time(), json.loads(latest.decode("utf-8")))
        except ValueError:
            pass
    last = sc.sticky.get("ledwall_udp_last")
    if last is None or time.time() - last[0] > 1.0:
        return None, "webcam: waiting for body_tracker.py ..."
    data = last[1]
    if not data.get("pts"):
        return data, "webcam: connected, no body in view"
    return data, "webcam: tracking your body"


def close_webcam():
    sock = sc.sticky.pop("ledwall_udp", None)
    if sock is not None:
        sock.close()


def webcam_segs(data, W, H):
    """Landmarks (0..1 picture coords) -> wall segments."""
    pts = data.get("pts") or []
    if len(pts) < 29:
        return []
    th = H * 0.045
    segs = []
    for a, b, f in POSE_LIMBS:
        pa, pb = pts[a], pts[b]
        if pa[2] < 0.5 or pb[2] < 0.5:
            continue
        segs.append((pa[0] * W, (1 - pa[1]) * H, pb[0] * W, (1 - pb[1]) * H, th * f))
    return segs


class MyComponent(Grasshopper.Kernel.GH_ScriptInstance):

    # ---------------------------------------------------------------- state
    def _state(self):
        key = "ledwall_v3_" + str(ghenv.Component.InstanceGuid)
        st = sc.sticky.get(key)
        if st is None:
            st = {"t": 0.0, "last": time.time(), "grid_key": None,
                  "energy": [], "particles": []}
            sc.sticky[key] = st
        return st

    # ------------------------------------------------------------ main loop
    def RunScript(self, run: bool, speed: float, width: float, height: float,
                  spacing: float, glow: float, sparkle: int, hue: float,
                  trail: float, body: list, webcam: bool):
        W = width or 6.0
        H = height or 3.5
        sp = max(spacing or 0.06, 0.02)
        glow = 0.15 if glow is None else glow
        sparkle = 25 if sparkle is None else int(sparkle)
        hue = 0.55 if hue is None else hue
        trail = 0.7 if trail is None else min(max(trail, 0.0), 0.99)
        speed = 1.0 if speed is None else speed

        st = self._state()
        now = time.time()
        dt = min(now - st["last"], 0.1)
        st["last"] = now
        if run:
            st["t"] += dt * speed * 2.0
        t = st["t"]

        # LED grid (rebuilt only when size or spacing change)
        nx, nz = int(W / sp) + 1, int(H / sp) + 1
        gk = (nx, nz, sp)
        if st["grid_key"] != gk:
            st["grid_key"] = gk
            st["energy"] = {}           # index -> brightness, only for lit LEDs
            st["particles"] = []
            st["prev_segs"] = None
            rnd = random.Random(7)
            st["stars"] = [(rnd.randrange(nx * nz), rnd.random(), rnd.uniform(0, 6.3), rnd.uniform(1.0, 4.0))
                           for _ in range(int(nx * nz * STAR_DENSITY))]
            st["pts"] = [rg.Point3d(ix * sp, 0, iz * sp) for iz in range(nz) for ix in range(nx)]
            off_cloud = rg.PointCloud()
            off_cloud.AddRange(st["pts"])
            st["off_cloud"] = off_cloud
        energy = st["energy"]
        pts = st["pts"]

        # body segments: webcam > your curves > built-in dancer
        curves = [c for c in (body or []) if c is not None]
        cam, cam_status, mask = None, "", None
        if webcam:
            cam, cam_status = read_webcam()
        else:
            close_webcam()
        segs = []
        if cam is not None:
            segs = webcam_segs(cam, W, H)
            m = cam.get("mask") or {}
            if "1" in (m.get("data") or ""):
                mask = m
            source = "webcam"
        if not segs and mask is None:
            if curves:
                segs, source = curves_to_segs(curves, 0.06), "your curves"
            elif cam is not None:
                source = "webcam (nobody in view)"
            else:
                segs, source = dancer(t, W, H), "built-in dancer"
        if cam_status:
            source += " | " + cam_status

        # 0) fade the trail of the previous frame
        if run:
            for i in list(energy):
                e = energy[i] * trail
                if e < 0.03:
                    del energy[i]
                else:
                    energy[i] = e

        # 1) light LEDs covered by / near the body (only inside each limb's box)
        reach = glow
        for (ax, az, bx, bz, th) in segs:
            x0 = max(0, int((min(ax, bx) - th - reach) / sp))
            x1 = min(nx - 1, int((max(ax, bx) + th + reach) / sp) + 1)
            z0 = max(0, int((min(az, bz) - th - reach) / sp))
            z1 = min(nz - 1, int((max(az, bz) + th + reach) / sp) + 1)
            for iz in range(z0, z1 + 1):
                pz = iz * sp
                row = iz * nx
                for ix in range(x0, x1 + 1):
                    d = _seg_dist(ix * sp, pz, ax, az, bx, bz) - th
                    if d <= 0:
                        v = 1.0
                    elif d < reach:
                        v = (1.0 - d / reach) ** 2 * 0.45
                    else:
                        continue
                    if v > energy.get(row + ix, 0.0):
                        energy[row + ix] = v

        # 1b) webcam silhouette: light every LED that falls inside your outline
        edge_cells = []
        if mask is not None:
            mw, mh, md = int(mask["w"]), int(mask["h"]), mask["data"]
            col_of = [min(int(ix * sp / W * mw), mw - 1) for ix in range(nx)]
            for iz in range(nz):
                j = min(int((1 - iz * sp / H) * mh), mh - 1)
                mrow = md[j * mw:(j + 1) * mw]
                if "1" not in mrow:
                    continue
                row = iz * nx
                for ix in range(nx):
                    if mrow[col_of[ix]] == "1":
                        energy[row + ix] = 1.0
            # outline cells (a "1" next to a "0") are where sparkles are born
            for j in range(mh):
                for i in range(mw):
                    if md[j * mw + i] == "1" and (
                            i in (0, mw - 1) or j in (0, mh - 1) or
                            md[j * mw + i - 1] == "0" or md[j * mw + i + 1] == "0" or
                            md[(j - 1) * mw + i] == "0" or md[(j + 1) * mw + i] == "0"):
                        edge_cells.append(((i + 0.5) / mw * W, (1 - (j + 0.5) / mh) * H))

        # 2) stream particles: born on the limbs that MOVE, carried by their speed,
        #    then curled by a slow flow field. Each keeps the colour it was born with.
        parts = st["particles"]
        prev = st.get("prev_segs")
        st["prev_segs"] = segs
        moving = []                       # (x, z, vx, vz, speed, thickness)
        if run and segs and prev and len(prev) == len(segs) and dt > 1e-4:
            for (ax, az, bx, bz, th), (pax, paz, pbx, pbz, _) in zip(segs, prev):
                for u in (0.0, 0.5, 1.0):
                    x, z = ax + (bx - ax) * u, az + (bz - az) * u
                    vx = (x - (pax + (pbx - pax) * u)) / dt
                    vz = (z - (paz + (pbz - paz) * u)) / dt
                    v_ = math.hypot(vx, vz)
                    if H * 0.08 < v_ < H * 20:          # ignore still limbs and jumps
                        moving.append((x, z, vx, vz, v_, th))

        def _birth_hue(x):
            return hue + RAINBOW * (x / W) + 0.12 * math.sin(t * 0.5) + random.uniform(-0.03, 0.03)

        if run and (segs or edge_cells):
            # a few slow particles all around the outline (a soft shimmer)
            for _ in range(max(1, sparkle // 4)):
                ang = random.uniform(0, 2 * math.pi)
                if edge_cells:
                    px, pz = random.choice(edge_cells)
                else:
                    ax, az, bx, bz, th = random.choice(segs)
                    u = random.random()
                    px = ax + (bx - ax) * u + math.cos(ang) * th
                    pz = az + (bz - az) * u + math.sin(ang) * th
                v = random.uniform(0.05, 0.25) * H
                parts.append([px, pz, math.cos(ang) * v, math.sin(ang) * v, 1.0, _birth_hue(px)])
            # the streams: many particles where the body moves fast
            if moving:
                total = sum(m[4] for m in moving)
                n_move = int(sparkle * min(4.0, total / (H * 3.0)))
                weights = [m[4] for m in moving]
                for m in random.choices(moving, weights=weights, k=n_move):
                    x, z, vx, vz, _, th = m
                    ang = random.uniform(0, 2 * math.pi)
                    k = random.uniform(0.2, 0.55)
                    px, pz = x + math.cos(ang) * th, z + math.sin(ang) * th
                    parts.append([px, pz, vx * k + random.gauss(0, 0.04) * H,
                                  vz * k + random.gauss(0, 0.04) * H, 1.0, _birth_hue(px)])
        if run:
            alive = []
            drag = math.exp(-1.4 * dt * speed)
            for p in parts:
                # slow swirling flow field -> silky curls
                fx = math.sin(p[1] / H * 5.0 + t * 0.7) + 0.5 * math.sin(p[1] / H * 11.0 - t * 1.3)
                fz = math.cos(p[0] / W * 5.0 - t * 0.6) + 0.5 * math.cos(p[0] / W * 9.0 + t * 1.1)
                p[2] = p[2] * drag + fx * FLOW * H * dt * speed
                p[3] = p[3] * drag + (fz * FLOW - 0.15) * H * dt * speed
                p[0] += p[2] * dt * speed
                p[1] += p[3] * dt * speed
                p[4] -= dt * speed / PARTICLE_LIFE
                if p[4] > 0 and 0 <= p[0] <= W and 0 <= p[1] <= H:
                    alive.append(p)
            parts[:] = alive[-MAX_PARTICLES:]

        # 3) colour of every LED that is not off: index -> (r, g, b), plus brightness
        cols, bright = {}, {}

        def _put(i, rgb, b):
            old = cols.get(i)
            if old is None:
                cols[i] = rgb
            else:
                cols[i] = (min(old[0] + rgb[0], 255), min(old[1] + rgb[1], 255), min(old[2] + rgb[2], 255))
            if b > bright.get(i, 0.0):
                bright[i] = min(b, 1.0)

        # a) starfield: a few LEDs twinkle all over the wall
        for i, h, ph, rate in st["stars"]:
            b = STAR_LEVEL * (0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * rate + ph)) ** 3)
            _put(i, _rgb(h, 0.55, b), b)
        # b) glow line along the floor
        for iz in range(min(FLOOR_ROWS, nz)):
            for ix in range(nx):
                b = FLOOR_LEVEL * (1.0 - iz / float(max(FLOOR_ROWS, 1))) * (0.75 + 0.25 * math.sin(t * 1.5 + ix * 0.15))
                _put(iz * nx + ix, _rgb(FLOOR_HUE, 0.85, b), b)
        # c) the body: white core, coloured glow and trail
        hr, hg, hb = _rgb(hue, 0.9, 1.0)
        for i, e in energy.items():
            w = e ** 3                    # only the inside (e close to 1) turns white
            _put(i, (int(hr * e * (1 - w) + 245 * w), int(hg * e * (1 - w) + 245 * w),
                     int(hb * e * (1 - w) + 255 * w)), e)
        # d) stream particles, added on top (a particle lights the nearest LED)
        for p in parts:
            i = int(round(p[1] / sp)) * nx + int(round(p[0] / sp))
            if 0 <= i < nx * nz:
                life = p[4]
                _put(i, _rgb(p[5], 0.75, life), life)

        lit = rg.PointCloud()
        for i, c in cols.items():
            lit.Add(pts[i], System.Drawing.Color.FromArgb(c[0], c[1], c[2]))

        # keep for drawing
        self.W, self.H = W, H
        self.off_cloud = st["off_cloud"]
        self.lit = lit
        self.box = rg.BoundingBox(rg.Point3d(-0.2, -0.2, -0.2), rg.Point3d(W + 0.2, 0.2, H + 0.2))
        self.dot = max(3, int(sp * 70))

        # share this frame with the Lux Map component (lux_map/lux_map_component.py).
        # Only the LEDs that are on are copied, so this stays cheap.
        sc.sticky["luxmap_frame"] = {
            "nx": nx, "nz": nz, "W": W, "H": H,
            "cols": cols, "bright": bright, "t": now}

        info = "LEDs: %d x %d = %d | lit: %d | particles: %d | body: %s" % (
            nx, nz, nx * nz, len(cols), len(parts), source)

        # 4) keep animating: ask Grasshopper for another solution in ~20 ms
        if run:
            comp = ghenv.Component
            doc = comp.OnPingDocument()
            if doc is not None:
                def _again(d):
                    comp.ExpireSolution(False)
                doc.ScheduleSolution(20, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_again))
            # outputs stay empty while running (keeps it fast); pause to get them
            return info + " | pause (run = False) to output points", None, None

        off = System.Drawing.Color.FromArgb(18, 18, 22)
        out_cols = [off] * (nx * nz)
        for i, c in cols.items():
            out_cols[i] = System.Drawing.Color.FromArgb(c[0], c[1], c[2])
        return info, pts, out_cols

    # ------------------------------------------------------------- drawing
    def get_ClippingBox(self):
        # tells Grasshopper where we draw, so the LEDs are not clipped away
        return getattr(self, "box", rg.BoundingBox.Empty)

    def DrawViewportMeshes(self, args):
        # black backing panel behind the LEDs
        if not hasattr(self, "W"):
            return
        mat = Rhino.Display.DisplayMaterial(System.Drawing.Color.Black)
        rect = rg.Mesh.CreateFromPlane(
            rg.Plane(rg.Point3d(self.W / 2, 0.02, self.H / 2), rg.Vector3d.XAxis, rg.Vector3d.ZAxis),
            rg.Interval(-self.W / 2 - 0.1, self.W / 2 + 0.1),
            rg.Interval(-self.H / 2 - 0.1, self.H / 2 + 0.1), 1, 1)
        args.Display.DrawMeshShaded(rect, mat)

    def DrawViewportWires(self, args):
        if not hasattr(self, "lit"):
            return
        d = args.Display
        d.DrawPointCloud(self.off_cloud, self.dot, System.Drawing.Color.FromArgb(18, 18, 22))
        d.DrawPointCloud(self.lit, self.dot)
```

---

## The Lux Map code

For Step 3a. Copy everything from the first line `# Lux Map Simulator - Lux Map component` to the
last line `d.DrawPointCloud(self.lit_cloud, self.dot + 2)`.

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
        for i, c in frame_cols.items():
            if i >= len(P):
                continue
            col = System.Drawing.Color.FromArgb(c[0], c[1], c[2])
            lit_cloud.Add(P[i], col)
            lit.append((P[i], N[i], frame_bright.get(i, 0.0), i, col))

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
