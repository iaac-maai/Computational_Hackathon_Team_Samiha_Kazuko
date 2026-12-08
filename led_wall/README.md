# Lux Map Simulator: LED Wall component (Rhino 8 + Grasshopper)

A Grasshopper tool that simulates an interactive LED wall. A moving body appears
as a shaded silhouette of white glitter (it looks 3D, lit from the upper left),
feathery violet and pink particle streams curl off the moving arms, and coloured
bubbles rise slowly over a dark wall, like a dancer in front of a reactive
"shadow particle" LED screen.

![demo](screenshot_demo.png)

## Files

| File | What it is |
|---|---|
| `LED_Wall.gh` | The Grasshopper file. Open this one. It also holds the **Lux Map** component (see `../lux_map/`). |
| `led_wall_component.py` | The Python code inside the "LED Wall" component (same code, easy to read in VS Code). |
| `screenshot_demo.png` | A still from the animation. |
| `webcam/body_tracker.py` | Webcam script (run from VS Code): finds your body and sends it to Grasshopper. |
| `webcam/models/pose_landmarker_lite.task` | The MediaPipe body model the script uses. |

## How to open it (step by step)

1. Open **Rhino 8**.
2. Type `Grasshopper` in the Rhino command line and press Enter.
3. In Grasshopper: **File > Open Document…** and pick `led_wall/LED_Wall.gh`.
4. In Rhino, click the **Front** viewport title and maximise it (double-click the title).
   The wall stands upright in the X–Z plane, so the Front view looks straight at it.
5. Type `ZE` (Zoom Extents) if you can't see the wall.
6. The dancer starts moving on its own. Set the **run** toggle to `False` to pause.

## The sliders

| Slider | What it does |
|---|---|
| `run` | `True` = animate, `False` = pause |
| `speed` | animation speed |
| `width`, `height` | wall size (model units) |
| `spacing` | distance between LEDs. Smaller = more LEDs = slower |
| `glow` | how far the glitter dust reaches around the body (m) |
| `sparkle` | how many stream particles are born each frame (more when you move fast) |
| `hue` | start colour of the streams (0 = red, 0.33 = green, 0.55 = cyan, 0.83 = violet) |
| `trail` | how long the body leaves an after-image |

## Use your own "body"

1. In Rhino's Front view, draw some curves (a stick figure, a circle, anything)
   inside the wall rectangle.
2. In Grasshopper, right-click **body curves (optional)** > **Set Multiple Curves**,
   select your curves, press Enter.
3. Move the curves with the Gumball: the LEDs follow them.
4. To go back to the built-in dancer: right-click the same parameter > **Clear values**.

## Live webcam: your body moves the wall

The script `webcam/body_tracker.py` watches you through the webcam (MediaPipe Pose),
and sends your outline and 33 body points to Grasshopper about 30 times a second.
It follows **two people at once** by default (for more, add `--people 3` or `4`).

1. In Grasshopper, set the **webcam** toggle to `True`.
   The info panel says `webcam: waiting for body_tracker.py ...`.
2. In VS Code: **File > Open Folder…** and pick the `261206_hackathon` folder.
3. Click the **Run and Debug** icon on the left (triangle with a bug), choose
   **Webcam -> LED wall** at the top, and press the green ▶ button.
4. A big camera window opens with your outline in blue. Press **F** to make it full
   screen (F again to go back), or drag a corner to resize it. Step back until the
   orange message "Step back: whole body not in view" disappears: then your whole
   body (head to feet) is in the picture. The LED wall in Rhino now shows your
   silhouette with sparkles. Good light helps: in a dark room many webcams slow
   down to about 1 picture per second (the terminal prints `fps: ...`).
5. To stop: click the camera window and press **Q**.
   Then set the **webcam** toggle back to `False` to get the dancer back.

No camera, or the camera is busy? Choose **Fake body (no camera) -> LED wall**
instead: it sends two moving discs, to check that the connection works.

### Record your movement and replay it

You can record a dance ("a take") once and play it back to the LED wall as often as
you like, without standing in front of the camera. Handy for filming the wall or for
the presentation.

1. Start **Webcam -> LED wall** as above.
2. Click the camera window and press **R**: a red dot and `REC` with the seconds appear
   in the top right corner. Dance.
3. Press **R** again to stop. The take is saved in `led_wall/webcam/recordings/` as
   `take_<date>_<time>.jsonl` (about 4 MB per minute). Record as many takes as you want;
   pressing **Q** while recording also saves the take.
4. To play it back: stop the tracker (**Q**), choose **Replay newest take -> LED wall**
   in Run and Debug and press ▶. The **webcam** toggle in Grasshopper must be `True`.
   The take loops until you press the red stop button in VS Code (or Ctrl+C in the
   terminal).

In a terminal (from the project folder):

```powershell
.\.venv\Scripts\python.exe led_wall\webcam\body_tracker.py --replay
```

Add `--once` to play it only once. To play an older take, give its file:

```powershell
.\.venv\Scripts\python.exe led_wall\webcam\body_tracker.py --replay led_wall\webcam\recordings\take_20261208_101500.jsonl
```

(Change the file name to one that is in your `recordings` folder.)

Setup (already done on this computer): a Python 3.14 environment in `.venv`
with `mediapipe` and `opencv-python`, and the model file in `webcam/models/`.
To recreate it on another computer:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install mediapipe opencv-python
```

and download `pose_landmarker_lite.task` from Google's MediaPipe model page into
`led_wall/webcam/models/`.

## How it works (architecture)

```
webcam ─► body_tracker.py (VS Code, Python 3.14 + MediaPipe Pose)
              │  UDP 127.0.0.1:6000, JSON: 33 points per person + 64x36 mask
              ▼
inputs (sliders, curves, webcam toggle)
        │
        ▼
LED Wall component (Python 3, SDK mode)
  1. LED grid: points every `spacing` on a W x H wall
  2. body: webcam silhouette + skeleton, or your curves, or the built-in ballet dancer
  3. each LED: distance to the body → inside = shaded white (3D tube shading), near = glitter dust
  4. trail: brightness fades a little each frame
  5. particles: born on moving limbs, curl and float up → violet/pink streams;
     plus rising bubbles that flash white before fading (sunlight on the sea),
     now and then 1-2 big glows that flash up on the blue band, then flicker
     while they sink and slowly fade away at the bottom,
     and a sparkling blue light band floating above the bottom, thicker and
     thinner in moving waves
  6. draws the LEDs as a coloured point cloud on a black panel
  7. asks Grasshopper to run again in 10 ms → animation
        │
        ▼
outputs: info text, LED points + colours (only when paused, for baking)
```

## Limits (for the presentation)

- It is a simulation of the look, not real LED hardware.
- Pure Python: about 6,000 LEDs run at roughly 20 frames per second. Very small
  `spacing` values will make it slow.
- The body is 2D (projected onto the wall). Depth is ignored.
- The webcam picture is stretched to the wall size, and the silhouette is only
  64 x 36 cells, so the outline is blocky. It tracks up to 2 people by default
  (`--people`, at most 4); more people make the tracker a little slower.
- Grasshopper and the tracker talk over a local UDP port (6000); only one LED Wall
  component can listen at a time.
