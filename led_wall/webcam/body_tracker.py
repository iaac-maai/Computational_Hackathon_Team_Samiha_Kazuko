"""Webcam body tracker -> Grasshopper LED wall.

Reads your webcam, finds the bodies in it with MediaPipe Pose (up to 2 people by
default, see --people), and sends them to Grasshopper on this computer over UDP
(127.0.0.1, port 6000), ~30 times a second.

What is sent (one small JSON message per frame):
  people  one list of 33 body landmarks [x, y, visibility] per person, x and y
          from 0 to 1 (x = 0 left edge of the picture, y = 0 top)
  pts     the first person's landmarks (same as people[0], for older versions)
  mask    all silhouettes together as a grid of digits "0".."9" (w x h cells, row by
          row from the top): "0" = no body, "9" = surely body, the digits between
          are the soft edge, so Grasshopper can draw a smooth outline.
          ("levels": 9 says so; takes recorded before have only "0"/"1", levels 1.)

Run it from VS Code (Run > Run Without Debugging) or in a terminal:
  .venv\\Scripts\\python.exe led_wall\\webcam\\body_tracker.py
Press Q in the camera window to stop.

Record and replay your movement:
  In the camera window press R to start recording a "take", and R again to stop.
  Each take is saved in led_wall\\webcam\\recordings\\take_<date>_<time>.jsonl.
  Play the newest take back to the LED wall (no camera needed, loops until Ctrl+C):
    .venv\\Scripts\\python.exe led_wall\\webcam\\body_tracker.py --replay
  A specific take:   --replay led_wall\\webcam\\recordings\\take_20261208_101500.jsonl
  Play only once:    --replay --once

Test without a webcam:  add  --fake  to send made-up moving bodies.
More or fewer people:   add  --people 3  (1 to 4; more people = a bit slower).
"""
import argparse
import json
import math
import socket
import time
from pathlib import Path

HOST, PORT = "127.0.0.1", 6000
MASK_W, MASK_H = 160, 90         # silhouette grid sent to Grasshopper (was 64 x 36 before 8 Dec)
MASK_LEVELS = 9                  # mask digits 0..9 (soft edge); old takes use 0/1
MODEL = Path(__file__).parent / "models" / "pose_landmarker_lite.task"
WINDOW = "Body tracker -> Grasshopper"   # title of the camera window


RECORDINGS = Path(__file__).parent / "recordings"   # where recorded takes are saved


class Recorder:
    """Saves every message sent to Grasshopper into a take file (one JSON line per
    frame, with "dt" = seconds since the start of the take), so it can be replayed."""

    def __init__(self):
        self.file = None
        self.path = None
        self.t0 = 0.0
        self.frames = 0

    def start(self):
        RECORDINGS.mkdir(exist_ok=True)
        self.path = RECORDINGS / time.strftime("take_%Y%m%d_%H%M%S.jsonl")
        self.file = open(self.path, "w", encoding="utf-8")
        self.t0 = time.time()
        self.frames = 0
        print("RECORDING to %s ..." % self.path)

    def stop(self):
        if self.file is None:
            return
        self.file.close()
        self.file = None
        print("Recording saved: %s (%.1f s, %d frames)" % (self.path, time.time() - self.t0, self.frames))

    def seconds(self):
        return time.time() - self.t0 if self.file else 0.0

    def write(self, msg):
        if self.file is None:
            return
        line = dict(msg)
        line["dt"] = round(time.time() - self.t0, 3)
        self.file.write(json.dumps(line, separators=(",", ":")) + "\n")
        self.frames += 1


recorder = Recorder()


def send(sock, people, mask_str):
    msg = {"pts": people[0] if people else [], "people": people,
           "mask": {"w": MASK_W, "h": MASK_H, "levels": MASK_LEVELS, "data": mask_str},
           "t": time.time()}
    sock.sendto(json.dumps(msg, separators=(",", ":")).encode("utf-8"), (HOST, PORT))
    recorder.write(msg)


def latest_take():
    takes = sorted(RECORDINGS.glob("take_*.jsonl")) if RECORDINGS.exists() else []
    return takes[-1] if takes else None


def run_replay(sock, path, loop):
    """Plays a recorded take back to Grasshopper with its original timing, as if you
    were in front of the camera again. Loops until stopped (Ctrl+C) unless loop=False."""
    if path is None:
        path = latest_take()
        if path is None:
            raise SystemExit("No recordings yet in %s. Record a take first (press R in the camera window)."
                             % RECORDINGS)
    path = Path(path)
    if not path.exists():
        raise SystemExit("Recording not found: %s" % path)
    frames = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                frames.append(json.loads(line))
    if not frames:
        raise SystemExit("The recording is empty: %s" % path)
    length = frames[-1].get("dt", 0.0)
    print("REPLAYING %s (%.1f s, %d frames) to %s:%d. %s"
          % (path.name, length, len(frames), HOST, PORT,
             "Loops until you press Ctrl+C (or the stop button in VS Code)." if loop else "Plays once."))
    n = 0
    while True:
        n += 1
        if loop:
            print("  play %d" % n)
        start = time.time()
        for fr in frames:
            wait = start + fr.get("dt", 0.0) - time.time()
            if wait > 0:
                time.sleep(wait)
            msg = {"pts": fr.get("pts", []), "people": fr.get("people", []),
                   "mask": fr.get("mask", {"w": MASK_W, "h": MASK_H, "data": ""}), "t": time.time()}
            sock.sendto(json.dumps(msg, separators=(",", ":")).encode("utf-8"), (HOST, PORT))
        if not loop:
            break
        time.sleep(0.5)                              # a short pause before the take starts again


def run_fake(sock, n_people):
    """Sends fake bodies (moving discs + simple points) so you can test without a camera."""
    print("Sending %d FAKE bodies to %s:%d. Ctrl+C to stop." % (n_people, HOST, PORT))
    t0 = time.time()
    while True:
        t = time.time() - t0
        centres = [(0.5 + 0.3 * math.sin(t * 0.8 + k * 2.5), 0.5 + 0.1 * math.sin(t * 1.7 + k))
                   for k in range(n_people)]
        rows = []
        for j in range(MASK_H):
            row = []
            for i in range(MASK_W):
                inside = False
                for cx, cy in centres:
                    dx = (i + 0.5) / MASK_W - cx
                    dy = ((j + 0.5) / MASK_H - cy) * MASK_H / MASK_W
                    if dx * dx + dy * dy < 0.012:
                        inside = True
                        break
                row.append("9" if inside else "0")
            rows.append("".join(row))
        people = [[[cx, cy, 1.0]] * 33 for cx, cy in centres]
        send(sock, people, "".join(rows))
        time.sleep(1 / 30)


def run_camera(sock, cam_index, show, n_people):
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
        num_poses=n_people,                 # how many people can be tracked at once
        output_segmentation_masks=True,
    )
    landmarker = vision.PoseLandmarker.create_from_options(options)
    connections = [(c.start, c.end) for c in vision.PoseLandmarksConnections.POSE_LANDMARKS]

    cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise SystemExit("Could not open webcam %d. Is another app using it?" % cam_index)
    # ask for a wide HD picture: most webcams then show more of the room (wider view)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    print("Camera picture: %d x %d" % (cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    print("Tracking up to %d people. Sending to %s:%d." % (n_people, HOST, PORT))
    print("In the camera window: R = start/stop recording a take, F = full screen on/off, Q = stop.")
    print("Drag the window's corner to resize it.")
    if show:
        # a big window that can be resized (drag a corner) or made full screen (F)
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WINDOW, 1280, 720)
    full = False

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

        people, mask_str = [], empty_mask
        if result.pose_landmarks:
            for lms in result.pose_landmarks:
                people.append([[round(l.x, 4), round(l.y, 4), round(l.visibility or 0.0, 3)] for l in lms])
            if result.segmentation_masks:
                # one mask per person -> combine them (a cell is body if anyone is there)
                m = result.segmentation_masks[0].numpy_view().squeeze()
                for extra in result.segmentation_masks[1:]:
                    m = np.maximum(m, extra.numpy_view().squeeze())
                small = cv2.resize(m, (MASK_W, MASK_H), interpolation=cv2.INTER_AREA)
                mask_str = "".join(str(int(v * MASK_LEVELS + 0.5)) for v in np.clip(small, 0.0, 1.0).flatten())
                if show:
                    tint = np.zeros_like(frame)
                    tint[:, :, 0] = 255
                    sel = m > 0.5
                    frame[sel] = (0.5 * frame[sel] + 0.5 * tint[sel]).astype(frame.dtype)
            if show:
                h, w = frame.shape[:2]
                cut = False
                for lms in result.pose_landmarks:
                    for a, b in connections:
                        pa, pb = lms[a], lms[b]
                        cv2.line(frame, (int(pa.x * w), int(pa.y * h)), (int(pb.x * w), int(pb.y * h)),
                                 (255, 255, 0), 2)
                    # head (0) or both ankles (27, 28) not in the picture -> whole body not visible
                    ankles_out = all(lms[k].visibility < 0.5 or lms[k].y > 1.0 for k in (27, 28))
                    head_out = lms[0].visibility < 0.5 or lms[0].y < 0.0
                    cut = cut or ankles_out or head_out
                if cut:
                    cv2.putText(frame, "Step back: whole body not in view", (10, h - 20),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 200, 255), 2)
        send(sock, people, mask_str)

        frames += 1
        if time.time() - fps_t > 2:
            print("fps: %.1f  people: %d" % (frames / (time.time() - fps_t), len(people)))
            frames, fps_t = 0, time.time()
        if show:
            if recorder.file:
                label, colour = "R = stop recording   F = full screen   Q = quit", (255, 255, 255)
                # red dot + time while recording
                cv2.circle(frame, (frame.shape[1] - 170, 30), 10, (0, 0, 255), -1)
                cv2.putText(frame, "REC %4.1f s" % recorder.seconds(), (frame.shape[1] - 150, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            else:
                label, colour = "R = record   F = full screen   Q = quit", (255, 255, 255)
            cv2.putText(frame, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, colour, 2)
            cv2.imshow(WINDOW, frame)
            if frames == 1 and not getattr(run_camera, "_on_top", False):
                # bring the camera window in front of Rhino and VS Code
                cv2.setWindowProperty(WINDOW, cv2.WND_PROP_TOPMOST, 1)
                run_camera._on_top = True
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break
            if key in (ord("f"), ord("F")):
                full = not full
                cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN,
                                      cv2.WINDOW_FULLSCREEN if full else cv2.WINDOW_NORMAL)
            if key in (ord("r"), ord("R")):
                if recorder.file:
                    recorder.stop()
                else:
                    recorder.start()

    recorder.stop()                                   # a take still recording is saved on quit
    cap.release()
    landmarker.close()
    if show:
        cv2.destroyAllWindows()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--camera", type=int, default=0, help="webcam number (0 = built-in)")
    ap.add_argument("--fake", action="store_true", help="send fake moving bodies, no camera needed")
    ap.add_argument("--people", type=int, default=2, help="how many people to track at once (1-4, default 2)")
    ap.add_argument("--no-window", action="store_true", help="do not show the camera window")
    ap.add_argument("--record", action="store_true",
                    help="start recording a take right away (or press R in the camera window)")
    ap.add_argument("--replay", nargs="?", const="", metavar="FILE",
                    help="play a recorded take to Grasshopper instead of the camera "
                         "(no FILE = the newest take in webcam/recordings)")
    ap.add_argument("--once", action="store_true", help="with --replay: play the take once instead of looping")
    args = ap.parse_args()
    n_people = min(max(args.people, 1), 4)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if args.replay is not None:
            run_replay(sock, args.replay or None, not args.once)
            return
        if args.record:
            recorder.start()
        if args.fake:
            run_fake(sock, n_people)
        else:
            run_camera(sock, args.camera, not args.no_window, n_people)
    except KeyboardInterrupt:
        pass
    finally:
        recorder.stop()


if __name__ == "__main__":
    main()
