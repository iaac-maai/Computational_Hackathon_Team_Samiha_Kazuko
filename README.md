# LED Wall Simulator

**Rhino 8 + Grasshopper tool to design interactive LED walls that react to a moving body**:
a built-in dancer, your own Rhino curves, or *you*, live through a webcam (MediaPipe).

![LED wall demo](media/screenshot_demo.png)

Demo video: [media/led_wall_demo.mp4](media/led_wall_demo.mp4) (19 s, dancer mode + slider changes)

## What it does

- Set the wall size and LED spacing, see the LED count.
- A moving body lights up the LEDs it covers, with glow, fading trail and white sparkles.
- Sliders for colour, glow, sparkle and trail, live in the viewport.
- Webcam mode: a small Python script finds your body and streams it to Grasshopper.

## Quick start

1. Rhino 8 → `Grasshopper` → open `led_wall/LED_Wall.gh`.
2. Maximise the **Front** view. The dancer animates; play with the sliders.
3. Webcam: set **webcam = True**, then run `led_wall/webcam/body_tracker.py`
   (VS Code: Run and Debug → *Webcam -> LED wall*).

Install for webcam mode (Windows, PowerShell):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Repository

```
led_wall/
  LED_Wall.gh                  Grasshopper definition
  led_wall_component.py        code of the LED Wall component
  README.md                    short user guide
  webcam/body_tracker.py       webcam → MediaPipe → UDP → Grasshopper
  webcam/models/               MediaPipe pose model
docs/DOCUMENTATION.md          full documentation (objectives, architecture, limits)
presentation/                  presentation draft
media/                         screenshots and demo video
.vscode/launch.json            VS Code run buttons
```

## Documentation

See [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md): objectives, parameters,
system architecture, message format, limits, troubleshooting and future work.

## Credits

IAAC Computational Design hackathon, December 2026. Team: Kazuko Nakao, Samiha Abeda.
Uses Google MediaPipe (Apache 2.0) and OpenCV.
