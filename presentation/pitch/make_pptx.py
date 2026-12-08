"""Build the PowerPoint version of the web pitch (presentation/pitch/web) as close to it as PowerPoint allows.

- every slide: full-bleed background video (autoplay, loop, muted) + the same dark shade
- titles appear by themselves (fade + rise, staggered); click steps appear one per click, like the web
- videos inside slides play by themselves and loop
- chart, flow, window elevation drawn as native shapes, with the same reveals
- speaker notes from slides.json

    .venv/Scripts/python.exe presentation/pitch/make_pptx.py
Output: presentation/pitch/LuxMap_Pitch.pptx
"""
import os
import json
import copy
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.dml import MSO_LINE
from pptx.oxml.ns import qn

HERE = Path(__file__).parent
WEB = HERE / "web"
VID = WEB / "assets" / "video"
IMG = WEB / "assets" / "img"
BUILD = HERE / "pptx_build"
OUT = Path(os.environ.get("PPTX_OUT", HERE / "LuxMap_Pitch.pptx"))
BUILD.mkdir(exist_ok=True)

SW, SH = 13.333, 7.5
HEAD, BODY = "Century Gothic", "Arial"
INK, INK2, LIGHT, SOFT, MUTE = "07060D", "110E1C", "F3EFE8", "C9C4D8", "8E89A3"
PINK, CYAN, GOLD, OK, WARN, BAD = "FF4FB3", "3FD3E0", "F5C542", "3DDC84", "F5C542", "FF5A5A"
VAR = {"var(--pink)": PINK, "var(--cyan)": CYAN, "var(--gold)": GOLD, "var(--ok)": OK,
       "var(--warn)": WARN, "var(--bad)": BAD, "var(--soft)": SOFT}
P = 0.8            # side padding (6vw)
TOP = 0.55         # top padding (7vh)
BOT = 6.6          # bottom of the content area (12vh padding)
CW = SW - 2 * P    # content width

E = lambda v: Emu(int(round(v * 914400)))
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


# ------------------------------------------------------------------ images we need (shades, gradients)
def make_images():
    W, H = 1920, 1080
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]

    def save(name, alpha, rgb=(7, 6, 13)):
        a = np.clip(alpha, 0, 1)
        img = np.zeros(a.shape + (4,), np.uint8)
        img[..., 0], img[..., 1], img[..., 2] = rgb
        img[..., 3] = (a * 255).astype(np.uint8)
        Image.fromarray(img, "RGBA").save(BUILD / name)

    # 95deg gradient: .95 at 0%, .78 at 42%, .25 at 100%
    t = x + 0 * y
    save("shade_left.png", np.interp(t, [0, .42, 1], [.95, .78, .25]))
    save("shade_bottom.png", np.interp(y + 0 * x, [0, .45, 1], [.15, .35, .95]))
    save("shade_full.png", np.full((H, W), .84, np.float32))
    r = np.sqrt(((x - .5) / .5) ** 2 + ((y - .55) / .55) ** 2)
    save("shade_soft.png", np.interp(r, [0, .6, 1.2], [.78, .55, .35]))
    # caption fade (transparent -> ink .92)
    yy = np.linspace(0, 1, 200, dtype=np.float32)[:, None] + np.zeros((1, 600), np.float32)
    save("caption.png", yy ** 1.2 * .92)
    save("caption85.png", yy ** 1.2 * .85, (5, 4, 12))

    def grad(name, stops, w=1600, h=8):
        xs = np.linspace(0, 1, w)
        cols = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in stops], np.float32)
        pos = np.linspace(0, 1, len(stops))
        rgb = np.stack([np.interp(xs, pos, cols[:, k]) for k in range(3)], -1)
        img = np.repeat(rgb[None], h, 0).astype(np.uint8)
        Image.fromarray(img, "RGB").save(BUILD / name)
    grad("progress.png", [PINK, CYAN])
    grad("wire.png", [PINK, CYAN, OK])


# ------------------------------------------------------------------ helpers
def rgb(h):
    return RGBColor.from_string(h)


def _alpha(el, a):
    for clr in el.iter(qn("a:srgbClr")):
        for old in clr.findall(qn("a:alpha")):
            clr.remove(old)
        etree.SubElement(clr, qn("a:alpha")).set("val", str(int(a * 100000)))


def fill(shape, color, a=1.0):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    if a < 1:
        _alpha(shape.fill._xPr.find(qn("a:solidFill")), a)


def line(shape, color=None, width=0.75, a=1.0, dash=None):
    if color is None:
        shape.line.fill.background()
        return
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    if dash:
        shape.line.dash_style = dash
    if a < 1:
        _alpha(shape.line._get_or_add_ln(), a)


def glow(shape, color, rad_pt=14, a=.5):
    spPr = shape._element.spPr
    eff = spPr.find(qn("a:effectLst"))       # one effect list only (shadow.inherit=False already made one)
    if eff is None:
        eff = etree.SubElement(spPr, qn("a:effectLst"))
    g = etree.Element(qn("a:glow"))           # schema order: glow before outerShdw
    eff.insert(0, g)
    g.set("rad", str(int(rad_pt * 12700)))
    c = etree.SubElement(g, qn("a:srgbClr"))
    c.set("val", color)
    etree.SubElement(c, qn("a:alpha")).set("val", str(int(a * 100000)))


def shadow(shape, blur_pt=40, dist_pt=18, a=.6):
    spPr = shape._element.spPr
    eff = spPr.find(qn("a:effectLst"))
    if eff is None:
        eff = etree.SubElement(spPr, qn("a:effectLst"))
    s = etree.Element(qn("a:outerShdw"))
    s.set("blurRad", str(int(blur_pt * 12700)))
    s.set("dist", str(int(dist_pt * 12700)))
    s.set("dir", "5400000")
    s.set("algn", "t")
    s.set("rotWithShape", "0")
    c = etree.SubElement(s, qn("a:srgbClr"))
    c.set("val", "000000")
    etree.SubElement(c, qn("a:alpha")).set("val", str(int(a * 100000)))
    gl = eff.find(qn("a:glow"))
    (gl.addnext(s) if gl is not None else eff.insert(0, s))


def rect(slide, x, y, w, h, color=None, a=1.0, round_=None, ln=None, name=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE, E(x), E(y), E(w), E(h))
    if round_:
        shp.adjustments[0] = min(.5, round_ / min(w, h))
    if color:
        fill(shp, color, a)
    else:
        shp.fill.background()
    if ln:
        line(shp, *ln)
    else:
        line(shp, None)
    shp.shadow.inherit = False
    if name:
        shp.name = name
    return shp


def oval(slide, x, y, d, color, name=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, E(x), E(y), E(d), E(d))
    fill(shp, color)
    line(shp, None)
    shp.shadow.inherit = False
    if name:
        shp.name = name
    return shp


def text(slide, x, y, w, h, paras, size=17, color=LIGHT, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.15, spc=None, name=None, space_after=0, glow_color=None):
    """paras: str, or list of paragraphs; a paragraph is str or list of runs (text, {opts})."""
    tb = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str):
        paras = paras.split("\n") if "\n" in paras and False else [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if space_after:
            p.space_after = Pt(space_after)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = rgb(o.get("color", color))
            s = o.get("spc", spc)
            if s:
                r._r.get_or_add_rPr().set("spc", str(int(s * 100)))
            gc = o.get("glow", glow_color)
            if gc:
                rPr = r._r.get_or_add_rPr()
                eff = etree.Element(qn("a:effectLst"))
                g = etree.SubElement(eff, qn("a:glow"))
                g.set("rad", str(int(22 * 12700)))
                c = etree.SubElement(g, qn("a:srgbClr"))
                c.set("val", gc)
                etree.SubElement(c, qn("a:alpha")).set("val", "40000")
                sf = rPr.find(qn("a:solidFill"))
                sf.addnext(eff)
            if o.get("link"):
                r.hyperlink.address = o["link"]
                r.font.color.rgb = rgb(o.get("color", color))
    if name:
        tb.name = name
    return tb


def picture(slide, path, x, y, w=None, h=None, name=None):
    pic = slide.shapes.add_picture(str(path), E(x), E(y), E(w) if w else None, E(h) if h else None)
    if name:
        pic.name = name
    return pic


_vinfo = {}


def vinfo(name):
    if name not in _vinfo:
        c = cv2.VideoCapture(str(VID / f"{name}.mp4"))
        w, h = c.get(3), c.get(4)
        n, fps = c.get(7), c.get(5) or 30
        _vinfo[name] = (w, h, int(n / fps * 1000))
    return _vinfo[name]


def video(slide, ctx, name, x, y, w, h, fit="cover", name_=None):
    vw, vh, dur = vinfo(name)
    if fit == "contain":
        ar = vw / vh
        if w / h > ar:
            nw = h * ar
            x, w = x + (w - nw) / 2, nw
        else:
            nh = w / ar
            y, h = y + (h - nh) / 2, nh
    mv = slide.shapes.add_movie(str(VID / f"{name}.mp4"), E(x), E(y), E(w), E(h),
                                poster_frame_image=str(VID / f"{name}.jpg"), mime_type="video/mp4")
    if fit == "cover":
        arv, arb = vw / vh, w / h
        if arv > arb:
            c = (1 - arb / arv) / 2
            mv.crop_left = mv.crop_right = c
        else:
            c = (1 - arv / arb) / 2
            mv.crop_top = mv.crop_bottom = c
    mv.name = name_ or f"video {name}"
    ctx["videos"].append((mv, dur))
    return mv


# ------------------------------------------------------------------ slide frame: background, shade, progress
def frame(prs, s, i, n):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bgf = slide.background.fill
    bgf.solid()
    bgf.fore_color.rgb = rgb(INK)
    ctx = {"auto": [], "clicks": [], "videos": []}
    if s.get("bg"):
        video(slide, ctx, s["bg"], 0, 0, SW, SH, name_="background video")
        picture(slide, BUILD / f"shade_{s.get('shade', 'left')}.png", 0, 0, SW, SH, name="shade")
    else:
        picture(slide, BUILD / "shade_full.png", 0, 0, SW, SH, name="shade")
    # progress bar (top), like the web
    rect(slide, 0, 0, SW, .03, "8E89A3", .2, name="progress track")
    picture(slide, BUILD / "progress.png", 0, 0, SW * (i + 1) / n, .03, name="progress")
    if s.get("notes"):
        slide.notes_slide.notes_text_frame.text = s["notes"]
    return slide, ctx


def head(slide, ctx, s, x=P, y=TOP + .25, w=10.5, title_size=42, title_lines=None, eye_color=None, sub_w=8.2):
    """eyebrow + title + optional sub. Returns y below."""
    if s.get("eyebrow"):
        col = PINK if (eye_color or s.get("eyeColor")) == "pink" else CYAN
        e = text(slide, x, y, w, .3, [[(s["eyebrow"].upper(), {})]], size=12, bold=True, color=col, spc=3.8,
                 name="eyebrow")
        ctx["auto"].append((e, "rise"))
        y += .45
    import math
    est = sum(max(1, math.ceil(len(l) * title_size * .5 / 72 / w)) for l in s["title"].split("\n"))
    lines = max(title_lines or 0, est)
    th = lines * title_size * 1.08 / 72
    t = text(slide, x, y, w, th + .1, [p for p in s["title"].split("\n")], size=title_size, bold=True, font=HEAD,
             spacing=.98, name="title")
    ctx["auto"].append((t, "rise"))
    y += th + .28
    if s.get("sub"):
        sh = .78
        sb = text(slide, x, y, sub_w, sh, s["sub"].replace("\n", " "), size=17, color=SOFT, spacing=1.3, name="sub")
        ctx["auto"].append((sb, "rise"))
        y += sh + .1
    return y


# ------------------------------------------------------------------ layouts
def L_hero(slide, ctx, s):
    y = 2.95
    e = text(slide, P, y, 11, .3, [[(s["eyebrow"].upper(), {})]], size=12, bold=True, color=PINK, spc=3.8, name="eyebrow")
    ctx["auto"].append((e, "rise"))
    l1 = text(slide, P, y + .45, 11.5, 1.05, s["lines"][0], size=71, bold=True, font=HEAD, spacing=.9, name="title line 1")
    l2 = text(slide, P, y + 1.4, 11.5, 1.05, [[(s["lines"][1], {"color": PINK, "glow": PINK})]], size=71, bold=True,
              font=HEAD, spacing=.9, name="title line 2")
    tg = text(slide, P, y + 2.6, 11, .45, s["tagline"], size=21, color=SOFT, name="tagline")
    nm = text(slide, P, y + 3.3, 11, .3, s["names"], size=12, color=MUTE, spc=1, name="names")
    ctx["auto"] += [(l1, "rise"), (l2, "rise"), (tg, "rise"), (nm, "rise")]


def L_statement(slide, ctx, s):
    pts = s.get("points") or []
    big = 55
    lines = 4 if len(s["title"]) > 42 else 3
    total = .45 + lines * big * 1.02 / 72 + (.35 + len(pts) * .62 if pts else 0) + (1.5 if s.get("sub") else 0)
    y = max(TOP + .2, (SH - total) / 2 - .1)
    col = PINK if s.get("eyeColor") == "pink" else CYAN
    e = text(slide, P, y, 9, .3, [[(s["eyebrow"].upper(), {})]], size=12, bold=True, color=col, spc=3.8, name="eyebrow")
    ctx["auto"].append((e, "rise"))
    y += .45
    th = lines * big * 1.02 / 72
    t = text(slide, P, y, 7.4, th + .1, s["title"], size=big, bold=True, font=HEAD, spacing=.95, name="statement")
    ctx["auto"].append((t, "rise"))
    y += th + .35
    for p in pts:
        b = text(slide, P, y, 8.6, .55, [[(p["k"] + " ", {"bold": True, "color": VAR.get(p.get("color"), CYAN)}),
                                         (p["text"], {"color": SOFT})]], size=20, spacing=1.2, name="point " + p["k"])
        ctx["clicks"].append([(b, "rise")])
        y += .62
    if s.get("sub"):
        sb = text(slide, P, y, 6.3, 1.4, s["sub"], size=22, color=SOFT, spacing=1.35, name="sub")
        ctx["clicks"].append([(sb, "rise")])


def L_tiles(slide, ctx, s):
    head(slide, ctx, s)
    gap = .27
    w = (CW - 2 * gap) / 3
    h = w * 3 / 4
    for k, t in enumerate(s["tiles"]):
        x = P + k * (w + gap)
        y = BOT - h - (.22 if k == 1 else 0)
        bg = rect(slide, x, y, w, h, "000000", round_=.25, name=f"tile {k + 1} frame")
        glow(bg, PINK, 22, .35)
        v = video(slide, ctx, t["video"], x, y, w, h, name_=f"tile {k + 1} video")
        cap = picture(slide, BUILD / "caption.png", x, y + h - 1.1, w, 1.1, name=f"tile {k + 1} fade")
        c1 = text(slide, x + .16, y + h - .72, w - .3, .32, t["place"], size=17, bold=True, name=f"tile {k + 1} place")
        c2 = text(slide, x + .16, y + h - .38, w - .3, .25, t["fest"], size=12, color=CYAN, name=f"tile {k + 1} festival")
        ctx["clicks"].append([(bg, "grow"), (v, "grow"), (cap, "grow"), (c1, "rise"), (c2, "rise")])


def L_rows(slide, ctx, s):
    y0 = 1.25
    y = head(slide, ctx, s, y=y0, w=7.2)
    y += .2
    for r in s["rows"]:
        row = text(slide, P, y, 6.93, .5, [[(r["place"], {"bold": True}), (" · " + r["fest"], {})]], size=18,
                   anchor=MSO_ANCHOR.MIDDLE, name="row " + r["fest"])
        wh = text(slide, P, y, 6.93, .5, [[(r["when"], {"color": CYAN})]], size=18, align=PP_ALIGN.RIGHT,
                  anchor=MSO_ANCHOR.MIDDLE, name="row when " + r["fest"])
        ln = slide.shapes.add_connector(1, E(P), E(y + .56), E(P + 6.93), E(y + .56))
        line(ln, LIGHT, .75, .16)
        ln.name = "row line"
        ctx["clicks"].append([(row, "left"), (wh, "left"), (ln, "left")])
        y += .6


def L_cards(slide, ctx, s):
    y = head(slide, ctx, s, w=CW if not s.get("sub") else 10.5)
    n = len(s["cards"])
    gap = .21
    w = (CW - (n - 1) * gap) / n
    big = any(c.get("big") for c in s["cards"])
    h = 2.45 if big else 2.35
    y = y + .2
    for k, c in enumerate(s["cards"]):
        col = VAR.get(c.get("color"), CYAN)
        x = P + k * (w + gap)
        card = rect(slide, x, y, w, h, LIGHT, .05, round_=.3, ln=(LIGHT, .75, .14), name=f"card {k + 1}")
        top = rect(slide, x + .25, y, w - .5, .04, col, name=f"card {k + 1} accent")
        items = [(card, "grow"), (top, "grow")]
        cy = y + .35
        if c.get("big"):
            b = text(slide, x + .24, cy, w - .4, .8, [[(c["big"], {"color": col, "glow": col})]], size=50, bold=True,
                     font=HEAD, spacing=.9, name=f"card {k + 1} number")
            items.append((b, "grow"))
            cy += .85
        else:
            d = oval(slide, x + .26, cy, .2, col, name=f"card {k + 1} dot")
            glow(d, col, 10, .6)
            items.append((d, "grow"))
            cy += .42
        t1 = text(slide, x + .24, cy, w - .45, .35, c["title"], size=17, bold=True, name=f"card {k + 1} title")
        t2 = text(slide, x + .24, cy + .42, w - .45, h - (cy - y) - .55, c["text"], size=12.5, color=SOFT, spacing=1.35,
                  name=f"card {k + 1} text")
        items += [(t1, "grow"), (t2, "grow")]
        ctx["clicks"].append(items)
    if s.get("formula"):
        fy = y + h + .45
        f1 = text(slide, P, fy, 4.6, .7, s["formula"], size=34, bold=True, font=HEAD, anchor=MSO_ANCHOR.MIDDLE,
                  name="formula")
        f2 = text(slide, P + 5.0, fy - .05, CW - 5.0, .85, s["formulaNote"], size=17, color=SOFT, spacing=1.3,
                  anchor=MSO_ANCHOR.MIDDLE, name="formula note")
        ctx["clicks"].append([(f1, "rise"), (f2, "rise")])


def L_chart(slide, ctx, s):
    y = head(slide, ctx, s, title_size=36, w=CW)
    bx, by, bw = P, y + .05, CW
    k = (bw - .5) / 1600
    bh = 590 * k + .3
    box = rect(slide, bx, by, bw, bh, INK, .55, round_=.3, name="chart box")
    ctx["auto"].append((box, "grow"))
    ox, oy = bx + .25, by + .15
    X = lambda hh: 110 + ((hh - 18 + 24) % 24) * (1440 / 13)
    Yl = lambda l: 520 - l * 34
    sx = lambda v: ox + v * k
    sy = lambda v: oy + v * k
    parts = []
    night = rect(slide, sx(X(23)), sy(40), (X(7) - X(23)) * k, 480 * k, CYAN, .06, name="night band")
    parts.append(night)
    for l in (0, 2, 5, 10):
        g = slide.shapes.add_connector(1, E(sx(110)), E(sy(Yl(l))), E(sx(1550)), E(sy(Yl(l))))
        line(g, MUTE, .75, .25)
        g.name = "grid"
        parts.append(g)
        parts.append(text(slide, sx(0), sy(Yl(l)) - .12, sx(96) - sx(0), .25, f"{l} lux", size=11, color=MUTE,
                          align=PP_ALIGN.RIGHT, name="axis label"))
    for hh in (18, 20, 22, 0, 3, 7):
        parts.append(text(slide, sx(X(hh)) - .4, sy(546), .8, .25, f"{hh:02d}:00", size=11, color=MUTE,
                          align=PP_ALIGN.CENTER, name="time label"))
    # comfortable area (green)
    pts = [(X(18), Yl(10)), (X(23), Yl(10)), (X(23), Yl(2)), (X(7), Yl(2)), (X(7), Yl(0)), (X(18), Yl(0))]
    ff = slide.shapes.build_freeform(E(sx(pts[0][0])), E(sy(pts[0][1])), scale=1.0)
    ff.add_line_segments([(E(sx(a)), E(sy(b))) for a, b in pts[1:]], close=True)
    area = ff.convert_to_shape()
    fill(area, OK, .14)
    line(area, None)
    area.name = "comfortable area"
    parts.append(area)
    cur = slide.shapes.add_connector(1, E(sx(X(23))), E(sy(40)), E(sx(X(23))), E(sy(520)))
    line(cur, CYAN, 1.2, dash=MSO_LINE.DASH)
    cur.name = "curfew"
    parts.append(cur)
    parts.append(text(slide, sx(X(23) + 16), sy(46), 4, .3, "23:00 curfew · lights down", size=13, bold=True,
                      color=CYAN, name="curfew label"))
    parts.append(text(slide, sx(X(18) + 30), sy(Yl(10) + 20), 4, .3, "Comfortable: under 10 lux", size=13,
                      bold=True, color=OK, name="comfort label"))
    parts.append(text(slide, sx(X(3)), sy(Yl(2) - 42), 3, .3, "Sleep: under 2 lux", size=13, bold=True, color=OK,
                      name="sleep label"))
    for p_ in parts:
        ctx["auto"].append((p_, "with"))
    # the limit line draws itself
    lp = [(X(18), Yl(10)), (X(23), Yl(10)), (X(23), Yl(2)), (X(7), Yl(2))]
    ff = slide.shapes.build_freeform(E(sx(lp[0][0])), E(sy(lp[0][1])), scale=1.0)
    ff.add_line_segments([(E(sx(a)), E(sy(b))) for a, b in lp[1:]], close=False)
    lim = ff.convert_to_shape()
    lim.fill.background()
    line(lim, OK, 3.4)
    glow(lim, OK, 6, .6)
    lim.name = "limit line"
    ctx["auto"].append((lim, "wipe"))
    # projection (on click)
    ov = rect(slide, sx(X(23)), sy(Yl(11)), (X(1) - X(23)) * k, (Yl(2) - Yl(11)) * k, BAD, .22, name="over the limit")
    pl = slide.shapes.add_connector(1, E(sx(X(18))), E(sy(Yl(11))), E(sx(X(1))), E(sy(Yl(11))))
    line(pl, BAD, 3.4, dash=MSO_LINE.DASH)
    pl.name = "projection line"
    dot = oval(slide, sx(X(1)) - .075, sy(Yl(11)) - .075, .15, BAD, name="projection dot")
    lab = text(slide, sx(X(1) + 24), sy(Yl(11)) - .16, 5.2, .3,
               "A show at 11 lux until 01:00: over the limit, 5× after 23:00", size=13, bold=True, color=BAD,
               name="projection label")
    ctx["clicks"].append([(ov, "fade"), (pl, "wipe"), (dot, "fade"), (lab, "fade")])
    src = text(slide, P, by + bh + .12, CW, .3, s["note"], size=12, color=MUTE, name="source")
    ctx["auto"].append((src, "rise"))


def L_steps(slide, ctx, s):
    lw = 5.9
    side = 5.3
    vx, vy = SW - P - side, (TOP + BOT) / 2 - side / 2 + .05
    y = 1.0
    y = head(slide, ctx, s, w=lw, title_size=33, title_lines=2, y=y)
    for st in s["steps"]:
        col = VAR.get(st["color"], CYAN)
        n = text(slide, P, y + .02, .75, .55, st["n"], size=29, bold=True, font=HEAD, color=col, name="step " + st["n"])
        t1 = text(slide, P + .85, y, lw - .9, .34, st["title"], size=17, bold=True, name="step title " + st["n"])
        t2 = text(slide, P + .85, y + .36, lw - .9, .7, st["text"], size=16, color=SOFT, spacing=1.3,
                  name="step text " + st["n"])
        ctx["clicks"].append([(n, "left"), (t1, "left"), (t2, "left")])
        y += 1.22
    fr = rect(slide, vx, vy, side, side, "000000", round_=.33, ln=(PINK, 1, .3), name="video frame")
    glow(fr, PINK, 30, .45)
    v = video(slide, ctx, s["video"], vx, vy, side, side)
    ctx["auto"] += [(fr, "grow"), (v, "grow")]


def L_flow(slide, ctx, s):
    head(slide, ctx, s)
    n = len(s["nodes"])
    gap = .19
    w = (CW - (n - 1) * gap) / n
    h = 1.75
    y = 3.05
    wire = picture(slide, BUILD / "wire.png", P + CW * .04, y + h / 2 - .02, CW * .92, .04, name="wire")
    ctx["auto"].append((wire, "wipe_slow"))
    for k, nd in enumerate(s["nodes"]):
        col = VAR.get(nd["color"], CYAN)
        x = P + k * (w + gap)
        box = rect(slide, x, y, w, h, INK2, .85, round_=.28, ln=(LIGHT, .75, .14), name=f"node {k + 1}")
        d = oval(slide, x + .2, y + .28, .18, col, name=f"node {k + 1} dot")
        glow(d, col, 9, .6)
        t1 = text(slide, x + .2, y + .6, w - .35, .35, nd["title"], size=17, bold=True, name=f"node {k + 1} title")
        t2 = text(slide, x + .2, y + 1.0, w - .35, .65, nd["text"], size=12.5, color=SOFT, spacing=1.3,
                  name=f"node {k + 1} text")
        ctx["clicks"].append([(box, "grow"), (d, "grow"), (t1, "grow"), (t2, "grow")])
    if s.get("foot"):
        import re
        parts = re.split(r"</?b>", s["foot"])
        runs = [(t, {"bold": True, "color": CYAN} if i % 2 else {"color": SOFT}) for i, t in enumerate(parts) if t]
        f = text(slide, P, 5.55, CW, .5, [runs], size=17, name="foot")
        ctx["clicks"].append([(f, "rise")])


def L_shot(slide, ctx, s):
    lw = 3.45
    gap = .45
    rx = P + lw + gap
    rw = SW - P - rx
    y = .85
    tsize = 36 if not s.get("items") else 32
    lines = 3 if not s.get("items") else 4
    y = head(slide, ctx, s, w=lw, title_size=tsize, title_lines=lines, y=y)
    for st in s.get("stats", []):
        col = VAR.get(st["color"], CYAN)
        b = text(slide, P, y, lw, .5, st["v"], size=34, bold=True, font=HEAD, color=col, spacing=.95, name="stat " + st["v"])
        l = text(slide, P, y + .5, lw, .32, st["l"], size=16, color=SOFT, name="stat label " + st["l"])
        ctx["clicks"].append([(b, "left"), (l, "left")])
        y += 1.0
    for it in s.get("items", []):
        col = VAR.get(it["color"], CYAN)
        cw_ = .22 + len(it["k"]) * .085
        chip = rect(slide, P, y, cw_, .3, col, round_=.15, name="chip " + it["k"])
        ct = text(slide, P, y, cw_, .3, it["k"], size=11.5, bold=True, color=INK, align=PP_ALIGN.CENTER,
                  anchor=MSO_ANCHOR.MIDDLE, name="chip text " + it["k"])
        tt = text(slide, P + cw_ + .12, y + .02, lw - cw_ - .1, .5, it["text"], size=12, color=SOFT, spacing=1.25,
                  name="item " + it["k"])
        ctx["clicks"].append([(chip, "left"), (ct, "left"), (tt, "left")])
        y += .55
    if s.get("note"):
        nt = text(slide, P, y + .1, lw, .9, s["note"], size=12, color=MUTE, spacing=1.3, name="note")
        ctx["clicks"].append([(nt, "rise")])
    maxh = 5.4
    if s.get("video"):
        vw, vh, _ = vinfo(s["video"])
        ar = vw / vh
        w = min(rw, maxh * ar)
        h = w / ar
        x, yy = rx + (rw - w) / 2, (TOP + BOT) / 2 - h / 2 + .05
        fr = rect(slide, x, yy, w, h, "000000", round_=.25, name="frame")
        shadow(fr)
        glow(fr, CYAN, 18, .3)
        v = video(slide, ctx, s["video"], x, yy, w, h, name_="street video")
        ctx["auto"] += [(fr, "grow"), (v, "grow")]
    else:
        im = Image.open(WEB / s["image"])
        ar = im.width / im.height
        pad = .16 if s.get("paper") else 0
        w = min(rw, (maxh - 2 * pad) * ar + 2 * pad)
        h = (w - 2 * pad) / ar + 2 * pad
        x, yy = rx + (rw - w) / 2, (TOP + BOT) / 2 - h / 2 + .05
        fr = rect(slide, x, yy, w, h, LIGHT if pad else "000000", round_=.25, name="frame")
        shadow(fr)
        glow(fr, CYAN, 18, .3)
        pic = picture(slide, WEB / s["image"], x + pad, yy + pad, w - 2 * pad, h - 2 * pad, name="screenshot")
        ctx["auto"] += [(fr, "grow"), (pic, "grow")]


def L_windows(slide, ctx, s):
    head(slide, ctx, s, title_lines=1, title_size=40, w=CW)
    B = [[0, 12, [1.5, 5.5, 9.5]], [13, 8, [1.5, 5.5]], [22, 10, [2, 6.5]]]
    F = [3.5, 6.7, 9.9, 13.1]
    sc, H = 30, 560
    lux = lambda x, z: 7.69 * (100 / ((x - 13) ** 2 + (z + 0.9 - 9) ** 2 + 100)) ** 1.6
    col = lambda e, l: OK if e < .7 * l else (WARN if e < l else BAD)
    bw = 6.9
    k = bw / 980
    ox, oy = P + 10 * k, 1.95
    sx = lambda v: ox + v * k
    sy = lambda v: oy + v * k
    parts = []
    for x0, w, _ in B:
        b = rect(slide, sx(x0 * sc), sy(H - 18 * sc), w * sc * k, 18 * sc * k, "1C1830", ln=("3A3550", 1.2),
                 name="building")
        parts.append(b)
    parts.append(rect(slide, sx(-10), sy(H), 980 * k, 6 * k, "3A3550", name="ground"))
    ev, ni = [], []
    for x0, w, xs in B:
        for z in F:
            for xr in xs:
                x = x0 + xr
                e = lux(x, z)
                X, Y = sx(x * sc - 18), sy(H - (z + 1.8) * sc)
                parts.append(rect(slide, X, Y, 36 * k, 54 * k, "2E2A42", round_=.04, name="window"))
                for lst, l, tag in ((ev, 10, "evening"), (ni, 2, "night")):
                    c = col(e, l)
                    r = rect(slide, X, Y, 36 * k, 54 * k, c, round_=.04, name=f"window {tag}")
                    glow(r, c, 5, .45)
                    lst.append(r)
    for p_ in parts:
        ctx["auto"].append((p_, "with"))
    cx = P + bw + .55
    cw_ = SW - P - cx
    lg = []
    for i, (c, t) in enumerate(((OK, "Green · under 70% of the limit"), (WARN, "Yellow · close to the limit"),
                                (BAD, "Red · over the limit"))):
        yy = 2.2 + i * .34
        lg.append(rect(slide, cx, yy + .04, .17, .17, c, round_=.03, name="legend swatch"))
        lg.append(text(slide, cx + .3, yy, cw_ - .3, .28, t, size=12.5, color=SOFT, name="legend " + t))
    for p_ in lg:
        ctx["auto"].append((p_, "rise"))
    y = 3.45
    for f, wins in zip(s["facts"], (ev, ni)):
        c = VAR.get(f["color"], OK)
        ln = slide.shapes.add_connector(1, E(cx), E(y), E(cx + cw_), E(y))
        line(ln, LIGHT, .75, .16)
        ln.name = "fact line"
        t1 = text(slide, cx, y + .2, cw_, .35, f["title"], size=17, bold=True, color=c, name="fact " + f["paint"])
        t2 = text(slide, cx, y + .58, cw_, .75, f["text"], size=16, color=SOFT, spacing=1.3, name="fact text " + f["paint"])
        ctx["clicks"].append([(ln, "left"), (t1, "left"), (t2, "left")] + [(w, "fadeq") for w in wins])
        y += 1.45


def L_live(slide, ctx, s):
    y = head(slide, ctx, s, title_lines=1)
    gap = .27
    w = (CW - gap) / 2
    h1 = 2.1
    y1 = y - .05
    clips = [("our_original", "Us, in front of the camera", "cover"),
             ("our_led", "The same moment on the LED wall", "cover")]
    for k, (name, cap, fit) in enumerate(clips):
        x = P + k * (w + gap)
        fr = rect(slide, x, y1, w, h1, "000000", round_=.2, ln=(LIGHT, .75, .12), name=f"clip {k + 1} frame")
        if k == 1:
            glow(fr, PINK, 24, .45)
        v = video(slide, ctx, name, x, y1, w, h1, name_=f"clip {k + 1} video")
        fd = picture(slide, BUILD / "caption85.png", x, y1 + h1 - .55, w, .55, name=f"clip {k + 1} fade")
        bd = oval(slide, x + .16, y1 + h1 - .38, .22, PINK, name=f"clip {k + 1} badge")
        bn = text(slide, x + .16, y1 + h1 - .38, .22, .22, str(k + 1), size=9, bold=True, align=PP_ALIGN.CENTER,
                  anchor=MSO_ANCHOR.MIDDLE, name=f"clip {k + 1} number")
        ct = text(slide, x + .48, y1 + h1 - .4, w - .6, .27, cap, size=12.5, anchor=MSO_ANCHOR.MIDDLE,
                  name=f"clip {k + 1} caption")
        ctx["clicks"].append([(fr, "grow"), (v, "grow"), (fd, "grow"), (bd, "grow"), (bn, "grow"), (ct, "grow")])
    y2 = y1 + h1 + .14
    h2 = 2.0
    fr = rect(slide, P, y2, w, h2 + .38, "0B0A14", round_=.2, ln=(LIGHT, .75, .12), name="clip 3 frame")
    v = video(slide, ctx, "our_laptop", P, y2, w, h2, fit="contain", name_="clip 3 video")
    bd = oval(slide, P + .16, y2 + h2 + .08, .22, PINK, name="clip 3 badge")
    bn = text(slide, P + .16, y2 + h2 + .08, .22, .22, "3", size=9, bold=True, align=PP_ALIGN.CENTER,
              anchor=MSO_ANCHOR.MIDDLE, name="clip 3 number")
    ct = text(slide, P + .48, y2 + h2 + .06, w - .6, .27, "Our laptop: tracking → LED show → Rhino", size=12.5,
              anchor=MSO_ANCHOR.MIDDLE, name="clip 3 caption")
    ctx["clicks"].append([(fr, "grow"), (v, "grow"), (bd, "grow"), (bn, "grow"), (ct, "grow")])
    bx = P + w + gap
    by = y2 + .15
    for b in s["bullets"]:
        t = text(slide, bx, by, w, .6, [[(b["k"] + " ", {"bold": True}), (b["text"], {"color": SOFT})]], size=17,
                 spacing=1.3, name="bullet " + b["k"])
        ctx["auto"].append((t, "left"))
        by += .82


def L_close(slide, ctx, s):
    y = 2.35
    t = text(slide, 0, y, SW, 1.1, s["title"], size=71, bold=True, font=HEAD, align=PP_ALIGN.CENTER, spacing=.9,
             name="title")
    tg = text(slide, 0, y + 1.3, SW, .45, s["line"], size=21, color=SOFT, align=PP_ALIGN.CENTER, name="tagline")
    lk = text(slide, 0, y + 2.0, SW, .38, [[(s["link"].replace("https://", ""), {"color": CYAN, "link": s["link"]})]],
              size=17, align=PP_ALIGN.CENTER, name="link")
    nm = text(slide, 0, y + 2.6, SW, .3, s["names"], size=12, color=MUTE, align=PP_ALIGN.CENTER, spc=1, name="names")
    ctx["auto"] += [(t, "rise"), (tg, "rise"), (lk, "rise"), (nm, "rise")]


LAYOUTS = {"hero": L_hero, "statement": L_statement, "tiles": L_tiles, "rows": L_rows, "cards": L_cards,
           "chart": L_chart, "steps": L_steps, "flow": L_flow, "shot": L_shot, "windows": L_windows,
           "live": L_live, "close": L_close}


# ------------------------------------------------------------------ animation + video timing XML
class Timing:
    def __init__(self):
        self.id = 2

    def nid(self):
        self.id += 1
        return self.id

    def tgt(self, spid):
        return f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'

    def effect(self, spid, kind, node, delay):
        """One entrance effect, web-style: fade + move (+ scale)."""
        dur = {"wipe": 1600, "wipe_slow": 2600, "fadeq": 600}.get(kind, 900)
        i = self.nid
        tgt = self.tgt(spid)
        bh = []
        bh.append(f'<p:set><p:cBhvr><p:cTn id="{i()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tgt}'
                  f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>')
        if kind in ("wipe", "wipe_slow"):
            preset, sub = 22, 8
            bh.append(f'<p:animEffect transition="in" filter="wipe(left)"><p:cBhvr><p:cTn id="{i()}" dur="{dur}" decel="100000"/>{tgt}</p:cBhvr></p:animEffect>')
        else:
            preset, sub = 10, 0
            bh.append(f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{i()}" dur="{dur}"/>{tgt}</p:cBhvr></p:animEffect>')

            def anim(attr, frm):
                return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{i()}" dur="{dur}" decel="100000" fill="hold"/>{tgt}'
                        f'<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>'
                        f'<p:tav tm="0"><p:val><p:strVal val="{frm}"/></p:val></p:tav>'
                        f'<p:tav tm="100000"><p:val><p:strVal val="#{attr}"/></p:val></p:tav></p:tavLst></p:anim>')
            if kind == "rise":
                bh.append(anim("ppt_y", "#ppt_y+0.03"))
            elif kind == "left":
                bh.append(anim("ppt_x", "#ppt_x-0.035"))
            elif kind == "grow":
                bh.append(anim("ppt_w", "#ppt_w*0.9"))
                bh.append(anim("ppt_h", "#ppt_h*0.9"))
        return (f'<p:par><p:cTn id="{i()}" presetID="{preset}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" nodeType="{node}">'
                f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{"".join(bh)}</p:childTnLst></p:cTn></p:par>')

    def play(self, spid, dur):
        i = self.nid
        return (f'<p:par><p:cTn id="{i()}" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="withEffect">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:cmd type="call" cmd="playFrom(0.0)">'
                f'<p:cBhvr><p:cTn id="{i()}" dur="{dur}" fill="hold"/>{self.tgt(spid)}</p:cBhvr></p:cmd></p:childTnLst></p:cTn></p:par>')

    def group(self, inner, click):
        i = self.nid
        outer = i()
        cond = '<p:cond delay="indefinite"/>' if click else '<p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
        return (f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst>{cond}</p:stCondLst><p:childTnLst>'
                f'<p:par><p:cTn id="{i()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'{"".join(inner)}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')


def write_timing(slide, ctx):
    sld = slide._element
    for old in sld.findall(qn("p:timing")):
        sld.remove(old)
    T = Timing()
    groups = []
    # slide start: play all videos + auto reveals (staggered like the web)
    # videos that appear on a click start playing on that click (else PowerPoint shows them from the start)
    on_click = {shp.shape_id for step in ctx["clicks"] for shp, _ in step}
    dur = {v.shape_id: d for v, d in ctx["videos"]}
    inner = [T.play(v.shape_id, d) for v, d in ctx["videos"] if v.shape_id not in on_click]
    first = True
    t = 250
    for shp, kind in ctx["auto"]:
        node = "withEffect"
        if kind == "with":           # static parts that come with the previous element
            inner.append(T.effect(shp.shape_id, "fade", node, max(0, t - 220)))
            continue
        inner.append(T.effect(shp.shape_id, kind, node, t))
        t += 220
    groups.append(T.group(inner, click=False))
    for step in ctx["clicks"]:
        inner = []
        for j, (shp, kind) in enumerate(step):
            node = "clickEffect" if j == 0 else "withEffect"
            delay = 0 if kind == "fadeq" else min(j, 3) * 60
            inner.append(T.effect(shp.shape_id, "fade" if kind == "fadeq" else kind, node, delay))
        inner += [T.play(shp.shape_id, dur[shp.shape_id]) for shp, _ in step if shp.shape_id in dur]
        groups.append(T.group(inner, click=True))
    medias = "".join(
        f'<p:video><p:cMediaNode vol="80000" mute="1"><p:cTn id="{T.nid()}" repeatCount="indefinite" fill="hold">'
        f'<p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>{T.tgt(v.shape_id)}</p:cMediaNode></p:video>'
        for v, _ in ctx["videos"])
    animated = {s.shape_id: s for s, _ in ctx["auto"]}
    for step in ctx["clicks"]:
        for s, _ in step:
            animated[s.shape_id] = s
    bld = "".join(f'<p:bldP spid="{sid}" grpId="0" animBg="1"/>' for sid, s in animated.items()
                  if s._element.tag == qn("p:sp"))
    xml = (f'<p:timing xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
           f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{"".join(groups)}</p:childTnLst></p:cTn>'
           f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
           f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
           f'{medias}</p:childTnLst></p:cTn></p:par></p:tnLst>'
           + (f'<p:bldLst>{bld}</p:bldLst>' if bld else '') + '</p:timing>')
    timing = etree.fromstring(xml)
    # transition (cross-fade like the web), then timing, before extLst
    trans = etree.fromstring(f'<p:transition xmlns:p="{NS["p"]}" spd="slow"><p:fade/></p:transition>')
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    anchor = sld.find(qn("p:clrMapOvr"))
    if anchor is None:
        anchor = sld.find(qn("p:cSld"))
    anchor.addnext(trans)
    trans.addnext(timing)


# ------------------------------------------------------------------ main
def main():
    make_images()
    deck = json.loads((WEB / "slides.json").read_text(encoding="utf-8"))
    prs = Presentation()
    prs.slide_width, prs.slide_height = E(SW), E(SH)
    prs.core_properties.title = "Lux Map Simulator – Pitch"
    prs.core_properties.author = "Samiha Abeda Nur, Kazuko Nakao, Daria Basha"
    n = len(deck["slides"])
    only = os.environ.get("PPTX_ONLY")              # testing: "3,5" builds only those slides
    mode = os.environ.get("PPTX_TIMING", "all")     # testing: none / trans / all
    for i, s in enumerate(deck["slides"]):
        if only and str(i + 1) not in only.split(","):
            continue
        slide, ctx = frame(prs, s, i, n)
        LAYOUTS[s["layout"]](slide, ctx, s)
        if mode == "none":
            continue
        if mode == "trans":
            ctx["auto"], ctx["clicks"] = [], []
        write_timing(slide, ctx)
    theme = prs.slide_master.part.part_related_by(
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme")
    tx = etree.fromstring(theme.blob)
    for tag in ("a:hlink", "a:folHlink"):
        for el in tx.iter(qn(tag)):
            for c in list(el):
                el.remove(c)
            etree.SubElement(el, qn("a:srgbClr")).set("val", CYAN)
    theme._blob = etree.tostring(tx, xml_declaration=True, encoding="UTF-8", standalone=True)
    prs.save(OUT)
    print("saved", OUT, "%.1f MB" % (OUT.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
