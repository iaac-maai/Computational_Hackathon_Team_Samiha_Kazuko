"""Night street video for the pitch (slide 10).

Takes the Rhino street view (media/street/street_day.jpg), turns it into night, plays our LED
simulation video on the facade, colours every neighbour window green / yellow / red from the lux
it receives (screen brightness / distance^2, every frame).

    .venv/Scripts/python.exe presentation/pitch/make_street_night.py
"""
import subprocess
from pathlib import Path

import cv2
import numpy as np
import imageio_ffmpeg

HERE = Path(__file__).parent
SRC = HERE / "media" / "street" / "street_day.jpg"
SIM = HERE / "web" / "assets" / "video" / "our_demo.mp4"
OUT = HERE / "web" / "assets" / "video" / "street_night.mp4"

# LED screen on the left facade (image pixels): top-left, top-right, bottom-right, bottom-left
QUAD = np.float32([[78, 26], [186, 300], [178, 585], [36, 650]])
# every neighbour window on the right facade (image pixels, inside the frame), marked by hand
R = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
WINDOWS = [
    # ground floor
    R(360, 510, 372, 548), R(378, 509, 392, 555), R(403, 512, 417, 562), R(435, 512, 455, 575),
    R(500, 510, 522, 590), R(593, 505, 637, 595), [(790, 510), (905, 510), (925, 700), (805, 700)],
    # first floor
    R(387, 425, 395, 450), R(400, 421, 411, 453), R(427, 413, 445, 458), R(490, 375, 518, 445),
    R(575, 320, 612, 415), [(752, 250), (836, 217), (865, 367), (765, 375)],
    # second floor
    R(393, 262, 403, 295), R(419, 216, 440, 268), R(485, 245, 505, 300), R(562, 150, 595, 235),
    [(726, 0), (806, 0), (812, 72), (732, 78)],
    # third floor
    R(476, 128, 496, 184), R(550, 25, 585, 105),
]
VP = (262, 560)            # vanishing point of the street
FPS = 30


def masks(img):
    f = img.astype(np.float32)
    b, g, r = f[..., 0], f[..., 1], f[..., 2]
    mx, mn = f.max(2), f.min(2)
    sat = (mx - mn) / (mx + 1)
    warm = (r > 150) & (r > g + 10) & (g > b + 25)                     # bulbs, lanterns, cornice gold
    bulbs = warm & (r > 200) & (g > 150)
    sky = (sat < .08) & (mx > 150) & (np.arange(img.shape[0])[:, None] < 560)
    sky &= np.arange(img.shape[1])[None, :] > 150
    sky &= np.arange(img.shape[1])[None, :] < 470
    win = (r > 45) & (r > 2.0 * g) & (r > 1.5 * b)                # the red window panels
    beige = (r > 120) & (abs(r - g) < 35) & (g > b - 5) & (sat < .3)     # cornice / frames
    return warm, bulbs, sky, win, beige


FACADE_VP = (243.5, 508.0)   # where the facade lines of the right building meet (fitted from its edges)


VERT_VP = (297.0, -2587.0)   # where the (slightly leaning) vertical edges meet, high above


def _line(p, q):
    return np.cross([p[0], p[1], 1.0], [q[0], q[1], 1.0])


def _meet(l1, l2):
    x = np.cross(l1, l2)
    return x[:2] / x[2]


def perspective(poly):
    """Window as the facade sees it: sides point at VERT_VP, top and bottom at FACADE_VP."""
    p = np.float32(poly)
    x0, x1 = p[:, 0].min(), p[:, 0].max()
    ys = np.sort(p[:, 1])
    yt, yb = ys[:2].mean(), ys[2:].mean()
    xm, ym = (x0 + x1) / 2, (yt + yb) / 2
    left, right = _line(VERT_VP, (x0, ym)), _line(VERT_VP, (x1, ym))
    top, bot = _line(FACADE_VP, (xm, yt)), _line(FACADE_VP, (xm, yb))
    return np.int32([_meet(top, left), _meet(top, right), _meet(bot, right), _meet(bot, left)])


def window_list(shape):
    lab = np.zeros(shape, np.int32)
    ws = []
    for i, poly in enumerate(WINDOWS, 1):
        pts = perspective(poly)
        cv2.fillPoly(lab, [pts], i)
        ws.append((i, pts.mean(0)))
    return lab, ws


# ------------------------------------------------------------------ people
class Person:
    def __init__(self, rng, kind):
        self.kind = kind
        self.rng = rng
        self.reset(first=True)

    def reset(self, first=False):
        r = self.rng
        self.lane = r.uniform(-.35, .95) if self.kind != "photo" else r.uniform(.15, .55)
        self.z = r.uniform(.1, .7) if first else (r.choice([.06, .72]))
        self.dir = r.choice([-1, 1]) if self.kind != "photo" else 0
        if not first:
            self.dir = 1 if self.z < .5 else -1
        sp = {"walk": .045, "bike": .12, "photo": 0}[self.kind]
        self.v = sp * r.uniform(.8, 1.2)
        self.phase = r.uniform(0, 6.28)
        self.col = np.array(r.choice([[22, 20, 28], [40, 22, 30], [28, 30, 46], [26, 26, 26], [50, 40, 70]]), np.float32)
        self.flash = 0

    def step(self, dt):
        # move in depth (perspective): faster when close
        self.z += self.dir * self.v * dt * (.4 + self.z)
        self.phase += dt * (9 if self.kind == "walk" else 6)
        if self.z < .05 or self.z > .74:
            self.reset()
        if self.kind == "photo":
            self.flash = 1.0 if self.rng.random() < .012 else self.flash * .6

    def place(self, W, H):
        y = VP[1] + (H - VP[1]) * self.z
        x = VP[0] + self.lane * 260 * self.z
        s = 10 + 230 * self.z ** 1.15     # body height in px
        return x, y, s

    def draw(self, img, light, W, H):
        x, y, s = self.place(W, H)
        if s < 10:
            return
        c = tuple(float(v) for v in self.col)
        rim = tuple(float(v) for v in light)      # light from the screen on the left side
        t = self.phase
        if self.kind == "bike":
            wr = s * .18
            w1, w2 = (x - s * .28, y - wr), (x + s * .28, y - wr)
            for w in (w1, w2):
                cv2.circle(img, (int(w[0]), int(w[1])), int(wr), (60, 60, 70), max(1, int(s * .02)), cv2.LINE_AA)
            seat = (x - s * .05, y - s * .52)
            cv2.line(img, (int(w1[0]), int(w1[1])), (int(seat[0]), int(seat[1])), (70, 70, 80), max(1, int(s * .02)), cv2.LINE_AA)
            cv2.line(img, (int(seat[0]), int(seat[1])), (int(w2[0]), int(w2[1])), (70, 70, 80), max(1, int(s * .02)), cv2.LINE_AA)
            hip, sh, head = (x - s * .05, y - s * .55), (x + s * .1, y - s * .85), (x + s * .14, y - s * .97)
            foot = (x + np.cos(t) * s * .1, y - wr + np.sin(t) * s * .1)
            self._limb(img, hip, foot, s, c)
            self._limb(img, sh, (x + s * .3, y - s * .62), s, c)
            self._limb(img, hip, sh, s * 1.6, c)
            cv2.circle(img, (int(head[0]), int(head[1])), max(2, int(s * .07)), c, -1, cv2.LINE_AA)
            cv2.circle(img, (int(head[0] - s * .02), int(head[1])), max(2, int(s * .07)), rim, 1, cv2.LINE_AA)
            # bike light
            cv2.circle(img, (int(x + s * .3), int(y - s * .45)), max(1, int(s * .02)), (200, 240, 255), -1, cv2.LINE_AA)
            return
        sw = np.sin(t) * (.16 if self.kind == "walk" else 0)
        hip = (x, y - s * .5)
        sh = (x, y - s * .82)
        head = (x, y - s * .93)
        self._limb(img, hip, (x - sw * s * .6, y), s * 1.15, c)
        self._limb(img, hip, (x + sw * s * .6, y), s * 1.15, c)
        torso = np.int32([[x - s * .11, sh[1]], [x + s * .11, sh[1]], [x + s * .08, hip[1] + s * .04], [x - s * .08, hip[1] + s * .04]])
        cv2.fillConvexPoly(img, torso, c, cv2.LINE_AA)
        if self.kind == "photo":   # arms up holding a phone towards the facade
            ph = (x - s * .2, y - s * .9)
            self._limb(img, sh, ph, s, c)
            self._limb(img, (sh[0] + s * .03, sh[1]), ph, s, c)
            cv2.rectangle(img, (int(ph[0] - s * .04), int(ph[1] - s * .06)), (int(ph[0] + s * .01), int(ph[1] + s * .02)),
                          (230, 230, 255) if self.flash > .3 else (120, 140, 160), -1)
            if self.flash > .05:
                cv2.circle(img, (int(ph[0]), int(ph[1])), int(s * .5 * self.flash), (255, 255, 255), -1, cv2.LINE_AA)
        else:
            self._limb(img, (x + s * .1, sh[1] + s * .02), (x + s * .12 + sw * s * .5, y - s * .45), s * .9, c)
            self._limb(img, (x - s * .1, sh[1] + s * .02), (x - s * .12 - sw * s * .5, y - s * .45), s * .9, c)
        cv2.circle(img, (int(head[0]), int(head[1])), max(2, int(s * .075)), c, -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(head[0]), int(head[1])), (max(2, int(s * .075)),) * 2, 0, 120, 240, rim, max(1, int(s * .015)), cv2.LINE_AA)
        cv2.line(img, (int(x - s * .11), int(sh[1])), (int(x - s * .08), int(hip[1])), tuple(v * .5 for v in rim), max(1, int(s * .012)), cv2.LINE_AA)

    @staticmethod
    def _limb(img, a, b, s, c):
        cv2.line(img, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), c, max(2, int(s * .065)), cv2.LINE_AA)


def main():
    day = cv2.imread(str(SRC))
    H, W = day.shape[:2]
    H -= H % 2
    W -= W % 2
    day = day[:H, :W]
    warm, bulbs, sky, win, beige = masks(day)
    lab, wins = window_list((H, W))
    rng = np.random.default_rng(4)

    # ---- night base: dark blue, sky with stars, warm lights stay
    f = day.astype(np.float32) / 255
    night = f * np.array([.42, .30, .26], np.float32) * .75
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    skyc = np.array([.16, .06, .03], np.float32) * (1 - yy) + np.array([.28, .12, .07], np.float32) * yy
    skym = cv2.GaussianBlur(sky.astype(np.float32), (0, 0), 1.5)[..., None]
    night = night * (1 - skym) + skyc * skym
    st = np.zeros((H, W), np.float32)
    sx, sy = rng.integers(0, W, 160), rng.integers(0, H // 2, 160)
    st[sy, sx] = rng.uniform(.3, 1, 160)
    night += (st * sky)[..., None] * .8
    keepw = cv2.GaussianBlur(warm.astype(np.float32), (0, 0), .8)[..., None]
    night = night * (1 - keepw) + f * np.array([.75, .95, 1.1], np.float32) * keepw
    glow = cv2.GaussianBlur(bulbs.astype(np.float32), (0, 0), 6)[..., None] * np.array([.25, .55, .9], np.float32)
    glow += cv2.GaussianBlur(bulbs.astype(np.float32), (0, 0), 18)[..., None] * np.array([.10, .25, .45], np.float32)
    night += glow
    # street lamps cast warm pools on the ground
    for lx, ly in ((215, 575), (605, 575), (380, 535), (232, 532)):
        d = ((np.arange(W)[None, :] - lx) / 140.) ** 2 + ((np.arange(H)[:, None] - (ly + 120)) / 60.) ** 2
        night += (np.exp(-d) * .12)[..., None] * np.array([.3, .6, 1], np.float32)

    # ---- screen: where the video goes (quad minus things in front: cornice, bulbs)
    qmask = np.zeros((H, W), np.uint8)
    cv2.fillConvexPoly(qmask, QUAD.astype(np.int32), 1)
    front = (warm | beige).astype(np.uint8)
    front = cv2.dilate(front, np.ones((2, 2), np.uint8))
    scr = (qmask & (1 - front)).astype(np.float32)
    scr = cv2.GaussianBlur(scr, (0, 0), .7)[..., None]

    cap = cv2.VideoCapture(str(SIM))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    sw, sh_ = int(cap.get(3)), int(cap.get(4))
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [sw, 0], [sw, sh_], [0, sh_]]), QUAD)

    # window distance to the screen centre -> lux factor (closer = brighter)
    scx, scy = QUAD[:, 0].mean(), QUAD[:, 1].mean()
    wd = {i: max(60.0, float(np.hypot(c[0] - scx, (c[1] - scy) * .6))) for i, c in wins}
    wsmooth = {i: 0.0 for i, _ in wins}
    dmin = min(wd.values()) if wd else 1.0
    K = 15.0 * dmin ** 2 / .22                     # lux = K * brightness / d^2


    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo",
                           "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "slow",
                           "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
    for k in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        warp = cv2.warpPerspective(fr, M, (W, H)).astype(np.float32) / 255
        img = night * (1 - scr) + warp * 1.1 * scr
        # light from the screen spills on the street and the facade opposite
        bright = float(fr.astype(np.float32).mean() / 255)
        tint = fr.reshape(-1, 3).astype(np.float32).mean(0) / 255
        spill = cv2.GaussianBlur(warp * scr, (0, 0), 45)
        img += spill * 1.6
        img += (np.exp(-((np.arange(W)[None, :] - 120) / 260.) ** 2) * (yy[..., 0] > .7))[..., None] * tint * .12 * bright * 3

        # ---- windows: lux ~ brightness / distance^2, green / yellow / red
        wl = np.zeros((H, W, 3), np.float32)
        for i, c in wins:
            lux = K * bright / wd[i] ** 2
            wsmooth[i] = wsmooth[i] * .8 + lux * .2
            v = wsmooth[i]
            col = (60, 220, 90) if v < 7 else ((40, 210, 255) if v < 10 else (60, 60, 255))  # BGR
            wl[lab == i] = np.array(col, np.float32) / 255
        wm = (wl.max(2, keepdims=True) > 0).astype(np.float32)
        img = img * (1 - wm * .85) + wl * .95 * wm
        img += cv2.GaussianBlur(wl, (0, 0), 10) * .8

        # ---- people
        canvas = (np.clip(img, 0, 1) * 255).astype(np.uint8)
        light = (np.clip(tint * 255 * 1.6 + 60, 0, 255))
        out = canvas.astype(np.float32) / 255
        small = cv2.resize(out, (W // 4, H // 4))
        out += .35 * cv2.resize(cv2.GaussianBlur(np.maximum(small - .55, 0), (0, 0), 3), (W, H))
        out = (np.clip(out, 0, 1) * 255).astype(np.uint8)
        ff.stdin.write(out.tobytes())
        if k == n // 2:
            cv2.imwrite(str(OUT.with_suffix(".jpg")), out)
    ff.stdin.close()
    ff.wait()
    print("windows:", len(wins), "frames:", n, "->", OUT)


if __name__ == "__main__":
    main()
