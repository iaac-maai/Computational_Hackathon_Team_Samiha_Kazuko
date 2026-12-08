"""Turn a recorded video of two people into the LED-wall look of the reference video:
glittering white-pink bodies, rainbow silk thrown from hands and feet, deep blue starry wall,
glowing floor line.  Only the part where BOTH people are in the picture is kept.

    .venv/Scripts/python.exe led_wall/webcam/video_to_show.py IN.mp4 OUT.mp4
"""
import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np
import imageio_ffmpeg
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

MODEL = Path(__file__).parent / "models" / "pose_landmarker_lite.task"
W, H = 1280, 720            # output video
SCALE, FLOOR = .78, .9      # people size on the wall, floor line height (like the reference)
WARP = np.float32([[SCALE, 0, W * .5 * (1 - SCALE)], [0, SCALE, H * FLOOR - H * SCALE]])


def place(x, y):
    """video coords 0..1 -> wall pixels"""
    return W * .5 + (x - .5) * W * SCALE, H * FLOOR - (1 - y) * H * SCALE
MW, MH = 640, 360           # mask working size
HANDS_FEET = [15, 16, 27, 28, 13, 14, 0]
PAL = np.array([[255, 230, 0], [255, 0, 200], [180, 0, 255], [0, 140, 255],
                [255, 90, 40], [60, 255, 120], [0, 220, 255]], np.float32)  # BGR: cyan, magenta, pink, orange, lilac, aqua


def to_16x9(frame):
    h, w = frame.shape[:2]
    tw = int(round(h * 16 / 9))
    if tw >= w:
        p = (tw - w) // 2
        return cv2.copyMakeBorder(frame, 0, 0, p, tw - w - p, cv2.BORDER_CONSTANT)
    th = int(round(w * 9 / 16))
    p = (th - h) // 2
    return cv2.copyMakeBorder(frame, p, th - h - p, 0, 0, cv2.BORDER_CONSTANT)


# ---------------------------------------------------------------- pass 1: people outline + poses
SEG = Path(__file__).parent / "models" / "selfie_multiclass_256x256.tflite"


def track(src, t0, t1):
    """Outline of everyone (segmenter, never loses a person) + poses for the silk."""
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=str(SEG)), running_mode=vision.RunningMode.VIDEO,
        output_confidence_masks=True))
    lm = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO, num_poses=2,
        min_pose_detection_confidence=0.2, min_pose_presence_confidence=0.2, min_tracking_confidence=0.2))
    frames, n = [], 0
    keep = None                 # where the two of us were last frame
    boxes = np.zeros((MH, MW), np.float32)
    while True:
        ok, frame = cap.read()
        if not ok or n >= t1 * fps:
            break
        if n >= t0 * fps:
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(to_16x9(frame), cv2.COLOR_BGR2RGB))
            ts = int(n * 1000 / fps)
            cm = seg.segment_for_video(img, ts).confidence_masks
            m = sum(cm[c].numpy_view() for c in (1, 2, 3, 4))
            m = np.clip((m - .45) / .25, 0, 1)
            m = cv2.resize(m, (MW, MH), interpolation=cv2.INTER_AREA)
            res = lm.detect_for_video(img, ts)
            poses = [np.array([[l.x, l.y, l.visibility or 0.0] for l in pl], np.float32)
                     for pl in (res.pose_landmarks or [])]
            # keep only the shapes that are us (touch a pose point or where we were), drop chairs etc.
            k_, lab, st, _ = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8))
            seeds = np.zeros((MH, MW), np.uint8)
            for pts in poses:
                for j in (0, 11, 12, 23, 24):
                    if pts[j, 2] > .2:
                        cv2.circle(seeds, (int(pts[j, 0] * MW), int(pts[j, 1] * MH)), 6, 1, -1)
            if keep is not None:
                seeds |= cv2.erode(keep, np.ones((9, 9), np.uint8))
            ids = set(np.unique(lab[seeds > 0])) - {0}
            if not ids:          # first frame: the two biggest shapes
                ids = set((np.argsort(st[1:, 4])[::-1][:2] + 1).tolist())
            ids = {i for i in ids if st[i, 4] > MW * MH * .01}
            keep = np.isin(lab, list(ids)).astype(np.uint8)
            m = m * cv2.GaussianBlur(cv2.dilate(keep, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2)
            # and only inside a box around each body (from the pose), so a chair we touch is cut off
            if keep is not None and not boxes.any():      # first frame: boxes around our two shapes
                for i in ids:            # centred on the head, body width (so a chair we touch is left out)
                    x, y, w_, h_, _ = st[i]
                    top = np.nonzero(lab[y:y + max(1, h_ // 4)] == i)[1]
                    cx = int(top.mean()) if len(top) else x + w_ // 2
                    cv2.rectangle(boxes, (cx - int(MW * .11), y - 20), (cx + int(MW * .11), MH), 1.0, -1)
            if poses:
                nb = np.zeros((MH, MW), np.float32)
                for pts in poses:
                    v = pts[pts[:, 2] > .2]
                    if len(v) < 5:
                        continue
                    x0, x1 = int((v[:, 0].min() - .025) * MW), int((v[:, 0].max() + .025) * MW)
                    y0 = int((v[:, 1].min() - .12) * MH)
                    cv2.rectangle(nb, (x0, y0), (x1, MH), 1.0, -1)
                if nb.any():
                    boxes = np.maximum(nb, boxes * .985)     # remember a body that is missed for a moment
            m = m * np.clip(cv2.GaussianBlur(boxes, (0, 0), 10) * 1.3, 0, 1)
            frames.append((m, poses))
        n += 1
    return frames, fps


# ---------------------------------------------------------------- pass 2: render the show
class Silk:
    def __init__(self, rng):
        self.rng = rng
        self.p = np.zeros((0, 7), np.float32)   # x y vx vy life colour size
        self.trail = np.zeros((H, W, 3), np.float32)
        self.t = 0

    def emit(self, x, y, vx, vy, n, col):
        if n <= 0:
            return
        r = self.rng
        a = r.uniform(0, 6.283, n)
        rad = r.uniform(0, 14, n)
        sp = np.hypot(vx, vy)
        if sp > 380:
            vx, vy = vx / sp * 380, vy / sp * 380
        k = r.uniform(.3, .9, n)
        new = np.stack([x + np.cos(a) * rad, y + np.sin(a) * rad, vx * k + r.normal(0, 40, n),
                        vy * k + r.normal(0, 40, n), r.uniform(.6, 1, n),
                        np.full(n, col, np.float32) + r.integers(0, 2, n), r.uniform(.5, 1, n)], 1)
        self.p = np.concatenate([self.p, new.astype(np.float32)])[-60000:]

    def step(self, dt):
        self.t += dt
        p, t = self.p, self.t
        if len(p):
            x, y = p[:, 0], p[:, 1]
            fx = np.sin(y / H * 7 + t * .8) + .5 * np.sin(y / H * 15 - t * 1.4 + x / W * 4)
            fy = np.cos(x / W * 7 - t * .7) + .5 * np.cos(x / W * 13 + t * 1.2 - y / H * 3)
            p[:, 2] = p[:, 2] * .97 + fx * 220 * dt
            p[:, 3] = p[:, 3] * .97 + (fy * 220 - 20) * dt
            p[:, 0] += p[:, 2] * dt
            p[:, 1] += p[:, 3] * dt
            p[:, 4] -= dt / 4.0
            keep = (p[:, 4] > 0) & (p[:, 0] >= 1) & (p[:, 0] < W - 2) & (p[:, 1] >= 1) & (p[:, 1] < H - 2)
            self.p = p = p[keep]
        self.trail *= .9
        if len(p):
            col = PAL[p[:, 5].astype(np.int32) % len(PAL)] / 255.0 * (p[:, 4] * p[:, 6])[:, None] * .5
            ix, iy = p[:, 0].astype(np.int32), p[:, 1].astype(np.int32)
            for c in range(3):
                np.add.at(self.trail[:, :, c], (iy, ix), col[:, c])
        return self.trail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--start", type=float, default=3.0, help="seconds: both people in the picture from here")
    ap.add_argument("--end", type=float, default=16.0, help="... until here")
    a = ap.parse_args()

    frames, fps = track(a.src, a.start, a.end)
    s0, s1 = 0, len(frames)
    rng = np.random.default_rng(7)
    silk = Silk(rng)
    dt = 1.0 / fps

    # static wall: deep blue gradient, soft nebula, stars, floor line
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wall = np.zeros((H, W, 3), np.float32)
    wall[..., 0] = .20 + .22 * (yy / H)
    wall[..., 1] = .03 + .05 * (yy / H)
    wall[..., 2] = .02
    neb = cv2.resize(cv2.GaussianBlur(rng.random((H // 16, W // 16)).astype(np.float32), (0, 0), 2), (W, H))
    wall[..., 0] += neb * .15
    wall[..., 2] += neb * .08
    ns = 2500
    sx, sy = rng.integers(0, W, ns), rng.integers(0, H, ns)
    scol = PAL[rng.integers(0, len(PAL), ns)] / 255.0 * .5 + .5
    sph, srt = rng.uniform(0, 6.3, ns), rng.uniform(1, 4, ns)
    floor = np.exp(-((yy - H * .9) / 3.5) ** 2)[..., None] * np.array([1, .45, .12], np.float32)
    floor += np.exp(-((yy - H * .9) / 18) ** 2)[..., None] * np.array([.5, .18, .05], np.float32)
    sheen = .5 + .5 * np.sin(xx / 70 + yy / 110)
    tint = np.stack([.95 + .05 * sheen, .80 + .12 * (1 - sheen), .9 + .1 * sheen], -1)  # white with pink/lilac sheen

    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(fps),
                           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24",
                           "-maxrate", "8M", "-bufsize", "16M", "-preset", "slow",
                           "-movflags", "+faststart", a.dst], stdin=subprocess.PIPE)
    prev = []
    halo = np.zeros((H, W), np.float32)
    for i in range(s0, s1):
        m, poses = frames[i]
        body = cv2.warpAffine(cv2.resize(m, (W, H)), WARP, (W, H))
        # fade the cut-off bottom of the video into the floor line
        body *= np.clip((H * FLOOR + 6 - yy) / 40, 0, 1)
        for k, pts in enumerate(poses):
            hip = (pts[23, 0] + pts[24, 0]) / 2
            old = min(prev, key=lambda q: abs((q[23, 0] + q[24, 0]) / 2 - hip), default=None)
            if old is not None and abs((old[23, 0] + old[24, 0]) / 2 - hip) < .15:
                for j in HANDS_FEET:
                    if pts[j, 2] < .3:
                        continue
                    x, y = place(pts[j, 0], pts[j, 1])
                    vx, vy = (pts[j, 0] - old[j, 0]) * W * SCALE / dt, (pts[j, 1] - old[j, 1]) * H * SCALE / dt
                    sp = np.hypot(vx, vy)
                    if 40 < sp < 8000:
                        silk.emit(x, y, vx, vy, int(min(sp, 2500) * .2), int(rng.integers(0, len(PAL))))
        prev = poses
        if True:  # shimmer from the outline even when still
            edge = cv2.morphologyEx((cv2.resize(body, (W // 2, H // 2)) > .5).astype(np.uint8),
                                    cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
            ey, ex = np.nonzero(edge)
            if len(ex):
                for q in rng.integers(0, len(ex), 25):
                    silk.emit(ex[q] * 2, ey[q] * 2, rng.normal(0, 60), -60, 10, int(rng.integers(0, len(PAL))))
        trail = silk.step(dt)
        t = (i - s0) * dt

        img = wall.copy()
        tw = .5 + .5 * np.sin(t * srt + sph)
        img[sy, sx] += scol * (tw ** 3)[:, None] * .9
        img += floor * (.85 + .15 * np.sin(t * 2 + xx[..., None] / 90))
        img += cv2.GaussianBlur(trail, (0, 0), 1.0) * .8 + trail * 1.4

        # glitter body: dense white-pink sparkles inside the silhouette + soft halo
        body = cv2.GaussianBlur(body, (0, 0), 2)
        halo = np.maximum(halo * .8, body)
        img += cv2.GaussianBlur(halo, (0, 0), 14)[..., None] * np.array([.35, .12, .3], np.float32)
        g = rng.random((H, W), np.float32)
        spark = (g > .35).astype(np.float32) * (.6 + .6 * g ** 4) + .35
        core = (np.clip(body * 1.2, 0, 1) ** 1.3)[..., None]
        img = img * (1 - core) + core * spark[..., None] * tint

        # bloom + tone map
        small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        img += .55 * cv2.resize(cv2.GaussianBlur(np.maximum(small - .35, 0), (0, 0), 4), (W, H))
        out = (np.clip(1 - np.exp(-img * 1.5), 0, 1) * 255).astype(np.uint8)
        ff.stdin.write(out.tobytes())
        if i == (s0 + s1) // 2:
            cv2.imwrite(str(Path(a.dst).with_suffix(".jpg")), out)
    ff.stdin.close()
    ff.wait()
    print("wrote", a.dst)


if __name__ == "__main__":
    main()
