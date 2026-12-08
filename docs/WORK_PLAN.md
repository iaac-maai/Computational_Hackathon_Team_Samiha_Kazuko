# Lux Map Simulator: work plan for Samiha and Kazuko

*Mapping where every lux goes.*

Presentation: **Wednesday 9 December 2026**. This plan takes about **1.5 days**
(Monday evening, Tuesday, and Wednesday morning for fixes).

---

## 0. The big picture (read this first, both of you)

### What we are adding
Today our tool shows a dancer lighting up a **flat LED wall**. We add a **3D Barcelona
street**: the same light animation is placed on a building facade, and the tool
measures how much light reaches each **neighbour's window** across the street.
Windows turn **green** (OK), **yellow** (close to the limit) or **red** (too bright).

### How the pieces connect
```
 Webcam ─► body_tracker.py (VS Code)                         [already done]
                 │ UDP
                 ▼
 LED Wall component (Grasshopper)                            [already done + 1 small change]
   calculates which LEDs are lit, every frame
                 │ shares each frame (sc.sticky "luxmap_frame")
                 ▼
 Lux Map component (Grasshopper)                             [NEW: lux_map/lux_map_component.py]
   1. puts every LED on the 3D facade surface
   2. adds up the light reaching each window
   3. colours the windows green / yellow / red
   4. writes a report (lux, peak, power)
                 ▲
 Rhino street model                                          [NEW: lux_map/make_street.py]
   layers: LED Facade, Windows, Buildings, Street
```

### Who does what

| | **Samiha** | **Kazuko** |
|---|---|---|
| Main job | The **3D street**, the **video** and the **presentation** | The **Grasshopper** work and the **documentation** |
| Software | Rhino 8, Clipchamp (or DaVinci Resolve), the slides | Grasshopper, VS Code, GitHub |
| Files you own | `lux_map/street.3dm`, `media/`, `presentation/` | `led_wall/LED_Wall.gh`, `docs/`, `README.md` |

> ⚠️ **Golden rule:** only **Kazuko** saves `LED_Wall.gh`, and only **Samiha** saves
> `street.3dm`. Git can't merge two versions of these files, so if you both change
> the same one, someone's work is lost.

### Timeline

| When | Samiha | Kazuko |
|---|---|---|
| **Mon evening** | S1 build the street | K1 update the LED Wall component |
| **Tue morning** | S2 make the scene look good | K2 add the Lux Map component |
| **Tue afternoon** | S4 presentation slides | K3 test and tune, K4 documentation |
| **Tue evening** | **Together:** S3 record the video, B1 rehearse | |
| **Wed morning** (class, first 2 h) | Fix anything, merge on GitHub (B2) | |
| **Wed** | **Present** 🎉 | |

---

## 1. Setup (both of you, 10 minutes)

### 1.1 Get the newest code
Samiha already has the repo in `Documents`. Kazuko: if you don't have it yet, open
**PowerShell** and type:

```powershell
cd $env:USERPROFILE\Documents
```
```powershell
git clone https://github.com/samihaabedanur/Computational_Hackathon_Team_Samiha_Kazuko.git
```

Then both of you, inside the repo folder:

```powershell
cd $env:USERPROFILE\Documents\Computational_Hackathon_Team_Samiha_Kazuko
```
```powershell
git fetch
```
```powershell
git switch feature/3d-lux-map
```

### 1.2 Open it in VS Code
```powershell
code .
```
In VS Code you will see the new folder **`lux_map/`** with two files:
- `lux_map_component.py`: the code for the new Grasshopper component
- `make_street.py`: a script that builds the Barcelona street in Rhino

### 1.3 Saving your work to GitHub (do this at the end of every task)
In VS Code: click **Source Control** on the left (the icon with three dots and lines)
→ write a short message (e.g. "Street model done") → **Commit** → **Sync Changes**.

Before you start working each time, click **Sync Changes** (or run `git pull`) to
get your teammate's work.

---

## SAMIHA's tasks

### S1. Build the Barcelona street in Rhino (about 30 min)
**Software:** Rhino 8

1. Open **Rhino 8**, start a new file: **File > New > Large Objects - Meters**.
2. Type `ScriptEditor` in the command line and press Enter.
3. In the Script Editor: **File > Open** → `lux_map/make_street.py`.
4. Press the green **▶ Run** button.
5. You get a street with:
   - **LED Facade** layer: the surface where the LEDs will go (20 m wide, from 3 m to 15 m high)
   - **Buildings** layer: the LED building and three neighbour blocks across the street
   - **Windows** layer: 28 windows facing the LEDs
   - **Street** layer: the ground
6. Save the file as **`lux_map/street.3dm`** (inside the repo folder).

**Want to change the street?** At the top of `make_street.py` you can change:

| Setting | What it changes | Try |
|---|---|---|
| `STREET_WIDTH` | distance to the neighbours | 10 (narrow Eixample street), 20 (wide avenue) |
| `FACADE_TOP` | height of the LED area | 15 |
| `CURVED` | `True` makes a curved LED facade | use it for the "any surface" moment in the video |

Run it again after a change. It clears the old street first.

✅ **Done when:** you see the street, the dark LED facade and the windows, and `street.3dm` is saved.
**Commit:** "Add Barcelona street model".

### S2. Make the scene look good (about 45 min)
**Software:** Rhino 8

1. Viewport: **Perspective** → display mode **Rendered**.
2. Dark night background: **Tools > Options > Appearance > Colors** (or the Rendered
   display mode settings) → background **solid colour, very dark blue** (e.g. 10, 12, 20).
3. Layer colours (Layers panel): Buildings mid grey, LED Facade black, Street dark grey.
4. Optional: add a few people for scale (**Block > Insert**, or simple boxes 0.5 × 0.5 × 1.75 m).
5. Optional Christmas touch: draw a few curves hanging across the street (garlands)
   and give them a warm yellow layer colour.
6. Save **3 camera views** with `NamedView` > **Save**:
   - `street`: standing in the street, looking at the LED facade
   - `neighbour`: from behind a red window, looking at the LEDs (very strong for the story)
   - `bird`: from above at an angle, showing everything

✅ **Done when:** the 3 named views look good. **Commit:** "Scene materials and views".

### S3. Record the demo video (with Kazuko, Tuesday evening, about 1 h)
**Software:** Rhino + Grasshopper (running), Windows Game Bar or OBS, Clipchamp

**Recording:** press **Win + Alt + R** to start and stop (Windows Game Bar). The video
goes to `Videos\Captures`. Or use OBS if you have it.

**Shot list (about 2 minutes in total):**

| # | What to show | Seconds |
|---|---|---|
| 1 | Title card: *Lux Map Simulator, mapping where every lux goes* | 5 |
| 2 | The original flat LED wall with the dancer (Front view) | 10 |
| 3 | Switch to the `street` view: the same dancer on the Barcelona facade, slowly orbit | 15 |
| 4 | Brightness up (increase `cd`): windows turn **red**; zoom to the report panel | 15 |
| 5 | `neighbour` view: looking at the LEDs from a red window | 10 |
| 6 | Fix it: lower `cd`, or change `hue` / `trail` → windows turn **green** | 15 |
| 7 | Webcam: Kazuko dances, the facade follows, the windows react | 20 |
| 8 | Optional: `CURVED = True` street, it still works | 10 |
| 9 | End card: GitHub link and your names | 5 |

**Editing (Clipchamp, built into Windows):** import the clips → put them in order →
add the title and end cards (**Text**) → optional quiet music → **Export 1080p**.
Save as **`media/lux_map_demo.mp4`**.

> 💡 If the video file is bigger than 100 MB, GitHub won't accept it. Then upload it
> to YouTube (unlisted) or Google Drive and put the link in the README instead.

✅ **Done when:** `media/lux_map_demo.mp4` exists (or the link works). **Commit:** "Add demo video".

### S4. The presentation (about 2 h)
**Software:** the slides (claude.ai deck, or PowerPoint if you export it)

The brief needs: **objectives and goals, system architecture, limits, video**.
Use this order (12 slides):

| # | Slide | What to write / show |
|---|---|---|
| 1 | **Cover** | *Lux Map Simulator · Mapping where every lux goes* · names · 9 Dec 2026 · a screenshot of the 3D street |
| 2 | **The problem** | Every Christmas, Barcelona's narrow streets fill with LED lights and facades a few metres from bedroom windows. They're designed as a show; light reaching the neighbours and energy use are checked too late. Photo of Barcelona Christmas lights (take your own, or cite the source). |
| 3 | **Objectives and goals** | 01 Size the LED wall · 02 Move a body on it · 03 Put it on a 3D street · 04 Check every neighbour window · 05 See the power use |
| 4 | **How it is used** | Three ways to move the light: dancer, Rhino curves, webcam (already in the draft) |
| 5 | **System architecture** | The diagram from section 0 of this plan: webcam → body tracker → LED Wall → Lux Map → Rhino street |
| 6 | **Inside the LED Wall** | Six steps per frame (already in the draft) |
| 7 | **Inside the Lux Map** | 1 map LEDs onto the facade · 2 add up light at each window · 3 green / yellow / red · 4 report |
| 8 | **The light formula** | `light = brightness × angle at LED × angle at window ÷ distance²`. Twice as far = 4 times less light. |
| 9 | **Controls** | Old sliders + `cd`, `limit`, `watt`, `flip`, `reset` |
| 10 | **Demo video** | `media/lux_map_demo.mp4` |
| 11 | **Limits** | see the list below |
| 12 | **Next steps + thank you** | see the list below, plus the GitHub link |

**Limits (slide 11):**
- Simulation of the look and an *estimate* of light; not a certified lighting calculation.
- No reflections, and other buildings don't block the light.
- LED brightness (`cd`) is a guess until we use real product data.
- Speed: plain Python, about 4,000–6,000 LEDs; many windows slow it down.
- The body is 2D; one person; needs good light for the webcam.

**Next steps (slide 12):**
- Real LED product data (IES files) and buildings blocking the light.
- Check against local rules automatically (by time of night).
- Export frames to drive real LEDs (DMX / Art-Net).
- Garlands hanging across the street, not only facades.

> 💡 About the limit value: the international guideline **CIE 150** suggests about
> **10 lux** into windows in city centres before curfew and about **2 lux** after.
> Say "based on CIE 150 guidance" on the slide.
> Any number about Barcelona's lights (streets, cost, energy) must come from a real
> source, such as the Ajuntament de Barcelona website. Write the source on the slide.

✅ **Done when:** all 12 slides are filled and the video plays from slide 10.
**Commit:** "Final presentation".

---

## KAZUKO's tasks

### K1. Update the LED Wall component (about 15 min)
**Software:** Rhino 8, Grasshopper, VS Code

The LED Wall code got **one small addition**: at the end of each frame it now
*shares* the lit LEDs, so the new Lux Map component can read them. Nothing else changes.

1. Open **Rhino 8** → `Grasshopper` → open `led_wall/LED_Wall.gh`.
2. In VS Code, open `led_wall/led_wall_component.py`, press **Ctrl + A**, **Ctrl + C**.
3. In Grasshopper, double-click the **LED Wall** component to open its code
   → **Ctrl + A** → **Ctrl + V** → close the editor.
4. The dancer should move exactly as before.

The new lines are near the end of `RunScript`:
```python
        # share this frame with the Lux Map component (lux_map/lux_map_component.py).
        # Only the lit LEDs are copied, so this stays cheap.
        sc.sticky["luxmap_frame"] = {
            "nx": nx, "nz": nz, "W": W, "H": H,
            "energy": dict(energy), "spark": spark,
            "rgb": (br, bg, bb), "t": now}
```
*`sc.sticky` is a shared memory inside Rhino. Both components can read and write it.
Your webcam code already uses it the same way.*

✅ **Done when:** the dancer runs as before. Save `LED_Wall.gh`.

### K2. Add the Lux Map component (about 1 h)
**Software:** Grasshopper, VS Code. Open Samiha's `lux_map/street.3dm` in Rhino first
(after a `git pull`), then `LED_Wall.gh` in Grasshopper.

**a) Make the component**
1. In Grasshopper, double-click on an empty spot, type `Script`, and add a
   **Script** component (Rhino 8). Right-click its name → rename it **Lux Map**.
2. Double-click it → in the editor choose **Python 3** → paste **all** of
   `lux_map/lux_map_component.py` (copy it from VS Code).

**b) Set the inputs.** Zoom in on the component: use the **+** and **−** signs to get
8 inputs and 5 outputs. Right-click each one to rename it and set its type:

| Input | Right-click → Type hint | Access | Connect to |
|---|---|---|---|
| `run` | bool | Item | a **Boolean Toggle** (True) |
| `facade` | Surface | Item | a **Geometry Pipeline**, layer filter `LED Facade` |
| `windows` | Brep | **List** | a **Geometry Pipeline**, layer filter `Windows` |
| `cd` | float | Item | **Number Slider** 0.1 to 5, start at 1.0 |
| `limit` | float | Item | **Number Slider** 1 to 20, start at 10 |
| `watt` | float | Item | **Number Slider** 0.05 to 1, start at 0.2 |
| `flip` | bool | Item | a **Boolean Toggle** (False) |
| `reset` | bool | Item | a **Button** |

Outputs, renamed in this order: `report`, `lux`, `peak`, `leds`, `colors`.
Connect `report` to a **Panel**.

> 💡 **Geometry Pipeline** (Params tab → Geometry → Geometry Pipeline): double-click it,
> write the layer name in **Layer filter**, and tick Surface and Brep. It picks up
> Samiha's objects automatically, even after she rebuilds the street.

**c) Look at it**
- In Rhino, open the **Perspective** view. The dancer now appears on the building facade,
  and the windows across the street are coloured.
- The Panel shows the report, for example:
  ```
  Lux Map Simulator
  LEDs on facade: 5959 (lit now: 1210)
  Windows over 10.0 lux now: 3 of 28
  Brightest window now: 14.20 lux
  ...
  ```
  *(your numbers will be different)*

✅ **Done when:** the dancer moves on the 3D facade and the windows change colour.
Save `LED_Wall.gh`. **Commit:** "Add Lux Map component to Grasshopper".

### K3. Test and tune (about 45 min)
Try these and **write down what you see** in a table. It goes into the
documentation and the presentation ("we tested it").

| Test | Do this | You should see |
|---|---|---|
| 1 Brightness | `cd` 0.5 → 1 → 3 | more red windows as `cd` grows |
| 2 Distance | Samiha changes `STREET_WIDTH` 10 → 20 | fewer red windows on the wide street |
| 3 Colour / effect | change `trail` 0.7 → 0.95 | longer trails = more light = more red |
| 4 Peak | press `reset`, let it run 30 s | the "at any time" count grows, then stays |
| 5 Curved facade | `CURVED = True` street | LEDs follow the curve |
| 6 Webcam | `webcam = True` on the LED Wall, run the tracker | your body appears on the facade |
| 7 Speed | `spacing` 0.06 → 0.1 | faster, fewer LEDs |

**If something is wrong:**

| Problem | Fix |
|---|---|
| Report says "Waiting for the LED Wall component" | The LED Wall's `run` must be True. Make sure you pasted the new LED Wall code (K1). |
| "Connect a facade surface" | Check the Geometry Pipeline layer name is exactly `LED Facade`. |
| The dancer is sideways or upside down | Set `flip` to True. If it's mirrored, rebuild the facade surface with its corners in the other order. |
| All windows always green | Increase `cd`, or check the window pipeline finds the `Windows` layer (28 items). |
| All windows always red | Decrease `cd`, or check the limit slider. |
| Very slow | Increase `spacing` on the LED Wall, or use fewer windows. |
| Nothing draws | Zoom Extents (`ZE`) in the Perspective view, and check the component isn't disabled. |

✅ **Done when:** the test table is filled in.

### K4. Documentation and README (about 1 h)
**Software:** VS Code

Update **`docs/DOCUMENTATION.md`**:
1. **Quick start:** add "Open `lux_map/street.3dm` in Rhino before `LED_Wall.gh`".
2. **Parameters:** a new table for the Lux Map component (copy it from K2 above).
3. **System architecture:** replace the diagram with the one in section 0 of this plan.
4. **Algorithm:** add "Lux Map per frame":
   1. map each LED (column, row) to the same fraction of the facade surface;
   2. for every lit LED and every window: `E += cd × brightness × cos(at LED) × cos(at window) / distance²`;
   3. colour: below 70 % of the limit green, below the limit yellow, above red;
   4. power = sum of brightness × `watt`.
5. **Limits:** add the limits from S4.
6. **Tests:** paste your table from K3.

Update **`README.md`**: change the status line to say the 3D lux check works, add a
screenshot of the 3D street (`media/lux_map_street.png`), and the link to the video.

To check how Markdown looks in VS Code: **Ctrl + Shift + V**.

✅ **Done when:** someone could install and use the tool from the docs alone.
**Commit:** "Documentation for Lux Map".

---

## BOTH of you

### B1. Rehearse (Tuesday evening, 30 min)
- About **10 minutes** in total: Samiha presents problem → objectives → architecture;
  Kazuko presents inside the components → demo → limits; Samiha closes.
- Have **Rhino open with everything running** as a backup if the video fails.
- Test the webcam in the classroom light if you can.

### B2. Finish on GitHub (Wednesday morning)
1. Both: commit and **Sync Changes** one last time.
2. On GitHub, open a **Pull Request** from `feature/3d-lux-map` into `main`
   (first merge the rename pull request #1 if it isn't merged yet).
3. Click **Merge pull request** → **Confirm merge**.
4. Open the repo page: the README shows **Lux Map Simulator**, the video link works.
5. Put the GitHub link in the class spreadsheet.

### Final checklist (the four deliverables)
- [ ] **Presentation:** 12 slides, with objectives, architecture, limits, video
- [ ] **GitHub repo link:** everything merged into `main`
- [ ] **Documentation:** `docs/DOCUMENTATION.md` updated
- [ ] **Video of the tool in use:** `media/lux_map_demo.mp4` or a link
