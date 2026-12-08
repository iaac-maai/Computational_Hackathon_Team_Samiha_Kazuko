"""Pack the web pitch (presentation/pitch/web) into ONE html file that opens with a double-click:
slides, styles, script, every video and image inside. No server, no internet needed
(only the Syne / DM Sans fonts come from Google Fonts when online; offline it falls back to Verdana / Arial).

    .venv/Scripts/python.exe presentation/pitch/make_single_html.py
Output: presentation/pitch/LuxMap_Pitch.html
"""
import re
import json
import base64
from pathlib import Path

HERE = Path(__file__).parent
WEB = HERE / "web"
OUT = HERE / "LuxMap_Pitch.html"
MIME = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".png": "image/png"}


def main():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    deck = json.loads((WEB / "slides.json").read_text(encoding="utf-8"))
    js = (WEB / "js" / "deck.js").read_text(encoding="utf-8")
    css = "\n".join((WEB / "styles" / n).read_text(encoding="utf-8") for n in ("theme.css", "deck.css"))

    # which assets are used: every video / image name mentioned in the slides or the script
    text = json.dumps(deck) + js
    names = set(re.findall(r"""['"]([a-z0-9_]+)['"]""", text))
    assets = []
    for f in sorted((WEB / "assets" / "video").iterdir()):
        if f.stem in names and f.suffix in MIME:
            assets.append(("video/" + f.name, f))
    for f in sorted((WEB / "assets" / "img").iterdir()):
        if "assets/img/" + f.name in text:
            assets.append(("img/" + f.name, f))

    # script: read assets from memory instead of the folder, slides from the page
    js = js.replace("const V = name => `assets/video/${name}.mp4`, P = name => `assets/video/${name}.jpg`;",
                    "const V = name => window.__URL['video/' + name + '.mp4'] || '', "
                    "P = name => window.__URL['video/' + name + '.jpg'] || '';")
    js = js.replace("<img src=\"${esc(s.image)}\"", "<img src=\"${window.__URL[s.image.replace('assets/', '')] || esc(s.image)}\"")
    js = js.replace("fetch('slides.json', { cache: 'no-store' }).then(r => r.json())", "Promise.resolve(window.__DECK)")
    assert "window.__DECK" in js and "window.__URL['video/'" in js, "deck.js changed: update make_single_html.py"

    blobs = "\n".join(
        f'<script type="application/octet-stream" class="asset" data-name="{name}" data-mime="{MIME[f.suffix]}">'
        f'{base64.b64encode(f.read_bytes()).decode()}</script>' for name, f in assets)
    loader = """<div id="packLoad" style="position:fixed;inset:0;display:grid;place-content:center;gap:14px;text-align:center;
  background:#07060D;color:#F3EFE8;font:18px Arial,sans-serif;z-index:50"><b style="font:700 34px Verdana,sans-serif">Lux Map Simulator</b>
  <span id="packMsg">Loading the presentation…</span></div>
<script>
window.__DECK = %s;
window.__URL = {};
(async () => {
  const els = [...document.querySelectorAll('script.asset')];
  let done = 0;
  await Promise.all(els.map(async el => {
    const blob = await (await fetch('data:' + el.dataset.mime + ';base64,' + el.textContent.trim())).blob();
    window.__URL[el.dataset.name] = URL.createObjectURL(blob);
    el.textContent = '';
    document.getElementById('packMsg').textContent = 'Loading the presentation… ' + Math.round(++done / els.length * 100) + '%%';
  }));
  document.getElementById('packLoad').remove();
  window.__startDeck();
})();
</script>""" % json.dumps(deck, ensure_ascii=False)

    html = html.replace('<link rel="stylesheet" href="styles/theme.css">\n<link rel="stylesheet" href="styles/deck.css">',
                        "<style>\n" + css + "\n</style>")
    html = html.replace('<script src="js/deck.js"></script>',
                        blobs + "\n<script>\nwindow.__startDeck = function () {\n" + js + "\n};\n</script>\n" + loader)
    html = html.replace("Double-click <b>Start presentation.bat</b> instead (it serves this folder at http://localhost:8800).",
                        "Try opening this file in Chrome or Edge.")
    assert "styles/deck.css" not in html and "js/deck.js" not in html
    OUT.write_text(html, encoding="utf-8")
    print("assets:", len(assets), "->", OUT, "%.1f MB" % (OUT.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
