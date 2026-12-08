"""Turn the festival photos into short slow-motion 'camera move' videos and trim
the screen recordings, as web-friendly H.264 MP4 for the pitch deck.

Run:  .venv\\Scripts\\python.exe presentation\\pitch\\make_videos.py
"""
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

HERE = Path(__file__).parent
SRC, OUT = HERE / "media" / "src", HERE / "media" / "video"
W, H, FPS = 1280, 720, 30
FF = imageio_ffmpeg.get_ffmpeg_exe()

# photo -> (output name, seconds, zoom start, zoom end, pan x, pan y)  pan in -1..1
PHOTOS = {
    "13.jpg": ("concept_swirl", 7, 1.00, 1.18, 0.3, -0.2),
    "14.jpg": ("patchogue", 7, 1.15, 1.00, -0.2, 0.0),
    "15.jpg": ("lucerne_street", 7, 1.00, 1.15, 0.0, 0.1),
    "16.webp": ("lucerne_baslertor", 7, 1.05, 1.20, 0.0, 0.3),
    "17.jpg": ("copenhagen_house", 7, 1.15, 1.02, 0.2, 0.0),
    "18.jpg": ("copenhagen_greenhouse", 7, 1.00, 1.15, -0.1, 0.0),
}
# recording -> (output name, start s, length s, crop (x0, y0, x1, y1) as fractions)
CLIPS = {
    "Recording 2026-12-08 131846.mp4": ("clip_grid", 0.5, 10, (0.06, 0.0, 0.94, 1.0)),
    "Recording 2026-12-08 132053.mp4": ("clip_floral", 2, 12, (0.03, 0.0, 0.97, 0.92)),
    "Recording 2026-12-08 132148.mp4": ("clip_melbourne", 1, 12, (0.0, 0.06, 1.0, 0.94)),
}


def writer(path, w, h):
    return subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                             "-s", "%dx%d" % (w, h), "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-preset", "slow",
                             "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)


def cover(img, w, h):
    """Scale so the image covers w x h (crop the rest)."""
    s = max(w / img.shape[1], h / img.shape[0])
    return cv2.resize(img, (int(img.shape[1] * s + 0.5), int(img.shape[0] * s + 0.5)), interpolation=cv2.INTER_AREA), s


def ease(u):
    return u * u * (3 - 2 * u)


def photo_video(src, name, secs, z0, z1, px, py):
    img = cv2.imread(str(src))
    if img is None:                                       # webp via ffmpeg fallback
        tmp = OUT / "_tmp.png"
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(src), str(tmp)], check=True)
        img = cv2.imread(str(tmp))
        tmp.unlink()
    big, _ = cover(img, int(W * 1.3), int(H * 1.3))       # extra margin for zoom + pan
    bh, bw = big.shape[:2]
    p = writer(OUT / (name + ".mp4"), W, H)
    n = secs * FPS
    for i in range(n):
        u = ease(i / (n - 1))
        z = z0 + (z1 - z0) * u
        # visible window in 'big' pixels
        vw = bw / 1.3 / z * 1.0
        vh = vw * H / W
        if vh > bh / 1.0:
            vh = bh / 1.0
            vw = vh * W / H
        cx = bw / 2 + px * (bw - vw) / 2 * (u - 0.5) * 2
        cy = bh / 2 + py * (bh - vh) / 2 * (u - 0.5) * 2
        s = W / vw
        M = np.float32([[s, 0, -(cx - vw / 2) * s], [0, s, -(cy - vh / 2) * s]])
        frame = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if i == 0:
            cv2.imwrite(str(OUT / (name + ".jpg")), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()


def clip_video(src, name, start, length, crop):
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(start * fps))
    ok, fr = cap.read()
    h0, w0 = fr.shape[:2]
    x0, y0, x1, y1 = int(crop[0] * w0), int(crop[1] * h0), int(crop[2] * w0), int(crop[3] * h0)
    cw, ch = x1 - x0, y1 - y0
    ow = 720 if cw < ch else 1280
    oh = int(round(ow * ch / cw / 2)) * 2
    p = writer(OUT / (name + ".mp4"), ow, oh)
    for i in range(int(length * fps)):
        if i:
            ok, fr = cap.read()
            if not ok:
                break
        f = cv2.resize(fr[y0:y1, x0:x1], (ow, oh), interpolation=cv2.INTER_AREA)
        if i == 0:
            cv2.imwrite(str(OUT / (name + ".jpg")), f, [cv2.IMWRITE_JPEG_QUALITY, 85])
        p.stdin.write(f.tobytes())
    p.stdin.close()
    p.wait()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f, args in PHOTOS.items():
        photo_video(SRC / f, *args)
        print("photo video:", args[0])
    downloads = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads"
    for f, args in CLIPS.items():
        if (downloads / f).exists():
            clip_video(downloads / f, *args)
            print("clip:", args[0])


if __name__ == "__main__":
    main()
