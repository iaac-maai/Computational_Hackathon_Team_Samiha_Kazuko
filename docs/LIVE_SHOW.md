# Live LED show: you in front of the webcam

The high quality show is drawn by a Python program (`led_wall/webcam/led_show.py`), not by
Grasshopper. Python in Grasshopper is too slow for thousands of LEDs and particles. The show program:

1. shows the LED wall **full screen** (put this on the projector), and
2. sends the same picture to Grasshopper, so the 3D street facade shows the same show and
   the **Lux Map** measures the light reaching the neighbours' windows.

## One time: update the two components in Grasshopper

1. Open `led_wall/LED_Wall.gh` in Rhino.
2. Double-click the **LED Wall** component. Select all, delete, and paste all of
   `led_wall/led_wall_component.py`. Click OK.
3. Do the same for the **Lux Map** component with `lux_map/lux_map_component.py`.
4. Save the .gh file.

## Every time: start the show

1. Close every program that uses the camera (Teams, Zoom, Camera app, and `body_tracker.py`).
2. In VS Code: **Run and Debug** (Ctrl+Shift+D), choose
   **"LED SHOW (webcam, high quality) -> screen + Rhino"**, then press the green ▶.
   (The Python environment `.venv` is already installed.)
3. The show window opens. Stand 2–3 m from the camera so your whole body is in view.
4. In Grasshopper: set the LED Wall's **webcam** toggle to True and **run** to True. Set the Lux Map's **run** to True.
   The LED Wall panel says `HIGH QUALITY picture from led_show.py`.

Keys in the show window:

| Key | What it does |
|---|---|
| F | full screen on / off (drag the window to the projector first) |
| D | LED dots / smooth picture |
| C | small camera picture in the corner (to check you are tracked) |
| 1–9 | change all the colours |
| Q or Esc | quit |

To test with no camera, choose **"LED SHOW (dancing figure, no camera)"**.

## For the presentation

- **Projector:** the show window, full screen (F).
- **Laptop screen:** Rhino, named view `neighbour`. It shows the same show on the 3D facade,
  the window colours (green / yellow / red) and the Lux Map report.
- Move your arms fast: the silk streams follow you. Stand still: only the glowing silhouette
  and the stars stay on. Point out that the lux at the windows goes up and down with the show.

## If something goes wrong

| Problem | Fix |
|---|---|
| "Could not open webcam 0" | another app is using the camera; close it. Or try camera 1: add `--camera 1` to the args. |
| Show runs but Rhino shows the old effect | LED Wall `webcam` must be True; re-paste the new component code. |
| Rhino becomes slow | the Lux Map adds up the LEDs in small blocks; if it is still slow, set its `run` to False while you dance, then True again. |
| Dark, no body | more light on you, plain background, whole body in view. |
