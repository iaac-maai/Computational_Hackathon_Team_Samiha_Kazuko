"""Lux Map Simulator - LIVE LED SHOW (high quality).

Stand in front of the webcam: your body becomes a glowing white silhouette on a
dark LED wall, colourful silk streams fly off the parts of you that move, the
wall twinkles with stars and a blue line glows along the floor.

It does two things at once:
  1. Shows the LED wall full screen (for the projector / presentation).
  2. Sends the same LED picture to Grasshopper (UDP 127.0.0.1:6000), so the
     3D street facade in Rhino shows exactly the same show and the Lux Map
     measures the light reaching the neighbours.

Run (from the repo folder):
  .venv\\Scripts\\python.exe led_wall\\webcam\\led_show.py
  .venv\\Scripts\\python.exe led_wall\\webcam\\led_show.py --fake     (no camera: a dancing figure)

Keys in the show window:
  F  full screen on/off      D  LED dots / smooth picture
  C  small camera picture    1-9  colour (hue)        Q or Esc  quit
"""
import argparse
import base64
import json
import math
import socket
import time
from pathlib import Path

import cv2
import numpy as np

HOST, PORT = "127.0.0.1", 6000
MODEL = Path(__file__).parent / "models" / "pose_landmarker_lite.task"

CW, CH = 480, 270            # effect canvas (the "world" the show is drawn in)
LW, LH = 160, 90             # LEDs in the show window
GW, GH = 96, 54              # LEDs sent to Grasshopper (keep small: Python in GH is slow)
MASK_W, MASK_H = 64, 36      # old silhouette message (kept for older components)
DISPLAY = (1600, 900)        # show window size before full screen
MAX_PARTICLES = 30000
WIN = "Lux Map - LED show"

# limbs that throw silk streams: (landmark, weight)
EMITTERS = [(15, 1.0), (16, 1.0), (13, 0.5), (14, 0.5), (27, 0.8), (28, 0.8),
            (25, 0.4), (26, 0.4), (0, 0.4), (11, 0.3), (12, 0.3), (23, 0.3), (24, 0.3)]


PALETTE = np.array([0.93, 0.78, 0.52, 0.07, 0.86, 0.58], np.float32)   # pink purple cyan orange ...


def palette_hue(x, shift, rnd):
    """Silk colour: bands of the palette across the wall, slowly moving."""
    k = (np.asarray(x) / CW * 3.0 + shift + rnd.normal(0, 0.25, np.shape(x))).astype(np.int32) % len(PALETTE)
    return PALETTE[k] + rnd.normal(0, 0.02, np.shape(x))


def hsv_to_rgb(h, s, v):
    """Vectorised HSV (0..1 arrays) -> RGB float arrays."""
    h = np.mod(h, 1.0) * 6.0
    i = np.floor(h).astype(np.int32) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return r, g, b


class Show:
    def __init__(self, seed=3):
        rnd = np.random.default_rng(seed)
        self.rnd = rnd
        self.base_hue = 0.0          # keys 1-9 rotate all colours
        self.t = 0.0
        self.prev_mask = None
        self.prev_pts = None
        n = MAX_PARTICLES
        self.p = np.zeros((0, 6), np.float32)      # x, y, vx, vy, life, hue
        self.silk = np.zeros((CH, CW, 3), np.float32)   # particle trails
        self.halo_hist = np.zeros((CH, CW), np.float32)
        # starfield on the LED grid
        ns = int(LW * LH * 0.05)
        self.star_i = rnd.integers(0, LW * LH, ns)
        self.star_h = rnd.random(ns).astype(np.float32)
        self.star_ph = rnd.uniform(0, 6.3, ns).astype(np.float32)
        self.star_rate = rnd.uniform(0.8, 3.5, ns).astype(np.float32)
        yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
        self.xx, self.yy = xx, yy
        # LED dot (for the display)
        self.dot_cache = {}

    # ------------------------------------------------------------- particles
    def _emit(self, x, y, vx, vy, n, spread):
        if n <= 0:
            return
        r = self.rnd
        ang = r.uniform(0, 2 * np.pi, n)
        rad = r.uniform(0, spread, n)
        k = r.uniform(0.25, 0.7, n)
        px = x + np.cos(ang) * rad
        py = y + np.sin(ang) * rad
        nvx = vx * k + r.normal(0, 18, n)
        nvy = vy * k + r.normal(0, 18, n)
        hue = palette_hue(px, self.t * 0.15, r) + self.base_hue
        life = r.uniform(0.7, 1.0, n)
        new = np.stack([px, py, nvx, nvy, life, hue], 1).astype(np.float32)
        self.p = np.concatenate([self.p, new])[-MAX_PARTICLES:]

    def _step_particles(self, dt):
        p = self.p
        if len(p) == 0:
            return
        t = self.t
        x, y = p[:, 0], p[:, 1]
        # swirling flow field -> silky curls
        fx = np.sin(y / CH * 6.0 + t * 0.7) + 0.5 * np.sin(y / CH * 13.0 - t * 1.3 + x / CW * 3)
        fy = np.cos(x / CW * 6.0 - t * 0.6) + 0.5 * np.cos(x / CW * 11.0 + t * 1.1 - y / CH * 2)
        drag = math.exp(-1.3 * dt)
        p[:, 2] = p[:, 2] * drag + fx * 60.0 * dt
        p[:, 3] = p[:, 3] * drag + (fy * 60.0 + 12.0) * dt
        p[:, 0] += p[:, 2] * dt
        p[:, 1] += p[:, 3] * dt
        p[:, 4] -= dt / 2.6
        keep = (p[:, 4] > 0) & (p[:, 0] >= 0) & (p[:, 0] < CW - 1) & (p[:, 1] >= 0) & (p[:, 1] < CH - 1)
        self.p = p[keep]

    def _splat(self):
        p = self.p
        buf = np.zeros((CH, CW, 3), np.float32)
        if len(p):
            life = p[:, 4]
            r, g, b = hsv_to_rgb(p[:, 5], np.full_like(life, 0.9), life * 0.4)
            ix = p[:, 0].astype(np.int32)
            iy = p[:, 1].astype(np.int32)
            for c, v in enumerate((b, g, r)):          # BGR for OpenCV
                np.add.at(buf[:, :, c], (iy, ix), v)
        return buf

    # ----------------------------------------------------------------- frame
    def frame(self, mask, pts, dt):
        """mask: float (CH, CW) 0..1 silhouette.  pts: list of (x, y, vis) 0..1 or None.
        Returns the LED grid (LH, LW, 3) float BGR 0..1."""
        self.t += dt
        t = self.t

        # --- emission from moving limbs (landmark velocities)
        if pts and self.prev_pts and len(pts) == len(self.prev_pts) and dt > 1e-4:
            for idx, w in EMITTERS:
                a, b = pts[idx], self.prev_pts[idx]
                if a[2] < 0.5 or b[2] < 0.5:
                    continue
                x, y = a[0] * CW, a[1] * CH
                vx, vy = (a[0] - b[0]) * CW / dt, (a[1] - b[1]) * CH / dt
                sp = math.hypot(vx, vy)
                if 25 < sp < 6000:
                    self._emit(x, y, vx, vy, int(w * min(sp, 1500) * 0.07), 5)
        self.prev_pts = pts

        # --- emission where the silhouette moves (new/left pixels at the outline)
        if self.prev_mask is not None:
            diff = np.abs(mask - self.prev_mask)
            ys, xs = np.nonzero(diff > 0.35)
            if len(xs):
                n = min(len(xs), 50)
                sel = self.rnd.integers(0, len(xs), n)
                gx = cv2.Sobel(mask, cv2.CV_32F, 1, 0, ksize=5)
                gy = cv2.Sobel(mask, cv2.CV_32F, 0, 1, ksize=5)
                X, Y = xs[sel], ys[sel]
                nx_, ny_ = -gx[Y, X], -gy[Y, X]
                ln = np.hypot(nx_, ny_) + 1e-6
                vx, vy = nx_ / ln * 70, ny_ / ln * 70
                hue = palette_hue(X, self.t * 0.15, self.rnd) + self.base_hue
                new = np.stack([X + 0.5, Y + 0.5, vx + self.rnd.normal(0, 15, n), vy + self.rnd.normal(0, 15, n),
                                self.rnd.uniform(0.5, 0.9, n), hue], 1).astype(np.float32)
                self.p = np.concatenate([self.p, new])[-MAX_PARTICLES:]
        # a soft shimmer all around the outline, even when still
        edge = cv2.morphologyEx((mask > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
        ys, xs = np.nonzero(edge)
        if len(xs):
            n = 25
            sel = self.rnd.integers(0, len(xs), n)
            self._emit_points(xs[sel], ys[sel], 25)
        self.prev_mask = mask

        self._step_particles(dt)

        # --- silk: particles leave fading trails
        self.silk *= 0.88
        self.silk += self._splat()
        silk = cv2.GaussianBlur(self.silk, (0, 0), 0.7)

        # --- body: white core + rainbow halo with a short afterglow
        m_soft = cv2.GaussianBlur(mask, (0, 0), 1.5)
        self.halo_hist = np.maximum(self.halo_hist * 0.82, mask)
        halo = cv2.GaussianBlur(self.halo_hist, (0, 0), 6) * 0.7
        hh = self.base_hue + 0.78 + 0.12 * self.xx / CW - 0.1 * self.yy / CH + 0.06 * math.sin(t * 0.5)
        hr, hg, hb = hsv_to_rgb(hh, np.full_like(hh, 0.85), np.ones_like(hh))
        core = np.clip(m_soft * 1.15, 0, 1) ** 1.5
        img = np.empty((CH, CW, 3), np.float32)
        img[:, :, 0] = halo * hb * 0.8 + core * 1.0
        img[:, :, 1] = halo * hg * 0.8 + core * 0.97
        img[:, :, 2] = halo * hr * 0.8 + core * 0.95
        img += silk

        # --- to the LED grid
        led = cv2.resize(img, (LW, LH), interpolation=cv2.INTER_AREA)
        # stars twinkle on single LEDs
        tw = 0.3 * (0.15 + 0.85 * (0.5 + 0.5 * np.sin(t * self.star_rate + self.star_ph)) ** 4)
        sr, sg, sb = hsv_to_rgb(self.star_h, np.full_like(tw, 0.45), tw)
        flat = led.reshape(-1, 3)
        np.add.at(flat[:, 0], self.star_i, sb)
        np.add.at(flat[:, 1], self.star_i, sg)
        np.add.at(flat[:, 2], self.star_i, sr)
        # blue glow line along the floor
        xs = np.arange(LW, dtype=np.float32)
        wave = 0.75 + 0.25 * np.sin(t * 1.6 + xs * 0.12)
        fr, fg, fb = hsv_to_rgb(np.float32(0.6), np.float32(0.85), np.float32(1.0))
        for k, lvl in enumerate((0.9, 0.45, 0.18)):
            row = LH - 1 - k
            led[row, :, 0] += fb * lvl * wave
            led[row, :, 1] += fg * lvl * wave
            led[row, :, 2] += fr * lvl * wave
        # soft tone map (keeps colours, no hard clipping)
        led = 1.0 - np.exp(-led * 1.6)
        return led

    def _emit_points(self, xs, ys, speed):
        n = len(xs)
        ang = self.rnd.uniform(0, 2 * np.pi, n)
        hue = palette_hue(xs, self.t * 0.15, self.rnd) + self.base_hue
        new = np.stack([xs + 0.5, ys + 0.5, np.cos(ang) * speed, np.sin(ang) * speed,
                        self.rnd.uniform(0.3, 0.6, n), hue], 1).astype(np.float32)
        self.p = np.concatenate([self.p, new])[-MAX_PARTICLES:]

    # --------------------------------------------------------------- display
    def render(self, led, size, dots=True):
        W, H = size
        if not dots:
            big = cv2.resize(led, (W, H), interpolation=cv2.INTER_CUBIC)
        else:
            cell = max(2, min(W // LW, H // LH))
            key = cell
            if key not in self.dot_cache:
                c = (np.arange(cell) + 0.5 - cell / 2) / (cell / 2)
                d = np.sqrt(c[None, :] ** 2 + c[:, None] ** 2)
                self.dot_cache[key] = np.clip(1.25 - d * 1.15, 0, 1).astype(np.float32) ** 1.5
            dot = self.dot_cache[key]
            big = np.repeat(np.repeat(led, cell, 0), cell, 1) * np.tile(dot, (LH, LW))[:, :, None]
            big += 0.025                                  # unlit LEDs are faintly visible
            big = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)
        bloom = cv2.GaussianBlur(cv2.resize(led, (W // 4, H // 4)), (0, 0), 3)
        big = big + 0.6 * cv2.resize(bloom, (W, H))
        return (np.clip(big, 0, 1) * 255).astype(np.uint8)


# ------------------------------------------------------------------ sending
def send(sock, pts, mask, led):
    small = cv2.resize(mask, (MASK_W, MASK_H), interpolation=cv2.INTER_AREA)
    mask_str = "".join("1" if v > 0.5 else "0" for v in small.flatten())
    g = cv2.resize(led, (GW, GH), interpolation=cv2.INTER_AREA)
    g = (np.clip(g[::-1, :, ::-1], 0, 1) * 255).astype(np.uint8)   # bottom row first, RGB
    msg = {"pts": pts or [], "mask": {"w": MASK_W, "h": MASK_H, "data": mask_str},
           "led": {"w": GW, "h": GH, "rgb": base64.b64encode(g.tobytes()).decode("ascii")},
           "t": time.time()}
    try:
        sock.sendto(json.dumps(msg, separators=(",", ":")).encode("utf-8"), (HOST, PORT))
    except OSError:
        pass


# ------------------------------------------------------------- fake dancer
def fake_body(t):
    """A dancing stick figure: returns (mask CH x CW float, 33 landmarks)."""
    cx = 0.5 + 0.18 * math.sin(t * 0.6)
    hip = (cx, 0.62 + 0.02 * math.sin(t * 3.0))
    sh = (cx + 0.01 * math.sin(t * 1.5), 0.36 + 0.02 * math.sin(t * 3.0))
    P = {}
    P[0] = (sh[0], sh[1] - 0.12)
    P[11], P[12] = (sh[0] + 0.07, sh[1]), (sh[0] - 0.07, sh[1])
    P[23], P[24] = (hip[0] + 0.05, hip[1]), (hip[0] - 0.05, hip[1])
    for side, s in ((1, 11), (-1, 12)):
        a1 = -1.2 * side + 1.3 * math.sin(t * 2.2 + side)
        a2 = a1 + 0.8 * math.sin(t * 3.1 + side * 2)
        e = (P[s][0] + side * 0.13 * math.cos(a1), P[s][1] + 0.13 * math.sin(a1) * side * -1)
        w = (e[0] + side * 0.12 * math.cos(a2), e[1] - 0.12 * math.sin(a2) * side)
        P[13 if side == 1 else 14], P[15 if side == 1 else 16] = e, w
    for side, h in ((1, 23), (-1, 24)):
        k = 0.35 * math.sin(t * 2.2 + (0 if side == 1 else math.pi))
        kn = (P[h][0] + side * 0.03 + 0.08 * math.sin(k), P[h][1] + 0.16)
        an = (kn[0] + 0.05 * math.sin(k * 2), kn[1] + 0.17)
        P[25 if side == 1 else 26], P[27 if side == 1 else 28] = kn, an
    canvas = np.zeros((CH, CW), np.uint8)

    def pt(q):
        return int(q[0] * CW), int(q[1] * CH)
    for a, b, th in [(11, 12, 18), (11, 23, 18), (12, 24, 18), (23, 24, 18), (11, 13, 11), (13, 15, 9),
                     (12, 14, 11), (14, 16, 9), (23, 25, 13), (25, 27, 11), (24, 26, 13), (26, 28, 11)]:
        cv2.line(canvas, pt(P[a]), pt(P[b]), 255, th)
    cv2.fillPoly(canvas, [np.array([pt(P[11]), pt(P[12]), pt(P[24]), pt(P[23])])], 255)
    cv2.circle(canvas, pt(P[0]), 17, 255, -1)
    mask = cv2.GaussianBlur(canvas, (0, 0), 1.0).astype(np.float32) / 255
    pts = [[round(P[i][0], 4), round(P[i][1], 4), 1.0] if i in P else [cx, 0.5, 0.0] for i in range(33)]
    return mask, pts


# -------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--camera", type=int, default=0, help="webcam number (0 = built-in)")
    ap.add_argument("--fake", action="store_true", help="a dancing figure, no camera needed")
    ap.add_argument("--no-send", action="store_true", help="do not send to Grasshopper")
    ap.add_argument("--save", help="(testing) save frames as PNG into this folder, no window")
    ap.add_argument("--frames", type=int, default=150, help="(testing) frames to save")
    args = ap.parse_args()

    sock = None if args.no_send else socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    show = Show()

    cap = landmarker = mp = None
    if not args.fake:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        if not MODEL.exists():
            raise SystemExit("Model file missing: %s" % MODEL)
        landmarker = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL)),
            running_mode=vision.RunningMode.VIDEO, num_poses=1, output_segmentation_masks=True))
        cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)          # always the newest picture (no lag)
        if not cap.isOpened():
            raise SystemExit("Could not open webcam %d. Is another app (Teams, Zoom, body_tracker) using it?" % args.camera)

    if args.save:
        Path(args.save).mkdir(parents=True, exist_ok=True)
    else:
        cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WIN, *DISPLAY)

    dots, cam_pip, full = True, False, False
    t0 = last = time.time()
    frames, fps_t, fps = 0, time.time(), 0.0
    smooth_mask = np.zeros((CH, CW), np.float32)
    n = 0
    print("LED show running. Keys: F full screen, D dots, C camera, 1-9 colour, Q quit.")
    while True:
        cam_small = None
        if args.fake:
            now = t0 + n / 30.0 if args.save else time.time()
            mask, pts = fake_body(now - t0)
        else:
            ok, frame = cap.read()
            if not ok:
                print("Camera frame not received, stopping.")
                break
            frame = cv2.flip(frame, 1)
            now = time.time()
            res = landmarker.detect_for_video(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)),
                int((now - t0) * 1000))
            pts, mask = None, np.zeros((CH, CW), np.float32)
            if res.pose_landmarks:
                pts = [[round(l.x, 4), round(l.y, 4), round(l.visibility or 0.0, 3)] for l in res.pose_landmarks[0]]
                if res.segmentation_masks:
                    m = res.segmentation_masks[0].numpy_view().squeeze()
                    mask = cv2.resize(m, (CW, CH), interpolation=cv2.INTER_AREA).astype(np.float32)
            cam_small = cv2.resize(frame, (320, 180))
        # steady the silhouette a little (less flicker)
        smooth_mask = smooth_mask * 0.15 + mask * 0.85
        dt = 1 / 30.0 if args.save else min(max(now - last, 1e-3), 0.1)
        last = now

        led = show.frame(smooth_mask, pts, dt)
        if sock is not None:
            send(sock, pts, smooth_mask, led)

        frames += 1
        if time.time() - fps_t > 1:
            fps = frames / (time.time() - fps_t)
            frames, fps_t = 0, time.time()

        if args.save:
            if n % 10 == 0:
                cv2.imwrite(str(Path(args.save) / ("show_%03d.png" % n)), show.render(led, (1280, 720), dots))
            n += 1
            if n >= args.frames:
                break
            continue

        try:
            _, _, ww, wh = cv2.getWindowImageRect(WIN)
        except cv2.error:
            ww, wh = DISPLAY
        if ww < 64 or wh < 36:
            ww, wh = DISPLAY
        out = show.render(led, (ww, wh), dots)
        if cam_pip and cam_small is not None:
            out[10:190, 10:330] = cam_small
        if not full:
            cv2.putText(out, "%.0f fps  F full screen  D dots  C camera  1-9 colour  Q quit" % fps,
                        (12, wh - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (120, 120, 120), 1)
        cv2.imshow(WIN, out)
        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), ord("Q"), 27):
            break
        if k in (ord("f"), ord("F")):
            full = not full
            cv2.setWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN if full else cv2.WINDOW_NORMAL)
        elif k in (ord("d"), ord("D")):
            dots = not dots
        elif k in (ord("c"), ord("C")):
            cam_pip = not cam_pip
        elif ord("1") <= k <= ord("9"):
            show.base_hue = (k - ord("1")) / 9.0
        if cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1:
            break

    if cap is not None:
        cap.release()
    if landmarker is not None:
        landmarker.close()
    if not args.save:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
