# LED Wall Simulator: complete project collection

IAAC Computational Design: Rhino/Grasshopper hackathon, December 2026.
Team: **Kazuko Nakao** and **Samiha Abeda**.
Collected on 7 December 2026 from the project chats and the files on your PC.

> **Note (7 Dec evening):** this is a snapshot from before Samiha's Lux Map update. The current
> code is in `led_wall/led_wall_component.py` (new look) and `lux_map/lux_map_component.py`.

Contents

1. Project brief, rules and deadlines
2. All code, in full
3. Key decisions and why
4. Open questions and next steps
5. Uploaded files in this project

---

## 1. Project brief, rules and deadlines

**Brief.** Build a simple design tool that uses Rhino/Grasshopper as its visualization
platform. Teams of two.

**Our topic.** An interactive LED wall that reacts to body movement. It was inspired by a
reference video (Pinterest) of a dancer whose silhouette lights up an LED wall and
scatters into particles. We shared screenshots of that video in the first chat.

**Final presentation must include:**
- objectives and goals of the tool
- system architecture
- limits of the tool
- a video of the tool in use

**Final deliverables:**
- presentation
- GitHub repo link of the tool
- documentation of the tool
- video of the tool in use

**Deadlines and logistics**

| When | What |
|---|---|
| Sat 6 Dec 2026 | Hackathon start (about 2 days of work) |
| Wed 9 Dec 2026 | Final day: about 2 hours of debugging, then 2 hours of presentations |
| Before Wed 9 Dec | Add the team and the tool to the course spreadsheet |

**Where things are**

| Item | Location |
|---|---|
| Shared GitHub repo (frozen; the team uses it) | https://github.com/iaac-maai/Computational_Hackathon_Team_Samiha_Kazuko |
| Clean local copy (linked to GitHub) | `C:\Users\schei\Iaac_2026-27\computational design\261206_hackathon` |
| Private working copy (no GitHub link) | `C:\Users\schei\Iaac_2026-27\computational design\261206_hackathon_draft-v1` |
| Presentation draft (private Claude slides) | https://claude.ai/artifact/9dFAettAkegx5f3B31bTi5 |
| Demo video | `media/led_wall_demo.mp4` (19 s) |
| Documentation | `docs/DOCUMENTATION.md` |

---

## 2. All code, in full

Every text and code file of the project, copied exactly as it is on your PC today, in the
private copy `261206_hackathon_draft-v1`. Each block's heading is its file name inside the
project folder.

Not included as text:
- `led_wall/LED_Wall.gh` is a binary Grasshopper file. Its Python code is
  `led_wall/led_wall_component.py` below, which is the same code as in the "LED Wall" component.
- `led_wall/webcam/models/pose_landmarker_lite.task` is Google's MediaPipe model (binary).
- Pictures and videos in `media/`.

The last part, "Helper scripts", holds two small scripts used once to make the demo video.
They are not in the project folder; the suggested file names put them in `tools/`.

### 2.1 Grasshopper LED Wall component

#### `led_wall/led_wall_component.py`

```python
# LED Wall simulator - Grasshopper Python 3 Script component (Rhino 8).
#
# A grid of LEDs on a vertical wall (XZ plane, look at it in the Front view).
# A moving "body" lights up the LEDs it covers, makes a soft glow around it,
# leaves a fading trail, and throws off white sparkle particles that drift away.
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
#   sparkle   how many particles fly off each frame
#   hue       LED colour (0..1 around the colour wheel)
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


def _hsv(h, s, v):
    """HSV (0..1) -> System.Drawing.Color"""
    h = h % 1.0
    i = int(h * 6.0)
    f = h * 6.0 - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return System.Drawing.Color.FromArgb(int(r * 255), int(g * 255), int(b * 255))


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
        key = "ledwall_v2_" + str(ghenv.Component.InstanceGuid)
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

        # 2) sparkle particles: born on the body edge, fly outwards, fade
        parts = st["particles"]
        if run and (segs or edge_cells):
            for _ in range(sparkle):
                ang = random.uniform(0, 2 * math.pi)
                if edge_cells:
                    px, pz = random.choice(edge_cells)
                else:
                    ax, az, bx, bz, th = random.choice(segs)
                    u = random.random()
                    px = ax + (bx - ax) * u + math.cos(ang) * th
                    pz = az + (bz - az) * u + math.sin(ang) * th
                v = random.uniform(0.3, 1.2) * H * 0.25
                parts.append([px, pz, math.cos(ang) * v, math.sin(ang) * v + 0.1 * v, 1.0])
        if run:
            alive = []
            for p in parts:
                p[0] += p[2] * dt * speed
                p[1] += p[3] * dt * speed
                p[3] -= 0.15 * dt * speed          # a little gravity
                p[4] -= dt * speed * 0.8           # fade out
                if p[4] > 0 and 0 <= p[0] <= W and 0 <= p[1] <= H:
                    alive.append(p)
            parts[:] = alive[-3000:]

        spark = {}
        for p in parts:
            i = int(round(p[1] / sp)) * nx + int(round(p[0] / sp))
            if 0 <= i < nx * nz:
                spark[i] = max(spark.get(i, 0.0), p[4])

        # 3) colours of the lit LEDs only (everything else stays "off")
        base = _hsv(hue, 1.0, 1.0)
        br, bg, bb = base.R, base.G, base.B
        lit = rg.PointCloud()
        lit_idx = set(energy) | set(spark)
        for i in lit_idx:
            e = energy.get(i, 0.0)
            s_ = spark.get(i, 0.0)
            r = min(int(18 + (br - 18) * e + 255 * s_), 255)
            g = min(int(18 + (bg - 18) * e + 255 * s_), 255)
            b = min(int(22 + (bb - 22) * e + 255 * s_), 255)
            lit.Add(pts[i], System.Drawing.Color.FromArgb(r, g, b))

        # keep for drawing
        self.W, self.H = W, H
        self.off_cloud = st["off_cloud"]
        self.lit = lit
        self.box = rg.BoundingBox(rg.Point3d(-0.2, -0.2, -0.2), rg.Point3d(W + 0.2, 0.2, H + 0.2))
        self.dot = max(3, int(sp * 70))

        info = "LEDs: %d x %d = %d | lit: %d | particles: %d | body: %s" % (
            nx, nz, nx * nz, len(lit_idx), len(parts), source)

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
        cols = [off] * (nx * nz)
        for i in lit_idx:
            e = energy.get(i, 0.0)
            s_ = spark.get(i, 0.0)
            cols[i] = System.Drawing.Color.FromArgb(
                min(int(18 + (br - 18) * e + 255 * s_), 255),
                min(int(18 + (bg - 18) * e + 255 * s_), 255),
                min(int(22 + (bb - 22) * e + 255 * s_), 255))
        return info, pts, cols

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

### 2.2 Webcam body tracker

#### `led_wall/webcam/body_tracker.py`

```python
"""Webcam body tracker -> Grasshopper LED wall.

Reads your webcam, finds your body with MediaPipe Pose, and sends it to
Grasshopper on this computer over UDP (127.0.0.1, port 6000), ~30 times a second.

What is sent (one small JSON message per frame):
  pts   33 body landmarks [x, y, visibility], x and y from 0 to 1
        (x = 0 left edge of the picture, y = 0 top)
  mask  your silhouette as a low-resolution grid of "0"/"1" characters
        (w x h cells, row by row from the top)

Run it from VS Code (Run > Run Without Debugging) or in a terminal:
  .venv\\Scripts\\python.exe led_wall\\webcam\\body_tracker.py
Press Q in the camera window to stop.

Test without a webcam:  add  --fake  to send a made-up moving body.
"""
import argparse
import json
import math
import socket
import time
from pathlib import Path

HOST, PORT = "127.0.0.1", 6000
MASK_W, MASK_H = 64, 36          # silhouette grid sent to Grasshopper
MODEL = Path(__file__).parent / "models" / "pose_landmarker_lite.task"


def send(sock, pts, mask_str):
    msg = {"pts": pts, "mask": {"w": MASK_W, "h": MASK_H, "data": mask_str}, "t": time.time()}
    sock.sendto(json.dumps(msg, separators=(",", ":")).encode("utf-8"), (HOST, PORT))


def run_fake(sock):
    """Sends a fake body (a moving disc + simple points) so you can test without a camera."""
    print("Sending a FAKE body to %s:%d. Ctrl+C to stop." % (HOST, PORT))
    t0 = time.time()
    while True:
        t = time.time() - t0
        cx, cy = 0.5 + 0.3 * math.sin(t * 0.8), 0.5 + 0.1 * math.sin(t * 1.7)
        rows = []
        for j in range(MASK_H):
            row = []
            for i in range(MASK_W):
                dx = (i + 0.5) / MASK_W - cx
                dy = ((j + 0.5) / MASK_H - cy) * MASK_H / MASK_W
                row.append("1" if dx * dx + dy * dy < 0.012 else "0")
            rows.append("".join(row))
        pts = [[cx, cy, 1.0]] * 33
        send(sock, pts, "".join(rows))
        time.sleep(1 / 30)


def run_camera(sock, cam_index, show):
    import cv2
    import numpy as np
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python import vision

    if not MODEL.exists():
        raise SystemExit("Model file missing: %s" % MODEL)

    options = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        output_segmentation_masks=True,
    )
    landmarker = vision.PoseLandmarker.create_from_options(options)
    connections = [(c.start, c.end) for c in vision.PoseLandmarksConnections.POSE_LANDMARKS]

    cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise SystemExit("Could not open webcam %d. Is another app using it?" % cam_index)
    print("Tracking. Sending to %s:%d. Press Q in the camera window to stop." % (HOST, PORT))

    t0 = time.time()
    frames, fps_t = 0, time.time()
    empty_mask = "0" * (MASK_W * MASK_H)
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera frame not received, stopping.")
            break
        frame = cv2.flip(frame, 1)                      # mirror: move right -> wall moves right
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = landmarker.detect_for_video(image, int((time.time() - t0) * 1000))

        pts, mask_str = [], empty_mask
        if result.pose_landmarks:
            lms = result.pose_landmarks[0]
            pts = [[round(l.x, 4), round(l.y, 4), round(l.visibility or 0.0, 3)] for l in lms]
            if result.segmentation_masks:
                m = result.segmentation_masks[0].numpy_view()
                small = cv2.resize(m.squeeze(), (MASK_W, MASK_H), interpolation=cv2.INTER_AREA)
                mask_str = "".join("1" if v > 0.5 else "0" for v in small.flatten())
                if show:
                    tint = np.zeros_like(frame)
                    tint[:, :, 0] = 255
                    sel = m.squeeze() > 0.5
                    frame[sel] = (0.5 * frame[sel] + 0.5 * tint[sel]).astype(frame.dtype)
            if show:
                h, w = frame.shape[:2]
                for a, b in connections:
                    pa, pb = lms[a], lms[b]
                    cv2.line(frame, (int(pa.x * w), int(pa.y * h)), (int(pb.x * w), int(pb.y * h)), (255, 255, 0), 2)
        send(sock, pts, mask_str)

        frames += 1
        if time.time() - fps_t > 2:
            print("fps: %.1f  body: %s" % (frames / (time.time() - fps_t), "yes" if pts else "no"))
            frames, fps_t = 0, time.time()
        if show:
            cv2.putText(frame, "Q = quit", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("Body tracker -> Grasshopper", frame)
            if frames == 1 and not getattr(run_camera, "_on_top", False):
                # bring the camera window in front of Rhino and VS Code
                cv2.setWindowProperty("Body tracker -> Grasshopper", cv2.WND_PROP_TOPMOST, 1)
                run_camera._on_top = True
            if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q"), 27):
                break

    cap.release()
    landmarker.close()
    if show:
        cv2.destroyAllWindows()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--camera", type=int, default=0, help="webcam number (0 = built-in)")
    ap.add_argument("--fake", action="store_true", help="send a fake moving body, no camera needed")
    ap.add_argument("--no-window", action="store_true", help="do not show the camera window")
    args = ap.parse_args()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if args.fake:
            run_fake(sock)
        else:
            run_camera(sock, args.camera, not args.no_window)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
```

#### `requirements.txt`

```text
mediapipe==1.3.0
opencv-python==5.1.0.95
numpy==2.5.5
```

### 2.3 VS Code and Git settings

#### `.vscode/launch.json`

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Webcam -> LED wall",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/led_wall/webcam/body_tracker.py",
      "python": "${workspaceFolder}/.venv/Scripts/python.exe",
      "console": "integratedTerminal"
    },
    {
      "name": "Fake body (no camera) -> LED wall",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/led_wall/webcam/body_tracker.py",
      "args": ["--fake"],
      "python": "${workspaceFolder}/.venv/Scripts/python.exe",
      "console": "integratedTerminal"
    }
  ]
}
```

#### `.vscode/settings.json`

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/Scripts/python.exe"
}
```

#### `.gitignore`

```gitignore
# Python
.venv/
__pycache__/
*.pyc

# Rhino / Grasshopper backups and locks
*.3dmbak
*.rhl
*.ghbak
*.gh~

# OS / editor temp files
Thumbs.db
desktop.ini
.DS_Store
~$*
*.tmp

# Local Claude notes (not part of the project)
CLAUDE_draft.md
.claude/
```

### 2.4 Presentation source (slides)

#### `presentation/slides_source/deck.json`

```json
{"v":5,"createdOnFiles":{"v":1,"at":"2026-12-06T20:10:58Z"},"lists":"css","format":{"v":1,"shared":["project/deck.css"]},"title":"LED Wall Simulator – hackathon presentation (draft)","cover":"cover","order":["cover","objectives","sources","architecture","algorithm","parameters","video","limits","next","end"],"sections":{"s1":{"description":"What the tool is and why we built it","start":"cover"},"s2":{"description":"How it is built: architecture, algorithm, controls","start":"sources"},"s3":{"description":"The tool in use, its limits and what comes next","start":"video"}},"faces":{"space-grotesk":{"family":"Space Grotesk","href":"https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap"},"inter":{"family":"Inter","href":"https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap"}},"designSystems":[]}
```

#### `presentation/slides_source/deck.css`

```css
:root {
  --ink: #0E0F14;
  --panel: #181A22;
  --paper: #F4F2EE;
  --soft: #B9BCC8;
  --muted: #4A4E5C;
  --magenta: #E25CF0;
  --cyan: #45C8E6;
}
section {
  padding: 128px;
  background: var(--ink);
  color: var(--paper);
  font-family: 'Inter', Arial, sans-serif;
  display: flex;
  flex-direction: column;
  gap: 40px;
}
section.light { background: var(--paper); color: var(--ink); }
h1, h2, h3 { font-family: 'Space Grotesk', Arial, sans-serif; margin: 0; }
h1 { font-size: 120px; font-weight: 700; line-height: 1.0; letter-spacing: -2px; }
h2 { font-size: 72px; font-weight: 600; line-height: 1.05; letter-spacing: -1px; }
h3 { font-size: 32px; font-weight: 600; line-height: 1.2; }
p { margin: 0; font-size: 32px; line-height: 1.4; color: var(--soft); }
section.light p { color: var(--muted); }
.eyebrow { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 24px; font-weight: 600; letter-spacing: 4px; text-transform: uppercase; color: var(--cyan); }
section.light .eyebrow { color: #A23BB0; }
.small { font-size: 24px; }

/* cover */
.cover { padding: 0; flex-direction: row; gap: 0; }
.cover .left { width: 960px; padding: 128px; display: flex; flex-direction: column; justify-content: space-between; }
.cover .left h1 { color: var(--paper); }
.cover .left .sub { font-size: 44px; line-height: 1.25; color: var(--soft); }
.cover .hero { width: 960px; height: 1080px; object-fit: cover; }
.accent-m { color: var(--magenta); }
.accent-c { color: var(--cyan); }

/* card rows */
.cards { display: flex; gap: 32px; }
.card { flex: 1; background: var(--panel); border-radius: 16px; padding: 40px; display: flex; flex-direction: column; gap: 16px; }
section.light .card { background: #E7E4DE; }
.card .num { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 72px; font-weight: 700; color: var(--magenta); line-height: 1; }
section.light .card .num { color: #A23BB0; }
.card p { font-size: 24px; }

/* two columns */
.cols { display: flex; gap: 64px; flex: 1; }
.cols > div { flex: 1; display: flex; flex-direction: column; gap: 24px; }

/* steps */
.steps { display: grid; grid-template-columns: 1fr 1fr; gap: 24px 64px; }
.step { display: flex; gap: 24px; align-items: flex-start; }
.step .n { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 44px; font-weight: 700; color: var(--cyan); width: 64px; line-height: 1; }
.step h3 { font-size: 32px; }
.step p { font-size: 24px; }

/* table */
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: 14px 20px; font-size: 24px; border-bottom: 1px solid #2C2F3A; }
th { font-family: 'Space Grotesk', Arial, sans-serif; color: var(--cyan); font-weight: 600; }
td { color: var(--soft); }
td b { color: var(--paper); }
section.light th { color: #A23BB0; }
section.light td { color: var(--muted); border-bottom: 1px solid #D3CFC7; }
section.light td b { color: var(--ink); }

/* video placeholder */
.videobox { flex: 1; border: 3px dashed var(--muted); border-radius: 16px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px; }
.videobox p { text-align: center; }

/* statement */
.statement { background: var(--magenta); justify-content: center; }
.statement h1 { color: var(--ink); font-size: 120px; }
.statement p { color: var(--ink); font-size: 44px; }

/* arrival motion */
.rise { animation: rise 600ms ease-out both; }
.d1 { animation-delay: 150ms; }
.d2 { animation-delay: 300ms; }
.d3 { animation-delay: 450ms; }
@keyframes rise { from { opacity: 0; transform: translateY(24px); } }

.compact .card { padding: 28px 36px; gap: 8px; }
```

#### `presentation/slides_source/slides/algorithm.html`

```html
<section id="algorithm">
<p class="eyebrow">Inside the LED Wall component</p>
<h2>Six steps, every frame</h2>
<div class="steps" style="margin-top:auto">
<div class="step rise"><p class="n">1</p><div><h3>LED grid</h3><p>Points every <i>spacing</i> on the wall, rebuilt only when size changes.</p></div></div>
<div class="step rise"><p class="n">2</p><div><h3>Body</h3><p>Thick segments from the dancer, your curves or the webcam skeleton.</p></div></div>
<div class="step rise d1"><p class="n">3</p><div><h3>Lighting</h3><p>Distance to the body: inside = full colour, near = soft glow. Webcam mask lights every LED inside you.</p></div></div>
<div class="step rise d1"><p class="n">4</p><div><h3>Trail</h3><p>Each lit LED keeps a share of its brightness, so movement leaves a fading echo.</p></div></div>
<div class="step rise d2"><p class="n">5</p><div><h3>Sparkles</h3><p>Particles are born on the outline, fly outwards with light gravity and fade to white dots.</p></div></div>
<div class="step rise d2"><p class="n">6</p><div><h3>Draw and repeat</h3><p>Two point clouds on a black panel, then Grasshopper is asked to run again in 20 ms.</p></div></div>
</div>
<aside>Speed trick: only LEDs near each limb are tested, and only lit LEDs are recoloured each frame. That keeps about 4,000 to 6,000 LEDs at 15 to 20 frames per second in plain Python.</aside>
</section>
```

#### `presentation/slides_source/slides/architecture.html`

```html
<section id="architecture" class="light">
<p class="eyebrow">System architecture</p>
<h2>Webcam to light in one loop</h2>
<svg aria-label="Architecture: webcam frames go to body_tracker.py in VS Code (OpenCV and MediaPipe Pose). It sends 33 body points and a 64 by 36 silhouette mask as JSON over UDP port 6000 to the LED Wall component in Grasshopper. Sliders, toggles and Rhino curves also feed the component. It draws the LED wall in the Rhino viewport and outputs points and colours." width="1664" height="560" viewBox="0 0 1664 560">
<style>
.b{fill:#E7E4DE;stroke:#0E0F14;stroke-width:2}
.k{fill:#0E0F14}
.t{font-family:'Space Grotesk',Arial,sans-serif;font-size:30px;font-weight:600;fill:#0E0F14}
.s{font-family:Inter,Arial,sans-serif;font-size:22px;fill:#4A4E5C}
.tw{font-family:'Space Grotesk',Arial,sans-serif;font-size:30px;font-weight:600;fill:#F4F2EE}
.sw{font-family:Inter,Arial,sans-serif;font-size:22px;fill:#B9BCC8}
.a{stroke:#0E0F14;stroke-width:3;fill:none;marker-end:url(#ar)}
.l{font-family:Inter,Arial,sans-serif;font-size:20px;fill:#A23BB0;font-weight:600}
</style>
<defs><marker id="ar" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#0E0F14"/></marker></defs>
<rect class="b" x="0" y="40" width="300" height="160" rx="14"/>
<text class="t" x="30" y="105">Webcam</text>
<text class="s" x="30" y="145">laptop camera</text>
<rect class="b" x="420" y="40" width="440" height="160" rx="14"/>
<text class="t" x="450" y="95">body_tracker.py</text>
<text class="s" x="450" y="135">VS Code · Python 3.14</text>
<text class="s" x="450" y="170">OpenCV + MediaPipe Pose</text>
<path class="a" d="M300,120 L414,120"/>
<text class="l" x="318" y="105">frames</text>
<rect class="k" x="420" y="320" width="760" height="220" rx="14"/>
<text class="tw" x="450" y="378">LED Wall component · Grasshopper</text>
<text class="sw" x="450" y="420">Python 3 Script, SDK mode</text>
<text class="sw" x="450" y="458">grid · body · lighting · trail · particles</text>
<text class="sw" x="450" y="496">draws itself, re-runs every 20 ms</text>
<path class="a" d="M640,200 L640,314"/>
<text class="l" x="660" y="250">UDP 127.0.0.1:6000</text>
<text class="l" x="660" y="278">33 points + 64×36 mask, ~30/s</text>
<rect class="b" x="0" y="350" width="300" height="160" rx="14"/>
<text class="t" x="30" y="410">Sliders</text>
<text class="s" x="30" y="450">toggles, Rhino curves</text>
<path class="a" d="M300,430 L414,430"/>
<rect class="b" x="1300" y="320" width="364" height="220" rx="14"/>
<text class="t" x="1330" y="380">Rhino viewport</text>
<text class="s" x="1330" y="420">LED wall preview</text>
<text class="s" x="1330" y="455">+ points, colours</text>
<text class="s" x="1330" y="490">(for baking)</text>
<path class="a" d="M1180,430 L1294,430"/>
</svg>
<aside>Two programs on the same laptop: the tracker in VS Code and Grasshopper in Rhino. They talk through a local network port, so either side can be swapped later (for example a depth camera, or a real LED controller).</aside>
</section>
```

#### `presentation/slides_source/slides/cover.html`

```html
<section id="cover" class="cover" data-transition="fade">
<div class="left">
<p class="eyebrow">IAAC Computational Design · Hackathon 2026</p>
<div>
<h1>LED Wall <span class="accent-m">Simulator</span></h1>
<p class="sub" style="margin-top:32px">A Rhino + Grasshopper tool to design interactive LED walls that react to a moving body.</p>
</div>
<p class="small">Kazuko Nakao &amp; Samiha Abeda · Wednesday 9 December 2026</p>
</div>
<img class="hero" src="/_blob/f491a5ded26b310b2ab7c61b0a5326de" alt="LED wall in Rhino: a dancing figure lit in cyan with white sparkles on a black LED grid">
<aside>Introduce the team and the idea: inspired by a dancer whose silhouette lights up an LED wall and scatters into particles.</aside>
</section>
```

#### `presentation/slides_source/slides/end.html`

```html
<section id="end" class="statement">
<h1>Thank you</h1>
<p>Code and documentation: github.com/iaac-maai/Computational_Hackathon_Team_Samiha_Kazuko</p>
<p class="small" style="color:#0E0F14">Built with Rhino 8, Grasshopper, Python, MediaPipe and OpenCV.</p>
<aside>Offer a live demo: step in front of the webcam.</aside>
</section>
```

#### `presentation/slides_source/slides/limits.html`

```html
<section id="limits" class="light">
<p class="eyebrow">Limits of the tool</p>
<h2>What it does not do (yet)</h2>
<div class="cols compact">
<div>
<div class="card"><h3>Look, not hardware</h3><p>No LED driver, wiring, power or real brightness. It shows the visual effect only.</p></div>
<div class="card"><h3>Speed</h3><p>Plain Python: about 4,000–6,000 LEDs at 15–20 fps. Very dense walls slow down.</p></div>
<div class="card"><h3>Flat wall</h3><p>One flat, rectangular wall. No curved or irregular LED surfaces.</p></div>
</div>
<div>
<div class="card"><h3>2D body</h3><p>The body is flattened onto the wall; distance to the wall is ignored.</p></div>
<div class="card"><h3>Blocky outline</h3><p>The webcam silhouette is 64 × 36 cells, stretched to the wall’s shape.</p></div>
<div class="card"><h3>One person, good light</h3><p>MediaPipe tracks one body and needs the full body in a well-lit room.</p></div>
</div>
</div>
<aside>Be honest about these in the Q&amp;A: the tool is a design and communication aid, not an engineering tool.</aside>
</section>
```

#### `presentation/slides_source/slides/next.html`

```html
<section id="next">
<p class="eyebrow">Next steps</p>
<h2>Where it could go</h2>
<div class="cards" style="margin-top:auto">
<div class="card rise"><h3>Any surface</h3><p>Map LEDs onto curved or folded Rhino surfaces.</p></div>
<div class="card rise d1"><h3>Real LEDs</h3><p>Export colour frames (CSV, DMX, Art-Net) to drive a real controller.</p></div>
<div class="card rise d2"><h3>More people</h3><p>Several bodies, one colour each; a depth camera for distance effects.</p></div>
<div class="card rise d3"><h3>Record</h3><p>A button that saves camera and wall side by side as a video.</p></div>
</div>
<aside>Pick one or two of these to mention, depending on time.</aside>
</section>
```

#### `presentation/slides_source/slides/objectives.html`

```html
<section id="objectives" class="light">
<p class="eyebrow">Objectives and goals</p>
<h2>Test an interactive LED wall before you build it</h2>
<p style="width:1400px">Reactive LED installations are usually prototyped in hardware or game engines. Designers working in Rhino have no quick way to see how a wall will read at a given size, density and colour.</p>
<div class="cards" style="margin-top:auto">
<div class="card rise"><p class="num">01</p><h3>Size the wall</h3><p>Set width, height and LED spacing, and see the real LED count.</p></div>
<div class="card rise d1"><p class="num">02</p><h3>See a body on it</h3><p>Silhouette, glow, fading trail and sparkles, live in the viewport.</p></div>
<div class="card rise d2"><p class="num">03</p><h3>Tune the effect</h3><p>Colour, glow, sparkle and trail with sliders, in real time.</p></div>
<div class="card rise d3"><p class="num">04</p><h3>Try it with a person</h3><p>A normal webcam turns your own movement into light.</p></div>
</div>
<aside>Main goal: a simple design tool, not a finished installation. Users: architecture and interaction design students, exhibition and stage designers.</aside>
</section>
```

#### `presentation/slides_source/slides/parameters.html`

```html
<section id="parameters" class="light">
<p class="eyebrow">The tool’s controls</p>
<h2>Sliders a designer can read</h2>
<table>
<tr><th>Input</th><th>What it changes</th><th>Default</th></tr>
<tr><td><b>width · height</b></td><td>Wall size in metres</td><td>6 × 3.5</td></tr>
<tr><td><b>spacing</b></td><td>Distance between LEDs: smaller is denser and slower</td><td>0.06</td></tr>
<tr><td><b>hue</b></td><td>LED colour around the colour wheel</td><td>0.55 (cyan)</td></tr>
<tr><td><b>glow</b></td><td>Soft halo around the body</td><td>0.15</td></tr>
<tr><td><b>sparkle</b></td><td>Particles born on the outline each frame</td><td>25</td></tr>
<tr><td><b>trail</b></td><td>How long LEDs keep glowing after the body passes</td><td>0.7</td></tr>
<tr><td><b>run · webcam</b></td><td>Pause the animation · listen to the camera</td><td>on · off</td></tr>
</table>
<aside>When paused, the component outputs every LED point and colour, so a frame can be baked into Rhino for drawings.</aside>
</section>
```

#### `presentation/slides_source/slides/sources.html`

```html
<section id="sources">
<p class="eyebrow">How it is used</p>
<h2>Three ways to move the light</h2>
<div class="cards" style="margin-top:auto">
<div class="card rise"><h3 class="accent-c">Built-in dancer</h3><p>A stick figure that walks and dances across the wall. Works with no setup, good for tuning the look.</p></div>
<div class="card rise d1"><h3 class="accent-c">Your Rhino curves</h3><p>Draw any shape in the Front view and move it with the Gumball. The LEDs follow the curves.</p></div>
<div class="card rise d2"><h3 class="accent-m">You, through a webcam</h3><p>A Python script tracks your body with MediaPipe and streams it to Grasshopper about 30 times a second.</p></div>
</div>
<p class="small">Priority: webcam &gt; your curves &gt; built-in dancer.</p>
<aside>Demo order for the live presentation: dancer first, then a curve, then the webcam.</aside>
</section>
```

#### `presentation/slides_source/slides/video.html`

```html
<section id="video">
<p class="eyebrow">The tool in use</p>
<h2>Demo video</h2>
<div class="videobox">
<h3 class="accent-c">[Video goes here]</h3>
<p>Dancer mode, slider changes, then live webcam mode.<br>File: media/led_wall_demo.mp4</p>
</div>
<aside>Placeholder: replace with the recorded demo video before Wednesday.</aside>
</section>
```

### 2.5 Helper scripts (used once to make the demo video)

#### `tools/make_video.py`

```python
"""Turn captured Rhino frames into an MP4 with captions."""
import glob
import sys

import cv2
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(src + "/f_*.png"))
first = cv2.imread(files[0])
# find the black LED panel (very dark pixels) to crop around it
dark = (first.max(axis=2) < 25).astype(np.uint8)
ys, xs = np.nonzero(dark)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
pad = 24
x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
x1, y1 = min(first.shape[1], x1 + pad), min(first.shape[0], y1 + pad)

W, H = 1920, 1080
BG = (20, 15, 14)  # BGR of #0E0F14
fps = 15
out = cv2.VideoWriter(dst, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))


def caption(img, i):
    if i < 110:
        text = "Built-in dancer lights up the LED wall"
    elif i < 180:
        text = "hue slider: changing the LED colour"
    elif i < 240:
        text = "spacing slider: coarser LED grid"
    else:
        text = "sparkle slider: more particles"
    cv2.putText(img, "LED Wall Simulator  |  Rhino 8 + Grasshopper", (60, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 1.1, (238, 242, 244), 2, cv2.LINE_AA)
    cv2.putText(img, text, (60, H - 50), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (230, 200, 69), 2, cv2.LINE_AA)


for i, f in enumerate(files):
    img = cv2.imread(f)[y0:y1, x0:x1]
    # grey viewport background -> deck dark
    grey = (np.abs(img.astype(int) - img[0, 0].astype(int)).sum(axis=2) < 12)
    img[grey] = BG
    h, w = img.shape[:2]
    s = min((W - 120) / w, (H - 240) / h)
    img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_NEAREST)
    canvas = np.full((H, W, 3), BG, np.uint8)
    oy, ox = (H - img.shape[0]) // 2, (W - img.shape[1]) // 2
    canvas[oy:oy + img.shape[0], ox:ox + img.shape[1]] = img
    caption(canvas, i)
    out.write(canvas)
    if i == 60:
        cv2.imwrite(dst.replace(".mp4", "_still.png"), canvas)
out.release()
print("frames", len(files), "seconds", round(len(files) / fps, 1))
```

#### `tools/shrink_video.py`

```python
import cv2, sys
cap = cv2.VideoCapture(sys.argv[1]); out = cv2.VideoWriter(sys.argv[2], cv2.VideoWriter_fourcc(*"mp4v"), 15, (1280, 720))
while True:
    ok, f = cap.read()
    if not ok: break
    out.write(cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA))
out.release()
```


---

## 3. Key decisions and why

| # | Decision | Why |
|---|---|---|
| 1 | **Keep the LED wall topic** instead of switching to an easier one. | The worry was 2 days isn't enough. Splitting the work into a core step and a stretch step made it fit. |
| 2 | **Core first:** an LED grid in Grasshopper with an animated "dancer". **Webcam second.** | Live body tracking was the risky part. The core alone is already a working design tool to present. |
| 3 | **Python 3 Script component in Grasshopper (Rhino 8)**, in "SDK mode", drawing its own preview. | One component holds all the logic. It can draw coloured LEDs on a black panel and re-run itself every 20 ms for animation, with no plug-ins. |
| 4 | **The wall stands in the X–Z plane** and is viewed in Rhino's Front view. | A real LED wall is vertical, and the Front view looks straight at it. |
| 5 | **Speed tricks:** only LEDs near the body are tested, only lit LEDs are recoloured, and outputs are filled only when paused. | Plain Python is slow. This keeps about 4,000–6,000 LEDs running at 15–20 frames per second. |
| 6 | **Three body sources:** built-in dancer, your own Rhino curves, or the webcam. Priority: webcam > curves > dancer. | The dancer needs no setup. Curves let a designer test their own shapes. The webcam is the "wow" moment for the presentation. |
| 7 | **Webcam script runs separately in VS Code** and talks to Grasshopper over a local network connection (UDP port 6000). | MediaPipe can't run inside Rhino's Python. Keeping them separate also means either side can be swapped later (depth camera, real LED controller). |
| 8 | **MediaPipe Pose Landmarker (Tasks API) with a silhouette mask**, sending 33 body points + a 64×36 silhouette. | The mask gives a real outline like the reference video, not just a stick figure. 64×36 is small enough to send 30 times a second. |
| 9 | **Python 3.14 in a private `.venv`** in the project folder. | The Python 3.12 entry on the PC is broken, and MediaPipe 1.3 works on 3.14. A private environment doesn't touch anything else on the PC. |
| 10 | **Camera window opens on top** of Rhino and VS Code. | On the first run the window opened hidden behind Rhino and couldn't be found. |
| 11 | **Demo video recorded frame by frame from the Rhino viewport** at 1280×720, in small batches. | A screen recorder needs someone at the PC. Large captures froze Rhino, so frames were made smaller. |
| 12 | **Drafts first** for presentation, docs, repo and video. | Have every deliverable in place early, then improve. |
| 13 | **Pushed to GitHub on 7 Dec**, merging GitHub's first commit (the MIT license) instead of overwriting it. | Keeps the license and the full local history. Nothing on GitHub was overwritten. |
| 14 | **GitHub is now frozen.** Experiments go in the private copy `261206_hackathon_draft-v1`, which has no GitHub link. | The team already uses the shared repo. Without a link, nothing can be uploaded from the copy by accident. |
| 15 | **`.venv`, Rhino backups, temp files and `CLAUDE_draft.md` are not uploaded.** | `.venv` is large and rebuilds from `requirements.txt`; the others aren't part of the project. |

---

## 4. Open questions and next steps

**To do before Wednesday 9 Dec**
- [ ] Add the team and the tool to the **course spreadsheet**.
- [ ] Put the demo video on the **video slide** of the presentation (it's a placeholder now), or play it from `media/led_wall_demo.mp4`.
- [ ] Optional: record a second video in **webcam mode** with one of you in front of the camera (Win + Alt + R records the screen).
- [ ] Check the presentation text and download it as PowerPoint or PDF.
- [ ] Test the live demo on the laptop you will present with: Rhino, Grasshopper, VS Code, camera, room light.

**Open questions**
- Will Samiha work in the shared GitHub repo, and how will changes be merged back from your private copy?
- Should `CLAUDE_draft.md` (notes for future Claude sessions) become `CLAUDE.md`? It's waiting for your OK.
- Is your name written right? The slides and docs say "Kazuko Nakao", taken from your Git settings.
- Should the GitHub repo stay public or private until the presentation?

**Ideas for after the hackathon** (also on the "Next steps" slide)
- Map LEDs onto curved or folded Rhino surfaces.
- Export colour frames (CSV, DMX, Art-Net) to drive real LEDs.
- Several people at once, one colour each; a depth camera for distance effects.
- A record button that saves the camera view and the wall side by side as a video.

---

## 5. Uploaded files in this project

**In the project library**

| File | Size | Added | What it is |
|---|---|---|---|
| `LED_Wall.gh` | 10 KB | 6 Dec, 18:50 UTC | First version of the Grasshopper file (no webcam toggle yet) |
| `README.md` | 3 KB | 6 Dec, 18:50 UTC | First version of the short user guide |
| `screenshot_demo.png` | 42 KB | 6 Dec, 18:50 UTC | Still of the LED wall with the dancer |
| `LED_Wall-20261206T190540-4a0a.gh` | 12 KB | 6 Dec, 19:05 UTC | Grasshopper file with the webcam toggle |
| `README-20261206T190540-0bc1.md` | 5 KB | 6 Dec, 19:05 UTC | User guide with the webcam section |
| `body_tracker.py` | 6 KB | 6 Dec, 19:05 UTC | Webcam script, first version (before the camera-window-on-top fix; the full latest version is in section 2) |
| `DOCUMENTATION.md` | 10 KB | 6 Dec, 20:15 UTC | Full documentation |
| `led_wall_demo_720p.mp4` | 11.5 MB | 6 Dec, 20:15 UTC | Demo video, smaller copy (the full-size one is in `media/`) |
| `PROJECT_COLLECTION.md` | – | 7 Dec | This document |

**Shared in the chats** (attachments, not in the library)
- 3 screenshots of the reference LED-dancer video, plus its Pinterest link.
- A screenshot of the GitHub "create repository" page.
