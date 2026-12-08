# Samiha: what you do, step by step

We share work **by sending files and text** (WhatsApp, email, Google Drive), not GitHub.
Only at the very end you put everything into the GitHub repo (step 8).

**Your job:** the 3D Barcelona street, sending files to Kazuko, the video, the presentation,
and putting everything on GitHub at the end.
**Kazuko's job:** the Grasshopper part (the new Lux Map component) and the documentation text.

Presentation: **Wednesday 9 December 2026**.

---

## Step 1: Send Kazuko the message and the files (Monday, 10 min)

Send Kazuko these, all from your repo folder
`Documents\Computational_Hackathon_Team_Samiha_Kazuko`:

| Send this | Why |
|---|---|
| The text of **`docs/FOR_KAZUKO.md`** (open it in VS Code, Ctrl + A, Ctrl + C, paste into the chat or an email) | Kazuko's instructions, with all the code inside |
| The file **`led_wall/LED_Wall.gh`** | The Grasshopper file Kazuko will add to |
| The folder **`led_wall/webcam/`** (zip it: right-click > Compress to ZIP) | Only if Kazuko wants to test the webcam on their laptop |

After Step 2, you also send **`street.3dm`**.

> ⚠️ **Rule:** from now on only **Kazuko** changes `LED_Wall.gh`, and only **you** change
> `street.3dm`. When one of you changes a file, send the newest copy to the other one,
> with the date in the name (e.g. `LED_Wall_8dec_evening.gh`).

---

## Step 2: Build the Barcelona street in Rhino (Monday, 30 min)

**Software:** Rhino 8

1. Open **Rhino 8** → **File > New** → **Large Objects - Meters**.
2. Type `ScriptEditor` and press **Enter**.
3. In the Script Editor: **File > Open** → choose `lux_map\make_street.py` in the repo folder.
4. Press the green **▶ Run** button.
5. You now have:
   - layer **LED Facade**: a dark surface 20 m wide, from 3 m to 15 m high (the LEDs go here)
   - layer **Buildings**: the LED building, and 3 neighbour blocks across the street
   - layer **Windows**: 28 windows facing the LEDs
   - layer **Street**: the ground
6. **File > Save As** → `lux_map\street.3dm`.
7. **Send `street.3dm` to Kazuko.**

**To change the street:** open `make_street.py`, change a number at the top, press ▶ Run again.

| Setting | What it does | Try |
|---|---|---|
| `STREET_WIDTH` | distance to the neighbours (m) | 10 = narrow Eixample street, 20 = wide avenue |
| `FACADE_TOP` | top of the LED area (m) | 15 |
| `CURVED` | `True` = curved LED facade | for the "any surface" moment in the video |

> If you change the street later, send Kazuko the new `street.3dm`. Kazuko's component
> reads the layers by name, so nothing has to be reconnected.

✅ Done when: the street is saved and sent.

---

## Step 2b: Style and details (scripts, 5 min)

Run these two scripts in the Script Editor, **in this order**, with `street.3dm` open:
1. `lux_map\style_street.py`: night materials, named views (`street`, `neighbour`, `bird`)
2. `lux_map\detail_street.py`: balconies with iron railings, stone frames, green shutters,
   cornices, lit shops, sidewalks, street lamps, trees, and Barcelona Christmas lights
   (bulb cables with icicles and a star in the middle of each)

If you run `style_street.py` again later, run `detail_street.py` again after it.
Save and send `street.3dm` to Kazuko.

---

## Step 3: Make the scene look good (Tuesday morning, 45 min)

**Software:** Rhino 8, in your copy of `street.3dm`

1. **Perspective** view, display mode **Rendered**.
2. Night background: **Tools > Options > Appearance > Colors**, or the Rendered display
   mode settings → solid background, very dark blue (e.g. red 10, green 12, blue 20).
3. Layer colours (Layers panel): Buildings mid grey, LED Facade black, Street dark grey.
4. Optional: people for scale (boxes 0.5 × 0.5 × 1.75 m), and Christmas garlands (curves
   across the street on a warm yellow layer).
5. Save 3 camera views: type `NamedView` → **Save**:
   - `street`: standing in the street, looking at the LED facade
   - `neighbour`: from behind a window across the street, looking at the LEDs
   - `bird`: from above at an angle, showing everything
6. Save and **send the new `street.3dm` to Kazuko** (so both of you have the same views).

✅ Done when: the 3 views look good.

---

## Step 4: Take screenshots for the slides (Tuesday, 15 min)

When Kazuko's component works, ask Kazuko to send you `LED_Wall.gh`, then on your laptop:

1. Open `street.3dm` in Rhino, then `LED_Wall.gh` in Grasshopper (Rhino first!).
2. Restore each named view and take a screenshot: type `ViewCaptureToFile`, width 1920,
   height 1080. Save them in `media\` as:
   - `lux_map_street.png` (the `street` view)
   - `lux_map_neighbour.png` (with red windows)
   - `lux_map_bird.png`

---

## Step 5: The presentation (Tuesday afternoon, 2 h)

**Software:** the slides (the claude.ai deck, or PowerPoint)

The teacher asks for: **objectives and goals, system architecture, limits, video**.
Make these 12 slides:

| # | Slide | What to put on it |
|---|---|---|
| 1 | **Cover** | *Lux Map Simulator · Mapping where every lux goes* · Kazuko Nakao & Samiha Abeda · 9 Dec 2026 · screenshot `lux_map_street.png` |
| 2 | **The problem** | Every Christmas, Barcelona's narrow streets fill with LED lights and facades a few metres from bedroom windows. They are designed as a show; the light reaching neighbours and the energy used are checked too late. + your own photo of Barcelona Christmas lights |
| 3 | **Objectives and goals** | 01 Size the LED wall · 02 Move a body on it · 03 Put it on a 3D street · 04 Check every neighbour window · 05 See the power use |
| 4 | **How it is used** | Dancer, Rhino curves, webcam (already in your draft) |
| 5 | **System architecture** | the diagram below |
| 6 | **Inside the LED Wall** | six steps per frame (already in your draft) |
| 7 | **Inside the Lux Map** | 1 map LEDs onto the facade · 2 add up light at each window · 3 green / yellow / red · 4 report with lux and power |
| 8 | **The light formula** | `light = brightness × angle at LED × angle at window ÷ distance²` · twice as far = 4 times less light |
| 9 | **Controls** | old sliders + `cd` (LED brightness), `limit` (lux), `watt`, `flip`, `reset` |
| 10 | **Demo video** | the video from Step 6 |
| 11 | **Limits** | list below |
| 12 | **Next steps + thank you** | list below + GitHub link |

**Architecture diagram (slide 5):**
```
Webcam → body_tracker.py (VS Code, MediaPipe)
           ↓ UDP
LED Wall component (Grasshopper): which LEDs are lit, every frame
           ↓ shares each frame
Lux Map component (Grasshopper): LEDs on the 3D facade → light at each window
           ↑
Rhino street model: LED Facade, Windows, Buildings
           ↓
Windows green / yellow / red + report (lux, power)
```

**Limits (slide 11):**
- An *estimate* of light, not a certified lighting calculation.
- No reflections; other buildings don't block the light.
- LED brightness (`cd`) is a guess until we use real product data.
- Plain Python: about 4,000–6,000 LEDs; many windows make it slower.
- The body is 2D; one person; the webcam needs good light.

**Next steps (slide 12):**
- Real LED product data (IES files); buildings blocking light.
- Check automatically against the rules for each time of night.
- Send the frames to real LEDs (DMX / Art-Net).
- Garlands across the street, not only facades.

> 💡 For the limit: the international guideline **CIE 150** suggests about **10 lux**
> into windows in city centres before curfew, about **2 lux** after. Write
> "based on CIE 150 guidance" on the slide.
> Any number about Barcelona's lights (streets, cost, energy) must come from a real
> source (e.g. the Ajuntament de Barcelona website), written on the slide.

✅ Done when: the 12 slides are full.

---

## Step 6: Record the video (Tuesday evening, with Kazuko, 1 h)

Do it on the laptop where everything runs (probably Kazuko's, or yours with the newest
`LED_Wall.gh` from Kazuko).

**Record:** **Win + Alt + R** to start and stop (saved in `Videos\Captures`).

| # | What to show | Seconds |
|---|---|---|
| 1 | Title card: *Lux Map Simulator, mapping where every lux goes* | 5 |
| 2 | The old flat LED wall with the dancer (Front view) | 10 |
| 3 | `street` view: the dancer on the Barcelona facade, orbit slowly | 15 |
| 4 | Slider `cd` up → windows turn **red**; zoom to the report panel | 15 |
| 5 | `neighbour` view: the LEDs seen from a red window | 10 |
| 6 | Fix it: `cd` down, or change `hue` / `trail` → windows turn **green** | 15 |
| 7 | Webcam: someone dances, the facade follows, the windows react | 20 |
| 8 | Optional: the curved street (`CURVED = True`) | 10 |
| 9 | End card: GitHub link and names | 5 |

**Edit in Clipchamp** (built into Windows): import clips → put in order → **Text** for the
title and end cards → **Export 1080p** → save as `media\lux_map_demo.mp4`.

> 💡 If the video is bigger than 100 MB, GitHub won't take it. Upload it to YouTube
> (unlisted) or Google Drive and use the link.

---

## Step 7: Rehearse (Tuesday evening, with Kazuko, 30 min)

- About **10 minutes**: you present problem → objectives → architecture; Kazuko presents
  the components → demo → limits; you close.
- Keep Rhino open with everything running, as a backup if the video fails.

---

## Step 8: Put everything on GitHub (Wednesday morning, 30 min)

When Kazuko sends you the final files, copy them into your repo folder, replacing the old ones:

| From Kazuko | Put it here |
|---|---|
| `LED_Wall.gh` (final) | `led_wall\LED_Wall.gh` |
| `DOCUMENTATION.md` (if Kazuko edited it) | `docs\DOCUMENTATION.md` |

Your own files: `lux_map\street.3dm`, `media\lux_map_demo.mp4` (or the link in
`README.md`), `media\lux_map_*.png`.

Then in **VS Code**:
1. Click **Source Control** on the left (the icon with branches).
2. Write the message: `Add 3D Lux Map: street model, component, video, docs`.
3. Click **Commit**, then **Sync Changes** (or **Publish Branch**).
4. On GitHub, open the repo: merge pull request **#1** (the rename) first, then make a
   **Pull Request** for `feature/3d-lux-map` into `main`, and **Merge**.
5. Put the GitHub link in the class spreadsheet.

Or ask me (Claude) to do the commit, push and pull request for you.

### Final checklist
- [ ] Presentation: 12 slides with objectives, architecture, limits, video
- [ ] GitHub repo link: everything merged into `main`
- [ ] Documentation updated
- [ ] Video of the tool in use
