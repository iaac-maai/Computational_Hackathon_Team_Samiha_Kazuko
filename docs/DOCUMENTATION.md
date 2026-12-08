# Lux Map Simulator: documentation

*Mapping where every lux goes.*

A Rhino 8 + Grasshopper tool to design and test **interactive LED lighting**, such as
Barcelona's Christmas lights and LED facades, that reacts to a person's movement. You can drive it with a built-in dancer, with your own
curves drawn in Rhino, or live with your own body through a webcam.

> Draft for the IAAC Computational Design hackathon, December 2026.
> Team: Kazuko Nakao, Samiha Abeda.

---

## 1. Objectives and goals

**Problem.** Every Christmas, Barcelona's streets fill with LED lights, and more
shops and buildings add bright, moving LED facades. In dense neighbourhoods such as
the Eixample, Gràcia or the Gothic Quarter, streets are narrow, so balconies and
bedroom windows are only a few metres from the lights. These installations are
designed as a show, judged in 2D renders and videos, and usually prototyped in
hardware or game engines. Their impact on the surroundings (light entering
neighbours' homes, glare and flashing for people in the street, light pollution and
energy use) is checked late, by specialists, or only after they are switched on.
Architects and designers who work in Rhino have no quick way to test this while
they are still designing.

**In one sentence.** Festive and interactive LED lighting is designed for the show,
but where its light goes is checked too late; Lux Map Simulator lets designers see
it in Rhino before anything is installed.

**Goal.** A simple design tool inside Rhino/Grasshopper that lets a designer:

1. set the **wall size** and **LED spacing** and see the real LED count;
2. see how a **moving body** reads on that LED grid (silhouette, glow, trail, sparkles);
3. try **colour and effect settings** with sliders, in real time;
4. test it **with a real person** through a normal laptop webcam;
5. export the LED points and colours (for baking, drawings or a later hardware step);
6. *(in progress)* place the LEDs on a **3D street or facade** and see how much light
   reaches each **neighbouring window**, plus the power used.

**Users.** Architects and lighting / media-facade designers, city teams planning
festive lighting, interaction design students, exhibition and stage designers.

---

## 2. Quick start

| Step | Action |
|---|---|
| 1 | Open **Rhino 8**, type `Grasshopper`, press Enter. |
| 2 | Grasshopper: **File > Open Document…** > `led_wall/LED_Wall.gh`. |
| 3 | In Rhino, maximise the **Front** view (double-click its title). Type `ZE` if needed. |
| 4 | The dancer animates. Drag the sliders. `run = False` pauses. |
| 5 | Webcam: set **webcam = True**, then in VS Code run **Webcam -> LED wall** (see §5). |

---

## 3. Parameters

| Input | Type | Default | Meaning |
|---|---|---|---|
| `run` | toggle | True | Animate (True) or pause (False). Outputs are filled only when paused. |
| `speed` | 0–3 | 1 | Animation speed of the dancer, trail and particles. |
| `width` | 2–12 | 6 | Wall width in model units (m). |
| `height` | 1–6 | 3.5 | Wall height. |
| `spacing` | 0.03–0.3 | 0.06 | Distance between LEDs. Smaller = denser = slower. |
| `glow` | 0–1 | 0.15 | Width of the soft halo around the body. |
| `sparkle` | 0–100 | 25 | Particles born on the body outline per frame. |
| `hue` | 0–1 | 0.55 | LED colour on the colour wheel (0 red, 0.33 green, 0.55 cyan, 0.83 magenta). |
| `trail` | 0–0.99 | 0.7 | How much brightness an LED keeps each frame (trail length). |
| `body` | curves | – | Optional Rhino curves used as the body (drawn in the Front view). |
| `webcam` | toggle | False | Listen to the webcam script; your body replaces the dancer. |

| Output | Meaning |
|---|---|
| `info` | LED count, lit LEDs, particles, body source, webcam status. |
| `leds` | LED points (only while paused). |
| `colors` | One colour per LED, same order as `leds` (only while paused). |

**Body priority:** webcam (if on and data arrives) > your curves > built-in dancer.

---

## 4. System architecture

```
 ┌───────────────┐   frames    ┌──────────────────────────────┐
 │    Webcam     │ ──────────► │ body_tracker.py  (VS Code)   │
 └───────────────┘             │ Python 3.14, OpenCV,         │
                               │ MediaPipe Pose Landmarker    │
                               │ • 33 body landmarks          │
                               │ • segmentation mask → 64×36  │
                               └──────────────┬───────────────┘
                                              │ UDP 127.0.0.1:6000
                                              │ JSON, ~30 msg/s
 ┌──────────────────────────────────────────────▼───────────────┐
 │ Grasshopper (Rhino 8)                                         │
 │  sliders / toggles / curve param                              │
 │        │                                                      │
 │        ▼                                                      │
 │  "LED Wall" Python 3 Script component (SDK mode)              │
 │   1. LED grid (cached until size/spacing change)              │
 │   2. body source: webcam │ curves │ procedural dancer         │
 │   3. lighting: distance to body → inside / glow / off         │
 │   4. trail: brightness × trail each frame                     │
 │   5. particles: born on outline, fly out, gravity, fade       │
 │   6. draw: point clouds on a black panel (custom preview)     │
 │   7. ScheduleSolution(20 ms) → next frame                     │
 └───────────────┬───────────────────────────────────────────────┘
                 ▼
   Rhino viewport (Front view)  +  outputs (points, colours, info)
```

### Components

| Part | File | Role |
|---|---|---|
| Grasshopper definition | `led_wall/LED_Wall.gh` | Sliders, toggles, curve input, the LED Wall component, info panel. |
| LED Wall component | `led_wall/led_wall_component.py` | Same code as inside the component; readable/editable in VS Code. |
| Body tracker | `led_wall/webcam/body_tracker.py` | Webcam → MediaPipe → UDP. `--fake` sends a test body without a camera. |
| Pose model | `led_wall/webcam/models/pose_landmarker_lite.task` | Google MediaPipe "lite" pose model (~5.8 MB). |
| VS Code setup | `.vscode/launch.json` | Two run buttons: *Webcam -> LED wall*, *Fake body (no camera) -> LED wall*. |

### Message format (UDP, JSON)

```json
{
  "pts":  [[x, y, visibility], ... 33 items],
  "mask": {"w": 64, "h": 36, "data": "000…111…000"},
  "t":    1796583888.7
}
```

`x`, `y` are 0–1 in the (mirrored) camera picture, `y = 0` at the top.
The mask is row by row from the top, `"1"` = body.
In Grasshopper: `wall_x = x × width`, `wall_z = (1 − y) × height`.

### Algorithm per frame

1. **Grid**: `nx = width / spacing + 1`, `nz = height / spacing + 1` points in the XZ plane.
2. **Body**: a list of thick segments `(a, b, thickness)`:
   dancer = 15 limbs animated with sine waves; curves = polyline segments;
   webcam = 12 limbs between MediaPipe landmarks + head dot.
3. **Lighting**: for each segment, only LEDs inside its bounding box are tested.
   `d = distance(LED, segment) − thickness`; `d ≤ 0` → brightness 1,
   `d < glow` → `0.45 × (1 − d/glow)²`.
   Webcam: every LED whose mask cell is `1` gets brightness 1.
4. **Trail**: every lit LED keeps `brightness × trail`; below 0.03 it turns off.
5. **Particles**: `sparkle` new particles per frame on the body outline
   (mask edge cells or segment surfaces), random outward velocity, light gravity,
   life fades by 0.8/s; each particle lights the nearest LED white.
6. **Colour**: `off + (hue colour − off) × brightness + white × particle life`.
7. **Draw**: one cached point cloud for all LEDs (dark), one point cloud for lit LEDs.

---

## 5. Webcam mode (step by step)

1. Grasshopper: double-click the **webcam** toggle so it reads **True**.
   The info panel shows `webcam: waiting for body_tracker.py ...`.
2. VS Code: **File > Open Folder…** > `261206_hackathon`.
3. Click **Run and Debug** (triangle with a bug) on the left, pick
   **Webcam -> LED wall**, press the green ▶.
4. A camera window opens (on top) with your outline in blue.
   If you can't see it, click the Python icon in the taskbar or press **Alt + Tab**.
5. Step back so your whole body is in view. The wall shows your silhouette.
6. Stop: click the camera window, press **Q**. Set **webcam** back to False.

**Re-installing on another PC** (from the repo folder, PowerShell):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Then download `pose_landmarker_lite.task` from the Google MediaPipe Pose Landmarker
model page into `led_wall/webcam/models/`.

---

## 6. Limits

| Limit | Why / effect |
|---|---|
| **Look only, not hardware** | Simulates appearance; no LED driver, power, wiring or brightness in nits. |
| **Speed** | Pure Python in Grasshopper: ~4,000–6,000 LEDs at ~15–20 fps. Very small `spacing` gets slow. |
| **2D body** | The body is projected flat onto the wall; depth and distance to the wall are ignored. |
| **Low-res silhouette** | Webcam mask is 64 × 36 cells, so the outline is blocky on dense walls. |
| **Stretching** | The camera picture is stretched to the wall's proportions. |
| **One person** | MediaPipe is set to track one body. |
| **Lighting & camera** | Tracking needs a well-lit room, full body in frame, plain background helps. |
| **One listener** | Only one LED Wall component can listen on UDP port 6000 at a time. |
| **Flat, rectangular wall** | No curved or irregular LED surfaces yet. |
| **Outputs only when paused** | To keep animation fast, points/colours are output only when `run = False`. |

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| Wall not visible | Front view, `ZE`. Check the component isn't disabled (grey). |
| Info says `waiting for body_tracker.py` | The webcam script isn't running. Start it from VS Code. |
| `cannot open port 6000` | Another Grasshopper file is listening. Set its webcam toggle to False. |
| `Could not open webcam` | Close Teams/Zoom/Camera app, or try `--camera 1`. |
| Camera window hidden | Taskbar Python icon or Alt + Tab. |
| Very slow | Increase `spacing`, lower `sparkle`. |

---

## 8. Future work

- **Lux map (in progress):** map LEDs onto any Rhino surface (a Barcelona street,
  a curved facade) and estimate the light reaching each neighbouring window,
  frame by frame, with a green / yellow / red check against a limit and the power used.
- Several people, colour per person.
- Record button: camera + wall side by side to MP4.
- Export LED colour frames (CSV / DMX / Art-Net) to drive a real LED controller.
- Depth camera for real distance-to-wall effects.

---

## 9. Credits

- Pose tracking: Google **MediaPipe** Pose Landmarker (Apache 2.0).
- Camera access: **OpenCV**.
- Built with Rhino 8, Grasshopper (Python 3 Script component), VS Code.
