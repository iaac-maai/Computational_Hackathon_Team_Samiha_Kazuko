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
