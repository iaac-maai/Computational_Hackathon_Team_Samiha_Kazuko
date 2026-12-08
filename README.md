# Computational_Hackathon_Team_Samiha_Kazuko_Daria

## Lux Map Simulator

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

Demo video: [media/led_wall_demo.mp4](media/led_wall_demo.mp4) (19 s, dancer mode + slider changes)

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
