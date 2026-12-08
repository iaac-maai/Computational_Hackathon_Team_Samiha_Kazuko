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
| `glow` | 0–1 | 0.3 | How far (m) the sparse glitter dust reaches around the body. |
| `sparkle` | 0–100 | 45 | Stream particles born per frame (more when the body moves fast). |
| `hue` | 0–1 | 0.83 | Start colour of the streams on the colour wheel (0 red, 0.33 green, 0.55 cyan, 0.83 violet). Streams shift from this colour towards pink/red as they age. |
| `trail` | 0–0.99 | 0.55 | How much brightness a body LED keeps each frame (length of the after-image). |
| `body` | curves | – | Optional Rhino curves used as the body (drawn in the Front view). |
| `webcam` | toggle | False | Listen to the webcam script; your body replaces the dancer. |

| Output | Meaning |
|---|---|
| `info` | LED count, lit LEDs, particles, big glows on the wall, body source, webcam status, and the time of one frame in ms split into its parts (setup, body, particles, colours, drawing). |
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
                               │ • up to 2 people (--people)  │
                               │ • 33 body landmarks each     │
                               │ • joint mask → 64×36         │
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
 │   3. lighting: distance to body → shaded body / dust / off    │
 │   4. trail: brightness × trail each frame                     │
 │   5. particles: born on moving limbs, curl in a flow field    │
 │      + rising bubbles that flash, big glows that sink         │
 │      floating blue light band that swells like a wave         │
 │   6. draw: point clouds on a black panel (custom preview)     │
 │   7. share the frame: sc.sticky["luxmap_frame"]               │
 │   8. ScheduleSolution(10 ms) → next frame                     │
 └───────────────┬──────────────────────────────┬────────────────┘
                 ▼                              ▼
   Rhino viewport (Front view)     "Lux Map" Python 3 Script component
   + outputs (points, colours,      1. map the LED grid onto the facade
     info)                          2. light at each window (lux)
                                    3. windows green / yellow / red
                                    4. report panel + 3D street view
                                      ▲
                    street.3dm layers "LED Facade" and "Windows"
                    (Geometry Pipeline components)
```

### Components

| Part | File | Role |
|---|---|---|
| Grasshopper definition | `led_wall/LED_Wall.gh` | Sliders, toggles, curve input, the LED Wall component, info panel. |
| LED Wall component | `led_wall/led_wall_component.py` | Same code as inside the component; readable/editable in VS Code. |
| Body tracker | `led_wall/webcam/body_tracker.py` | Webcam (asks for 1280×720, the wider view) → MediaPipe → UDP. Tracks up to 2 people (`--people 1`–`4`). `--fake` sends test bodies without a camera. Camera window: resizable, **F** = full screen, **Q** = stop; an orange "Step back" message appears when a head or both feet are out of the picture. **R** = record a take: every message sent is also written to `led_wall/webcam/recordings/take_<date>_<time>.jsonl` (one JSON line per frame, plus `"dt"` = seconds since the start). `--replay [FILE]` sends a take (default: the newest) with its original timing, looping until Ctrl+C (`--once` = once); `--record` starts recording right away. |
| Pose model | `led_wall/webcam/models/pose_landmarker_lite.task` | Google MediaPipe "lite" pose model (~5.8 MB). |
| Lux Map component | `lux_map/lux_map_component.py` | Same code as inside the Lux Map component: LEDs on the 3D facade, light at each window. |
| Barcelona street | `lux_map/street.3dm` | Rhino model by Samiha: layer `LED Facade` (the LED surface) and layer `Windows` (28 neighbours' windows). |
| VS Code setup | `.vscode/launch.json` | Two run buttons: *Webcam -> LED wall*, *Fake body (no camera) -> LED wall*. |

### Message format (UDP, JSON)

```json
{
  "pts":    [[x, y, visibility], ... 33 items],
  "people": [[[x, y, visibility], ... 33 items], ...],
  "mask":   {"w": 64, "h": 36, "data": "000…111…000"},
  "t":      1796583888.7
}
```

`"people"` holds one list of 33 points per person in view (up to `--people`,
default 2, at most 4). `"pts"` is the first person, so older LED Wall versions
still work. The mask is all people's outlines together.

`x`, `y` are 0–1 in the (mirrored) camera picture, `y = 0` at the top.
The mask is row by row from the top, `"1"` = body.
In Grasshopper: `wall_x = x × width`, `wall_z = (1 − y) × height`.

### Algorithm per frame

1. **Grid**: `nx = width / spacing + 1`, `nz = height / spacing + 1` points in the XZ plane.
2. **Body**: a list of thick segments `(a, b, radius)`:
   dancer = a **ballet dancer**: an elongated, feminine human silhouette of 19 rounded
   limbs (hips, narrow waist, chest, shoulders, long neck, head with a hair bun, and per
   side upper arm, forearm, hand with long fingers, thigh, shin, pointed foot).
   She performs four phrases, one per `MOVE_TIME` (about 9 s), mirrored every round:
   *adagio* (port de bras: arms flow bras bas → first → en haut → second while she rises
   onto her toes), *développé* (the leg draws up to the knee and unfolds high to the side,
   opposite arm raised), *pirouette* (plié, two turns in retiré on the toes; the turn is
   shown by the silhouette narrowing when she faces sideways) and *grand jeté* (pas de
   bourrée on the toes with wing-like arms, then a split leap with a flat "hang" at the
   top). Each phrase is keyframes over u = 0..1 with ease-in/ease-out between them, and
   starts and ends standing in fifth with arms low, so phrases join seamlessly. Arms
   are placed by **2-bone IK** from a hand target in the torso frame, with the elbow
   always bending outwards (softly rounded ballet arms); between arm positions the hand
   moves on an arc around the shoulder (angle and distance are eased), so the arm stays
   long and sweeps instead of folding in. The hip height is computed
   from the legs (including the pointed foot), so she rises onto her toes (relevé)
   and lands correctly; `lift` floats her up in the leap. She travels from one end of
   the wall to the other and back (`WALK_TIME` per crossing, slowing down at the ends);
   if a hand or foot would leave the wall she is shifted back inside.
   Curves = polyline segments; webcam = 12 limbs between MediaPipe landmarks + head dot.
3. **Lighting (3D look)**: for each segment, only LEDs inside its bounding box are tested.
   `d = distance(LED, segment) − radius`. Inside the limb, the limb is treated as a round
   tube: the surface normal is `(offset/radius, √(1 − r²))` and the brightness is
   `SHADE_MIN + (1 − SHADE_MIN) × max(0, normal · LIGHT)` with the light from the upper left
   and front, so one side of each limb is bright white and the other side darker.
   The outermost LED row is anti-aliased (½ LED soft edge). Outside, up to `glow` metres
   away, a sparse **glitter dust** lights a few LEDs (density `DUST × (1 − d/glow)²`, the
   pattern slowly changes). Webcam: every LED whose mask cell is `1` is lit; each
   horizontal run of body LEDs is shaded like a round tube with the same light.
4. **Trail**: every lit body LED keeps `brightness × trail`; below 0.03 it turns off.
5. **Particles (feathery streams)**: white glitter dust drifts off the whole outline;
   many more coloured particles are born on the limbs that **move** (more the faster they
   move), take part of the limb's speed, float upwards (`RISE`) and curl in a slow swirling
   flow field. They live `PARTICLE_LIFE` = 1.6 s and shift colour by `STREAM_SHIFT` with age
   (violet → pink → red). Each particle has a **depth**: near ones are bigger (a "+" of 5 LEDs),
   brighter and move faster, far ones are small and dim (parallax). Particles paint into a
   streak buffer that fades by `STREAM_TRAIL` each frame; the strongest colour wins so dense
   streams stay coloured instead of adding up to white.
6. **Colour**: rising **bokeh bubbles** (7 % of the LEDs; white, light blue, blue, violet,
   orange, red; 50 % are a soft "+") float up at `BUBBLE_RISE`, twinkle and fade towards
   the top, then are born again near the floor. `GLINT_SHARE` = 45 % of them **flash** once
   on the way up (at 55–90 % of their path): for `GLINT_TIME` = 0.6 s they become a
   shimmering white star of 9 LEDs, like sunlight glinting on the sea, then fade on.
   + **big glows** on the blue band: now and then (`BLOOM_RATE` = 0.5 per second × speed,
   at most `MAX_BLOOMS` = 2 at once) a light **flashes** up on the band in about
   `BLOOM_FLASH` = 0.3 s into a big, white-hot glow (radius about `BLOOM_SIZE` = 9 % of
   the wall height, mostly warm orange halo). The flash calms down in about half a second;
   then the glow **flickers** like a flame (a fast shimmer plus short dips, `BLOOM_FLICKER`)
   while it sinks below the band at up to `BLOOM_FALL` and **slowly fades** as it gets
   lower (about 9 s at speed 0.6), until it disappears at the bottom of the wall.
   + blue **light band** floating above the bottom (centre at `BAND_Z` = 17 % of the wall
   height, so it does not read as a ground line): a bright core with a soft glow of
   about `FLOOR_HEIGHT` = 0.35 m. Its thickness changes along its length in travelling
   waves (`BAND_SWELL`; from about 0.3× to 2.3×), and the whole band waves up and down,
   brighter lamps every `LAMP_SPACING`, and white `SEA_GLINTS` sparkles that flash on
   single LEDs) + the stream streaks + the body (twinkling white
   glitter on the lit side, violet on the shadow side and in the after-image). These "look"
   numbers are constants at the top of `led_wall_component.py`.
7. **Draw**: one cached point cloud for all LEDs (dark), one point cloud for lit LEDs, built
   with a single `AddRange` call and reused colour objects (Python → .NET calls are slow;
   all colour maths is plain Python).
8. **Share**: the colour and brightness of every LED that is on goes into
   `sc.sticky["luxmap_frame"]` for the Lux Map component.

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

## 6. Lux Map: light at the neighbours' windows

**Lux Map Simulator** (*Mapping where every lux goes*). The LED animation is placed on a
building facade in a 3D **Barcelona street**, and the tool estimates how much light reaches
each **neighbour's window** across the street. Topic: Christmas lights in Barcelona's narrow
streets. Built by Samiha on 7 Dec 2026.

**How to open:** Rhino 8 → open `lux_map/street.3dm` first → `Grasshopper` → open
`led_wall/LED_Wall.gh`. Maximise the **Perspective** view, `ZE`.
Step-by-step guide and tests: [FOR_KAZUKO.md](FOR_KAZUKO.md).
The preview of the two Geometry Pipelines is turned off (since 7 Dec), so their red
Grasshopper preview does not cover the green / yellow / red windows.

| Input | Type | Default | Meaning |
|---|---|---|---|
| `run` | toggle | True | Follow the LED Wall animation (False = pause, outputs LED points and colours). |
| `facade` | Surface | – | Geometry Pipeline, layer `LED Facade`. Flat or curved. |
| `windows` | Brep list | – | Geometry Pipeline, layer `Windows`. |
| `cd` | 0.1–5 | 1.0 | Light of one LED at full brightness, candela (estimate). |
| `limit` | 1–20 | 10 | Allowed light at a window, lux (CIE 150 guidance for city centres before curfew). |
| `watt` | 0.05–1 | 0.2 | Power of one LED at full brightness, W. |
| `flip` | toggle | False | Swap the facade directions if the picture is sideways. |
| `reset` | button | – | Clear the peak values. |
| `distance` | 3–30 m | 10 | Street width: LED facade → nearest neighbour window (the model `street.3dm` is 10 m). Moves the 28 windows, and a see-through preview of the buildings across the street (layer `Buildings`), in the simulation only; `street.3dm` is not changed. Empty = as modelled. |

| Output | Meaning |
|---|---|
| `report` | 9-line summary: LEDs, street width, windows over the limit now / ever, brightest window, power. |
| `lux` | Light at each window now (lux, estimate). |
| `peak` | Highest light at each window since the last reset. |
| `leds`, `colors` | LED points on the facade and their colours (only while paused). |

**Method.**
1. LED `(ix, iz)` of the flat wall goes to the same relative place `(u, v)` on the facade
   surface, so it works on flat and curved facades. Each LED faces the windows.
2. For every lit LED and every window:
   `E += cd × brightness × cos(angle at LED) × cos(angle at window) / distance²`.
3. Window colour: **green** below 70 % of `limit`, **yellow** below `limit`, **red** above.
4. Power = sum of LED brightness × `watt`; energy shown for 5 hours at this level.
5. Street width: the windows are moved along the facade normal (turned toward the windows)
   until the nearest one is `distance` metres from the facade. Tested on 7 Dec 2026 with the
   ballet animation (`cd` 1, `limit` 10): 6 m → brightest window ~48 lux, 21–22 of 28 over the
   limit; 10 m → ~23–27 lux, 17–20 over; 20 m → ~7.5 lux, none over.

---

## 7. Limits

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
| **Flat, rectangular wall** | The LED Wall itself is flat; the Lux Map maps it onto any facade surface (flat or curved). |
| **Lux is an estimate** | Point-source model: no reflections, no blocking by other buildings, `cd` per LED is a guess. For early design only. |
| **Lux Map speed** | Every lit LED × every window each frame; many lit LEDs or windows slow it down. |
| **Outputs only when paused** | To keep animation fast, points/colours are output only when `run = False`. |

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Wall not visible | Front view, `ZE`. Check the component isn't disabled (grey). |
| Info says `waiting for body_tracker.py` | The webcam script isn't running. Start it from VS Code. |
| `cannot open port 6000` | Another Grasshopper file is listening. Set its webcam toggle to False. |
| `Could not open webcam` | Close Teams/Zoom/Camera app, or try `--camera 1`. |
| Camera window hidden | Taskbar Python icon or Alt + Tab. |
| Very slow | Check `spacing` first: half the spacing = 4× the LEDs (0.03 on an 8 m wall is ~29 000 LEDs, ~7 fps; 0.06 on 4.8 m is ~4 400 LEDs, ~13 fps). Lower `sparkle`. The `info` panel shows which part of a frame takes the time. The Lux Map component is the slowest part of the whole definition (~0.7–1 s per frame); disable it (right-click > Enable) while you only tune the look. |
| `unindent does not match any outer indentation level` after pasting code | Grasshopper reads the indent size from the **first indented line** of the script. Keep that line (and all indents) at 4 spaces. |

---

## 9. Future work

- Lux Map: reflections and blocking by other buildings (ray casting), real LED photometric data.
- Several people, colour per person.
- Record button: camera + wall side by side to MP4.
- Export LED colour frames (CSV / DMX / Art-Net) to drive a real LED controller.
- Depth camera for real distance-to-wall effects.

---

## 10. Credits

- Pose tracking: Google **MediaPipe** Pose Landmarker (Apache 2.0).
- Camera access: **OpenCV**.
- Built with Rhino 8, Grasshopper (Python 3 Script component), VS Code.
