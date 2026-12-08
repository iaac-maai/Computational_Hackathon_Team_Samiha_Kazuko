# Lux Map Simulator

*Mapping where every lux goes.*

Every Christmas, Barcelona's narrow streets fill with LED lights and LED facades
just a few metres from people's bedroom windows. They are designed as a show, in
2D renders; how much light reaches the neighbours, and how much energy it uses,
is checked late or not at all.

**Lux Map Simulator** is a Rhino 8 + Grasshopper tool to design interactive LED
lighting that reacts to a moving body (a built-in dancer, your own Rhino curves,
or *you*, live through a webcam with MediaPipe), so designers can test how it
looks, and where its light goes, before it is switched on.

> **Status:** the LED Wall component (2D wall, body tracking, effects) works.
> Mapping the LEDs onto a 3D street and checking the light that reaches
> neighbouring windows is in progress.

![LED wall demo](media/screenshot_demo.png)

Demo video: [media/led_wall_demo.mp4](media/led_wall_demo.mp4) (19 s, dancer mode + slider changes)

## What it does

- Set the wall size and LED spacing, see the LED count.
- A moving body lights up the LEDs it covers, with glow, fading trail and white sparkles.
- Sliders for colour, glow, sparkle and trail, live in the viewport.
- Webcam mode: a small Python script finds your body and streams it to Grasshopper.
- **Lux Map Simulator** (*Mapping where every lux goes*): the animation goes onto a facade in a
  3D Barcelona street, and the tool estimates the light (lux) at each neighbour's window:
  green = OK, yellow = close to the limit (10 lux), red = too bright. Plus LED power in W.

## Quick start

1. Rhino 8 → `Grasshopper` → open `led_wall/LED_Wall.gh`.
2. Maximise the **Front** view. The dancer animates; play with the sliders.
3. Webcam: set **webcam = True**, then run `led_wall/webcam/body_tracker.py`
   (VS Code: Run and Debug → *Webcam -> LED wall*).
4. Lux Map: open `lux_map/street.3dm` in Rhino **first**, then `led_wall/LED_Wall.gh`.
   Maximise the **Perspective** view: the dancer is on the facade, the windows are coloured.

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
lux_map/
  street.3dm                   Barcelona street (layers "LED Facade" and "Windows")
  lux_map_component.py         code of the Lux Map component
docs/DOCUMENTATION.md          full documentation (objectives, architecture, limits)
docs/FOR_KAZUKO.md             Lux Map step-by-step guide and test list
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
