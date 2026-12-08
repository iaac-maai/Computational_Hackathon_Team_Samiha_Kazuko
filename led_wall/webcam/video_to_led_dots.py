"""The LED-dot version of our dance video (same engine as the live LED show, led_show.py):
glowing silhouette on an LED grid, silk, stars, blue floor line.

    .venv/Scripts/python.exe led_wall/webcam/video_to_led_dots.py IN.mp4 OUT.mp4 [--start 3 --end 16]
"""
import sys
import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np
import imageio_ffmpeg
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

sys.path.insert(0, str(Path(__file__).parent))
from led_show import Show, MODEL, CW, CH  # noqa: E402

W, H = 1280, 720


def to_16x9(frame):
    h, w = frame.shape[:2]
    tw = int(round(h * 16 / 9))
    if tw >= w:
        p = (tw - w) // 2
        return cv2.copyMakeBorder(frame, 0, 0, p, tw - w - p, cv2.BORDER_CONSTANT)
    th = int(round(w * 9 / 16))
    p = (th - h) // 2
    return cv2.copyMakeBorder(frame, p, th - h - p, 0, 0, cv2.BORDER_CONSTANT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--end", type=float, default=16.0)
    a = ap.parse_args()

    cap = cv2.VideoCapture(a.src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    lm = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO, num_poses=2, output_segmentation_masks=True,
        min_pose_detection_confidence=0.15, min_pose_presence_confidence=0.15, min_tracking_confidence=0.15))
    show = Show()
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(fps),
                           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27",
                           "-maxrate", "6M", "-bufsize", "12M", "-preset", "slow",
                           "-movflags", "+faststart", a.dst], stdin=subprocess.PIPE)
    smooth = np.zeros((CH, CW), np.float32)
    rng = np.random.default_rng(1)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    blue = (np.array([90, 20, 5], np.float32) * (0.35 + 0.65 * yy)
            + np.array([255, 120, 30], np.float32) * np.exp(-((yy - 0.93) / 0.012) ** 2))
    blue = np.broadcast_to(blue, (H, W, 3))
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok or n >= a.end * fps:
            break
        frame = to_16x9(frame)
        res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                                           data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), int(n * 1000 / fps))
        mask = np.zeros((CH, CW), np.float32)
        pts = None
        for m in res.segmentation_masks or []:
            mask = np.maximum(mask, cv2.resize(m.numpy_view().squeeze(), (CW, CH),
                                               interpolation=cv2.INTER_AREA).astype(np.float32))
        if res.pose_landmarks:
            pts = [[l.x, l.y, l.visibility or 0.0] for l in res.pose_landmarks[0]]
        # keep a person for a moment if the tracker loses them
        smooth = np.maximum(smooth * 0.15 + mask * 0.85, smooth * 0.88)
        led = show.frame(smooth, pts, 1.0 / fps)
        n += 1
        if n <= a.start * fps:
            continue
        out = show.render(led, (W, H), True).astype(np.float32)
        body = cv2.GaussianBlur(cv2.resize(smooth, (W, H)), (0, 0), 3)[..., None]
        spark = 0.55 + 0.45 * rng.random((H, W, 1), np.float32) ** 0.6
        out = out * (1 - body * (1 - spark))
        out += body * np.array([40, 10, 30], np.float32) * rng.random((H, W, 1), np.float32)
        out = np.clip(out + blue * (1 - out.max(axis=2, keepdims=True) / 255.0), 0, 255)
        ff.stdin.write(np.ascontiguousarray(out, np.uint8).tobytes())
        if n == int((a.start + 4) * fps):
            cv2.imwrite(str(Path(a.dst).with_suffix(".jpg")), out.astype(np.uint8))
    ff.stdin.close()
    ff.wait()
    print("wrote", a.dst)


if __name__ == "__main__":
    main()
