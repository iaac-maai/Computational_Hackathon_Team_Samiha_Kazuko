# Computational Design: Hackathon

## Lux Map Simulator

**Team:** Samiha Abeda Nur · Kazuko Nakao · Daria Basha

*Mapping where every lux goes.*

**Presentation:** [samihaabedanur.github.io/Computational_Hackathon_Team_Samiha_Kazuko/presentation/pitch/web/](https://samihaabedanur.github.io/Computational_Hackathon_Team_Samiha_Kazuko/presentation/pitch/web/#2)

Every Christmas, Barcelona's narrow streets fill with LED lights and LED facades
just a few metres from people's bedroom windows. They are designed as a show, in
2D renders; how much light reaches the neighbours, and how much energy it uses,
is checked late or not at all.

**Lux Map Simulator** is a Rhino 8 + Grasshopper tool to design interactive LED
lighting that reacts to a moving body (a built-in dancer, your own Rhino curves,
or *you*, live through a webcam with MediaPipe), so designers can test how it
looks, and where its light goes, before it is switched on.

![Lux Map: a recorded take on the LED facade of the 3D street](media/screenshot_demo.png)

## Video of the tool in use

[![Live LED show: two people in front of the webcam drive the LED wall](presentation/pitch/web/assets/video/our_demo.jpg)](presentation/pitch/web/assets/video/our_demo.mp4)

Click the picture to play. More videos:

| Video | What you see |
|---|---|
| [Live LED show](presentation/pitch/web/assets/video/our_demo.mp4) | two people in front of the webcam; their bodies become the light show |
| [LED wall close-up](presentation/pitch/web/assets/video/our_led.mp4) | the same show as single LED dots on the wall |
| [Lux Map on the street](presentation/pitch/web/assets/video/street_night.mp4) | the show on a Barcelona facade at night, windows coloured green / yellow / red |
| [Grasshopper demo](media/led_wall_demo.mp4) | the LED Wall in Rhino: dancer mode and slider changes (19 s) |

## Objectives and goals

**Problem.** Every Christmas, Barcelona's streets fill with LED lights and moving LED
facades. In dense neighbourhoods (Eixample, Gràcia, the Gothic Quarter) the streets are
narrow, so bedroom windows are only a few metres from the lights. These installations
are designed as a show and judged in 2D renders; their impact on the neighbours (light
entering homes, glare, light pollution, energy use) is checked late, by specialists, or
only after they are switched on. Designers working in Rhino have no quick way to test it
while they are still designing.

**Goal.** A simple design tool inside Rhino / Grasshopper that lets a designer:

1. set the **wall size** and **LED spacing** and see the real LED count;
2. see how a **moving body** reads on that LED grid (silhouette, glow, trail, sparkles);
3. try **colour and effect settings** with sliders, in real time;
4. test it **with real people** through a normal laptop webcam, and record and replay takes;
5. place the LEDs on a **3D street facade** and see how much light (lux) reaches each
   **neighbour's window**, against a limit (10 lux in the evening, 2 lux after curfew),
   plus the power used;
6. export the LED points and colours for baking, drawings or a later hardware step.

**Users.** Architects, lighting and media-facade designers, city teams planning festive
lighting, interaction design students, exhibition and stage designers.

## System architecture

```
 Webcam ──► body_tracker.py  (Python, OpenCV, MediaPipe)
            • pose landmarks + body segmentation, up to 4 people
            • 160 × 90 silhouette mask, ~30 messages/s
            • R = record a take (.jsonl), --replay = play it back
                    │
                    │  UDP 127.0.0.1:6000, JSON
                    ▼
 ┌─────────────────────────────────────────────────────────────┐
 │ Grasshopper (Rhino 8)                                        │
 │                                                              │
 │  sliders / toggles / curves                                  │
 │        │                                                     │
 │        ▼                                                     │
 │  LED Wall component (led_wall_component.py)                  │
 │   1. LED grid from wall size and spacing                     │
 │   2. body source: webcam │ Rhino curves │ built-in dancer    │
 │   3. brightness of each LED from the distance to the body    │
 │   4. trail, particles, bubbles, light band                   │
 │   5. draw the wall in the viewport                           │
 │   6. share the frame with the Lux Map                        │
 │        │                                                     │
 │        ▼                                                     │
 │  Lux Map component (lux_map_component.py)                    │
 │   1. map the LED grid onto the 3D facade (flat or curved)    │
 │   2. light at each window:                                   │
 │      E += cd × brightness × cosθ_LED × cosθ_window / d²      │
 │   3. windows green (< 70 % of limit) / yellow / red          │
 │   4. report: windows over the limit, brightest window, power │
 │        ▲                                                     │
 │  street.3dm layers "LED Facade" and "Windows"                │
 └─────────────────────────────────────────────────────────────┘

 led_show.py: high quality full screen show for the projector, sends the
 same picture to Grasshopper so the Lux Map measures what people see.
```

Full details (parameters, message format, algorithm per frame):
[docs/DOCUMENTATION.md](docs/DOCUMENTATION.md).

## Limits

| Limit | Why / effect |
|---|---|
| **Look only, not hardware** | Simulates appearance; no LED driver, wiring or real brightness in nits. |
| **Lux is an estimate** | Point-source model: no reflections, no blocking by other buildings, and the light of one LED (`cd`) is a guess. For early design only, not a certified lighting study. |
| **Speed** | Pure Python in Grasshopper: about 4,000–6,000 LEDs at 15–20 fps. Very small spacing, many lit LEDs or many windows slow it down. |
| **2D body** | The body is projected flat onto the wall; depth and distance to the wall are ignored. |
| **Stretching** | The camera picture is stretched to the wall's proportions. |
| **Lighting & camera** | Tracking needs a well-lit room and the full body in the picture; a plain background helps. |
| **One listener** | Only one LED Wall component can listen on UDP port 6000 at a time. |
| **Flat LED wall** | The LED Wall itself is a flat rectangle; the Lux Map maps it onto a facade surface. |
| **Outputs only when paused** | To keep the animation fast, LED points and colours are output only when `run = False`. |

## What it does

- **LED Wall:** set the wall size and LED spacing, see the LED count. A moving body
  becomes a glowing glitter silhouette with coloured particle streams, bubbles and a
  light band. Sliders for colour, glow, sparkle and trail, live in the viewport.
- **Three ways to move the light:** the built-in ballet dancer, your own Rhino curves,
  or your body through the webcam (`body_tracker.py`, MediaPipe Pose, smooth
  160 x 90 silhouette, up to 4 people).
- **Record and replay:** press **R** in the webcam window to record a dance ("take"),
  then replay it to the wall as often as you like, no camera needed.
- **Live LED show:** `led_show.py` draws a high quality show full screen for the
  projector and sends the same picture to Grasshopper.
- **Lux Map:** the animation goes onto a facade in a 3D Barcelona street, and the tool
  estimates the light (lux) at each neighbour's window: green = OK, yellow = close to
  the limit (10 lux), red = too bright. Plus LED power in W.

## Quick start

**Lux Map (the main demo)**

1. Rhino 8 → open `lux_map/street.3dm` **first**.
2. Type `Grasshopper` → open `led_wall/LED_Wall.gh`.
3. Type `NamedView` and double-click `neighbour` (or `street` / `bird`). The dancer
   moves on the facade; the windows are coloured; the yellow panel is the Lux Map report.

**Flat LED wall only:** open `led_wall/LED_Wall.gh` and maximise the **Front** view.

**Webcam, replay and live show** (VS Code: Run and Debug, Ctrl+Shift+D). In Grasshopper
set the LED Wall's **webcam** toggle to `True`, then pick one of:

| Run configuration | What it does |
|---|---|
| Webcam -> LED wall | your body moves the wall (press **R** to record, **Q** to quit) |
| Replay newest take -> LED wall | plays the newest recorded take in a loop |
| Fake body (no camera) -> LED wall | two moving discs, to test the connection |
| LED SHOW (webcam, high quality) -> screen + Rhino | full screen show for the projector + same picture in Rhino |
| LED SHOW (dancing figure, no camera) | the show with a built-in dancer |

Or double-click `LED_SHOW.bat` to start the show window alone (no Rhino).

Install for the Python scripts (Windows, PowerShell):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Repository

```
index.html                     redirects to the web presentation (GitHub Pages)
LED_SHOW.bat                   double-click: live LED show (webcam, full screen)
led_wall/
  LED_Wall.gh                  Grasshopper definition (LED Wall + Lux Map components)
  led_wall_component.py        code of the LED Wall component
  README.md                    user guide (sliders, webcam, recording, architecture)
  webcam/body_tracker.py       webcam → MediaPipe → UDP → Grasshopper; records/replays takes
  webcam/led_show.py           high quality live show (screen + Grasshopper)
  webcam/video_to_led_dots.py  turns a video into an LED dot video
  webcam/video_to_show.py      turns a video into an LED show video
  webcam/recordings/           recorded takes (.jsonl)
  webcam/models/               MediaPipe pose and segmentation models
lux_map/
  START_HERE.txt               short "open and play" guide
  street.3dm                   Barcelona street (layers "LED Facade" and "Windows")
  lux_map_component.py         code of the Lux Map component
  make_street.py               builds the street (run in Rhino ScriptEditor)
  style_street.py              materials, garlands, people, named views
  detail_street.py             balconies, shutters, cornices, shop windows
  capture_views.py             saves 1920 x 1080 pictures of the named views
docs/
  DOCUMENTATION.md             full documentation (objectives, architecture, limits)
  LIVE_SHOW.md                 how to run the live show
presentation/
  README.md                    how the presentation is built and opened
  pitch/web/                   the web presentation (open index.html)
  pitch/LuxMap_Pitch.pptx      PowerPoint version
  pitch/make_*.py              scripts that build the videos, PowerPoint and single HTML
  pitch/media/                 source pictures and videos for the presentation
media/                         screenshots, Lux Map tests and demo video
.vscode/launch.json            VS Code run buttons
```

## Documentation

- [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md): objectives, parameters, system
  architecture, message format, limits, troubleshooting and future work.
- [led_wall/README.md](led_wall/README.md): LED Wall user guide, webcam and recording.
- [docs/LIVE_SHOW.md](docs/LIVE_SHOW.md): the live show, keys and troubleshooting.
- [presentation/README.md](presentation/README.md): the pitch presentation.

## Team

- Samiha Abeda Nur
- Kazuko Nakao
- Daria Basha

## Credits

IAAC Computational Design hackathon, December 2026.
Uses Google MediaPipe (Apache 2.0), OpenCV and NumPy.
License: MIT (see [LICENSE](LICENSE)).
