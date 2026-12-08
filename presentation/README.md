# Presentation

**Lux Map Simulator** (*Mapping where every lux goes*): the final pitch.

Online (GitHub Pages):
https://samihaabedanur.github.io/Computational_Hackathon_Team_Samiha_Kazuko/presentation/pitch/web/

Team: Samiha Abeda Nur, Kazuko Nakao, Daria Basha. IAAC Computational Design hackathon, December 2026.

## Open it

- **Online:** the link above (arrow keys / click to move through the slides).
- **Offline:** double-click `pitch/web/Start presentation.bat` (starts a small local
  server and opens the deck in your browser).
- **PowerPoint:** `pitch/LuxMap_Pitch.pptx`.

## Files

```
pitch/
  web/                    the web presentation
    index.html            entry page
    slides.json           slide text, media and speaker notes
    js/deck.js            slide player
    styles/               theme and layout
    assets/               pictures and videos used by the slides
  LuxMap_Pitch.pptx       PowerPoint version
  make_videos.py          builds the web videos from media/src
  make_street_night.py    builds the night street video from media/street
  make_pptx.py            builds LuxMap_Pitch.pptx from web/slides.json
  make_single_html.py     packs the deck into one offline HTML file
  media/                  source pictures, screen recordings and videos
```

Run the build scripts from the repository root, e.g.
`.venv/Scripts/python.exe presentation/pitch/make_pptx.py`.

## Outline (15 slides)

1. Cover: Lux Map Simulator
2. Projections turn old facades into an icon of the city's celebration
3. Every winter, cities switch on the show
4. But the light doesn't stop at the facade
5. Light at night tells the body it is still day
6. At a bedroom window: 10 lux in the evening, 2 lux after the curfew
7. Lux is the light that lands on a surface
8. An interactive projection that measures its own light
9. From your body to the neighbour's window
10. A Barcelona street, at night
11. Same show. Different hour. Different answer.
12. A few sliders and toggles run the whole study
13. From our bodies to the wall
14. Celebrate the city without keeping anyone awake
15. Thank you
