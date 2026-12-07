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

        # HIGH QUALITY: led_show.py sends the finished LED picture -> just show it
        if cam is not None and cam.get("led"):
            return self._show_led_picture(cam["led"], W, H, st, now, run, source)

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

    # ------------------------------------------- picture from led_show.py
    def _show_led_picture(self, led, W, H, st, now, run, source):
        import base64
        gw, gh = int(led["w"]), int(led["h"])
        raw = base64.b64decode(led["rgb"])            # RGB bytes, bottom row first
        spx, spz = W / (gw - 1.0), H / (gh - 1.0)
        key = ("show", gw, gh, W, H)
        if st.get("show_key") != key:
            st["show_key"] = key
            st["show_pts"] = [rg.Point3d(ix * spx, 0, iz * spz) for iz in range(gh) for ix in range(gw)]
            oc = rg.PointCloud()
            oc.AddRange(st["show_pts"])
            st["show_off"] = oc
        pts = st["show_pts"]
        cols, bright = {}, {}
        lit = rg.PointCloud()
        for i in range(gw * gh):
            r, g, b = raw[3 * i], raw[3 * i + 1], raw[3 * i + 2]
            m = max(r, g, b)
            if m > 14:                                 # LED is on
                cols[i] = (r, g, b)
                bright[i] = m / 255.0
                lit.Add(pts[i], System.Drawing.Color.FromArgb(r, g, b))
        self.W, self.H = W, H
        self.off_cloud = st["show_off"]
        self.lit = lit
        self.box = rg.BoundingBox(rg.Point3d(-0.2, -0.2, -0.2), rg.Point3d(W + 0.2, 0.2, H + 0.2))
        self.dot = max(3, int(min(spx, spz) * 70))
        sc.sticky["luxmap_frame"] = {"nx": gw, "nz": gh, "W": W, "H": H,
                                     "cols": cols, "bright": bright, "t": now}
        info = "LEDs: %d x %d = %d | lit: %d | HIGH QUALITY picture from led_show.py | body: %s" % (
            gw, gh, gw * gh, len(cols), source)
        if run:
            comp = ghenv.Component
            doc = comp.OnPingDocument()
            if doc is not None:
                def _again(d):
                    comp.ExpireSolution(False)
                doc.ScheduleSolution(20, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_again))
            return info + " | pause (run = False) to output points", None, None
        off = System.Drawing.Color.FromArgb(18, 18, 22)
        out_cols = [off] * (gw * gh)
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