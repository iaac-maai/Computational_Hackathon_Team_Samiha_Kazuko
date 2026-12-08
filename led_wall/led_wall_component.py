# Lux Map Simulator - LED Wall component - Grasshopper Python 3 Script component (Rhino 8).
#
# A grid of LEDs on a vertical wall (XZ plane, look at it in the Front view).
# The look (inspired by "shadow particle" LED installations): the body is a solid
# silhouette of fine twinkling white glitter with a dusty halo, feathery colour
# streams (violet -> pink -> red -> orange) curl off the limbs that MOVE, colourful
# bubbles rise over a dark navy wall and flash before they fade, and a blue light
# band floats above the bottom.
#
# Body source:
#   - nothing connected to `body`  -> a built-in ballet dancer (an elongated human
#                                     silhouette dancing 4 slow ballet phrases)
#   - curves connected to `body`   -> your own curves from Rhino (draw them in the
#                                     Front view, then move them with Gumball)
#
# Inputs (all have sliders on the canvas):
#   run       True = animate, False = pause
#   speed     animation speed
#   width     wall width  (model units, e.g. m)
#   height    wall height
#   spacing   distance between LEDs (smaller = more LEDs, slower)
#   glow      reach of the glitter dust around the body (m)
#   sparkle   how many stream particles are born per frame (more when you move fast)
#   hue       start colour of the streams (0..1 around the colour wheel, 0.83 = violet)
#   trail     how long the body leaves an after-image (0 = none, 0.95 = long)
#   body      optional curves (list)
#   webcam    True = listen to webcam/body_tracker.py (UDP port 6000);
#             your body from the camera replaces the dancer
#
# Outputs:
#   info      text summary
#   leds      LED points (for baking / later steps)
#   colors    one colour per LED (same order as leds)
import math
import random
import time

import System
import Rhino
import Rhino.Geometry as rg
import Grasshopper
import scriptcontext as sc

# ---------------------------------------------------------------- the look
# Change these numbers to tune the effect (no new sliders needed).
STAR_DENSITY = 0.07      # share of LEDs that are twinkling bokeh dots (0 = none)
STAR_LEVEL = 1.0         # bokeh bubble brightness (0..1)
STAR_BIG = 0.5           # share of bokeh dots that are a soft "+" of 5 LEDs
GLINT_SHARE = 0.45       # share of bubbles that flash ("shine") once before they fade away
GLINT_TIME = 0.6         # how long a flash lasts (s)
MASK_LO, MASK_HI = 0.2, 0.6   # webcam outline: LEDs fade in between these mask values
BAND_Z = 0.17            # height of the blue light band's centre (share of the wall height)
FLOOR_HEIGHT = 0.35      # thickness of the blue light band's soft glow (m, 0 = no band)
FLOOR_LEVEL = 1.0        # brightness of the blue light band
BAND_SWELL = 1.3         # how much the band's thickness changes along it, in waves (0 = even)
SEA_GLINTS = 0.6         # sunlight-on-water sparkles on the band (0 = none)
FLOOR_HUE = 0.62         # colour of the floor line (0.62 = blue)
LAMP_SPACING = 0.45      # distance between the brighter lamps on the floor line (m)
GLITTER = 0.3            # how much the body twinkles (0 = flat white)
SHADE_MIN = 0.35         # brightness of the body's shadow side (1 = flat, no 3D shading)
DEPTH = 0.6              # how much near and far particles differ (0 = all the same)
DUST = 0.55              # how dense the dust halo is (0 = no dust)
FLOW = 0.9               # how strongly the streams curl (0 = straight lines)
RISE = 0.12              # how much the streams float upwards (negative = fall)
PARTICLE_LIFE = 1.6      # seconds a stream particle lives
STREAM_TRAIL = 0.75      # how long a stream particle leaves a streak (0..0.95)
STREAM_SHIFT = 0.2       # colour change along a stream (violet -> pink -> red)
RAINBOW = 0.2            # how much the colour changes across the wall (0 = one colour)
MOVE_TIME = 18.0         # how long one ballet phrase lasts (about 9 s at speed 1)
WALK_TIME = 16.0         # how long the dancer takes to cross the wall once (end to end)
MAX_PARTICLES = 1800

# bokeh colours: (hue, saturation, weight) - white, light blue, blue, violet, orange, red
# (keep the first indented line of this file at 4 spaces: Grasshopper reads the indent size from it)
BOKEH = [
    (0.60, 0.08, 4), (0.56, 0.45, 3), (0.64, 0.8, 3), (0.78, 0.6, 2),
    (0.07, 0.75, 1.2), (0.98, 0.7, 0.8)]
BUBBLE_RISE = 0.06       # how fast the bokeh bubbles rise (share of wall height per second)
BUBBLE_TOP = 1.0         # height (share of the wall) where a bubble has faded away
# big glows ("blooms"): now and then a light swells up on the blue band, very bright,
# then sinks below it and fades away at the bottom of the wall
BLOOM_RATE = 0.5         # how many new glows per second (on average) while there is room
MAX_BLOOMS = 2           # at most this many glows at the same time
BLOOM_SIZE = 0.09        # radius of a full glow (share of the wall height)
BLOOM_FALL = 0.035       # how fast a glow sinks (share of wall height per second; slower = fades longer)
BLOOM_FLASH = 0.3        # seconds of the quick bright flash when a glow appears
BLOOM_FLICKER = 0.5      # how much a glow flickers (0 = steady, 1 = strong)


def _new_bubble(rnd, W, H, z):
    """A bokeh bubble at height z. Big (near) bubbles are brighter and rise faster."""
    h, s_, _w = rnd.choices(BOKEH, weights=[b[2] for b in BOKEH])[0]
    big = rnd.random() < STAR_BIG
    # glint: the height (share of its path) where this bubble flashes, or -1 = never
    glint = rnd.uniform(0.55, 0.9) if rnd.random() < GLINT_SHARE else -1.0
    return [rnd.uniform(0, W), z, h, s_, rnd.uniform(0, 6.3), rnd.uniform(0.8, 3.0), big,
            rnd.uniform(0.7, 1.0) if big else rnd.uniform(0.45, 0.85),
            BUBBLE_RISE * rnd.uniform(0.5, 1.0) * (1.6 if big else 1.0), glint]


def _new_bloom(rnd, W, H):
    """A glow on the blue band =
    [x, z, hue, saturation, age, flash time, full radius, drift, flicker phase]."""
    if rnd.random() < 0.65:
        h, s_ = rnd.uniform(0.04, 0.09), 0.85         # mostly a warm orange glow, like a lamp
    else:
        h, s_, _w = rnd.choices(BOKEH, weights=[b[2] for b in BOKEH])[0]
    z = (BAND_Z + rnd.uniform(-0.02, 0.05)) * H      # on (or just above) the band
    return [rnd.uniform(0.08, 0.92) * W, z, h, s_, 0.0, BLOOM_FLASH * rnd.uniform(0.8, 1.3),
            BLOOM_SIZE * H * rnd.uniform(0.7, 1.3), rnd.uniform(-0.03, 0.03) * H,
            rnd.uniform(0.0, 100.0)]


def _rgb(h, s, v):
    """HSV (0..1) -> (r, g, b) tuple of 0..255. Plain Python (no .NET objects):
    it is called thousands of times per frame, and .NET calls are slow."""
    v = 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)
    s = 0.0 if s < 0.0 else (1.0 if s > 1.0 else s)
    h = h % 1.0
    i = int(h * 6.0)
    f = h * 6.0 - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    i %= 6
    if i == 0:
        r, g, b = v, t, p
    elif i == 1:
        r, g, b = q, v, p
    elif i == 2:
        r, g, b = p, v, t
    elif i == 3:
        r, g, b = p, q, v
    elif i == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q
    return (int(r * 255), int(g * 255), int(b * 255))


def _seg_dist(px, pz, ax, az, bx, bz):
    """Distance from point P to segment AB (2D, in the wall plane)."""
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-12:
        return math.hypot(px - ax, pz - az)
    t = ((px - ax) * dx + (pz - az) * dz) / L2
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def _seg_closest(px, pz, ax, az, bx, bz):
    """Like _seg_dist, but also returns the offset (ox, oz) from the closest point
    on the segment to P (used to shade the limb as a round tube)."""
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    t = 0.0 if L2 < 1e-12 else ((px - ax) * dx + (pz - az) * dz) / L2
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    ox, oz = px - (ax + t * dx), pz - (az + t * dz)
    return math.hypot(ox, oz), ox, oz


# light that shades the body, coming from the upper left and from the front
_L = (-0.45, 0.5, 0.74)
_n = math.sqrt(sum(c * c for c in _L))
LIGHT = (_L[0] / _n, _L[1] / _n, _L[2] / _n)


# ---------------------------------------------------------------- built-in dancer
# A ballet dancer. Her phrases are written as keyframes over u = 0..1 (one phrase per
# MOVE_TIME); between keyframes the pose eases in and out (smoothstep), which gives
# the sustained, controlled, "weightless" quality of ballet.
#
# A pose is a dict:
#   hLx, hLz, hRx, hRz : hand position relative to the shoulder (x s), x = outwards,
#                        z = up, in the torso's frame. The elbow is found by
#                        2-bone IK and always bends outwards -> softly rounded arms.
#   legL/legR, shinL/shinR : thigh and shin angle from "straight down", turning outwards
#   ptL/ptR   : 0 = flat foot (turned out), 1 = pointed foot (on the toes = relevé)
#   lean, tilt: torso and head lean (radians); lift: float up from the floor (x s)
#   spin      : turn around her own axis (radians); shown as the silhouette narrowing

# arm positions of classical ballet (hand relative to the shoulder, x s)
BAS = (-0.02, -0.59)          # bras bas: arms low, softly rounded in front of the hips
FIRST = (-0.15, -0.45)        # first position: a soft oval in front of the body
HAUT = (-0.08, 0.50)          # fifth / en haut: rounded above the head
SECOND = (0.52, -0.10)        # second position: open to the side
HIGH_DIAG = (0.30, 0.50)      # raised diagonal (arabesque arm)


def _ease(x):
    x = 0.0 if x < 0 else (1.0 if x > 1 else x)
    return x * x * (3 - 2 * x)


_smooth = _ease


def _key(u, keys):
    """Keyframe value at u. keys = [(u0, value), ...] sorted by u; value is a number
    or a tuple. Between keys the value eases in and out."""
    if u <= keys[0][0]:
        return keys[0][1]
    for (u0, a), (u1, b) in zip(keys, keys[1:]):
        if u <= u1:
            f = _ease((u - u0) / (u1 - u0)) if u1 > u0 else 1.0
            if isinstance(a, tuple):
                return tuple(x + (y - x) * f for x, y in zip(a, b))
            return a + (b - a) * f
    return keys[-1][1]


def _arm(u, keys):
    """Hand target at u for arm keyframes. The hand moves on an arc around the
    shoulder (angle and distance are eased, not x and z), so the arm stays long and
    sweeps like a real port de bras instead of folding in on the way."""
    pk = [(k, (math.atan2(v[1], v[0]), math.hypot(v[0], v[1]))) for k, v in keys]
    a, r = _key(u, pk)
    return (r * math.cos(a), r * math.sin(a))


def _pose(hL, hR, legL, legR, shinL, shinR, ptL, ptR, lean=0.0, tilt=0.0, lift=0.0, spin=0.0):
    return {"hLx": hL[0], "hLz": hL[1], "hRx": hR[0], "hRz": hR[1],
            "legL": legL, "legR": legR, "shinL": shinL, "shinR": shinR,
            "ptL": ptL, "ptR": ptR, "lean": lean, "tilt": tilt, "lift": lift, "spin": spin}


def _sides(side, work, stand):
    """(left value, right value) when `work` belongs to the working side."""
    return (stand, work) if side > 0 else (work, stand)


def _phrase_adagio(u, t, side):
    """Port de bras: arms flow bas -> first -> en haut -> second -> bas while she
    rises onto her toes (relevé). The second arm follows a little later."""
    arms = [(0.0, BAS), (0.18, FIRST), (0.40, HAUT), (0.56, HAUT), (0.76, SECOND), (0.96, BAS)]
    a1, a2 = _arm(u, arms), _arm(u - 0.05, arms)
    hL, hR = _sides(side, a1, a2)
    pt = _key(u, [(0.0, 0.0), (0.28, 0.0), (0.42, 1.0), (0.62, 1.0), (0.78, 0.0)])
    breath = 0.03 * math.sin(t * 0.8)
    hL, hR = (hL[0], hL[1] + breath), (hR[0], hR[1] + breath)
    return _pose(hL, hR, 0.03, 0.03, 0.03, 0.03, pt, pt,
                 lean=0.05 * math.sin(2 * math.pi * u) * side,
                 tilt=0.2 * math.sin(2 * math.pi * u + 0.6) * side)


def _phrase_developpe(u, t, side):
    """Développé à la seconde: the working leg draws up to the knee (passé), unfolds
    slowly high to the side, holds, and lowers; the opposite arm reaches up."""
    thigh = _key(u, [(0.0, 0.03), (0.15, 0.03), (0.35, 0.95), (0.50, 1.5), (0.68, 1.5), (0.88, 0.03)])
    shin = _key(u, [(0.0, 0.03), (0.15, 0.03), (0.35, -0.55), (0.50, 1.5), (0.68, 1.5), (0.88, 0.03)])
    pt_w = _key(u, [(0.0, 0.0), (0.15, 1.0), (0.86, 1.0), (0.96, 0.0)])
    pt_s = _key(u, [(0.0, 0.0), (0.22, 0.0), (0.34, 1.0), (0.74, 1.0), (0.86, 0.0)])
    arm_w = _arm(u, [(0.0, BAS), (0.2, FIRST), (0.45, SECOND), (0.70, SECOND), (0.92, BAS)])
    arm_s = _arm(u, [(0.0, BAS), (0.2, FIRST), (0.45, HIGH_DIAG), (0.70, HIGH_DIAG), (0.92, BAS)])
    ext = max(0.0, thigh) / 1.5
    hL, hR = _sides(side, arm_w, arm_s)
    legL, legR = _sides(side, thigh, 0.03)
    shinL, shinR = _sides(side, shin, 0.03)
    ptL, ptR = _sides(side, pt_w, pt_s)
    return _pose(hL, hR, legL, legR, shinL, shinR, ptL, ptR,
                 lean=-0.2 * ext * side, tilt=-0.18 * ext * side)


def _phrase_pirouette(u, t, side):
    """Pirouette: arms open and close to first, a soft plié, then two turns on the
    toes with the working foot at the knee (retiré), and a calm landing."""
    arms = [(0.0, BAS), (0.12, SECOND), (0.25, FIRST), (0.72, FIRST), (0.85, SECOND), (0.98, BAS)]
    plie = _key(u, [(0.0, 0.0), (0.10, 1.0), (0.24, 1.0), (0.30, 0.0), (0.72, 0.0), (0.80, 1.0), (0.92, 0.0)])
    retire = _key(u, [(0.0, 0.0), (0.26, 0.0), (0.33, 1.0), (0.68, 1.0), (0.75, 0.0)])
    stand_thigh, stand_shin = 0.03 + 0.37 * plie, 0.03 - 0.28 * plie
    work_thigh = stand_thigh + (1.05 - stand_thigh) * retire
    work_shin = stand_shin + (-0.8 - stand_shin) * retire
    pt_s = _key(u, [(0.0, 0.0), (0.27, 0.0), (0.33, 1.0), (0.68, 1.0), (0.74, 0.0)])
    pt_w = _key(u, [(0.0, 0.0), (0.24, 0.0), (0.30, 1.0), (0.72, 1.0), (0.78, 0.0)])
    spin = 4.0 * math.pi * _ease((u - 0.33) / 0.36)
    a = _arm(u, arms)
    legL, legR = _sides(side, work_thigh, stand_thigh)
    shinL, shinR = _sides(side, work_shin, stand_shin)
    ptL, ptR = _sides(side, pt_w, pt_s)
    return _pose(a, a, legL, legR, shinL, shinR, ptL, ptR,
                 tilt=0.12 * math.sin(2 * math.pi * u) * side, spin=spin * side)


def _phrase_jete(u, t, side):
    """Pas de bourrée (tiny gliding steps on the toes, arms waving like wings), then a
    grand jeté: a split leap that seems to hang in the air, and a soft landing."""
    bourree = _key(u, [(0.0, 0.0), (0.06, 1.0), (0.30, 1.0), (0.38, 0.0)])
    plie = _key(u, [(0.0, 0.0), (0.36, 0.0), (0.42, 1.0), (0.46, 0.0), (0.74, 0.0), (0.80, 1.0), (0.90, 0.0)])
    v = (u - 0.45) / 0.30
    arc = math.sin(math.pi * v) if 0.0 < v < 1.0 else 0.0
    hang = arc ** 0.5                          # flat top: she seems to float
    split = arc ** 0.7
    flutter = 0.06 * math.sin(t * 7.0) * bourree
    base_thigh, base_shin = 0.03 + 0.35 * plie, 0.03 - 0.25 * plie
    lead_thigh = base_thigh + flutter + 1.4 * split
    back_thigh = base_thigh - flutter + 1.25 * split
    lead_shin = base_shin + flutter + 1.4 * split
    back_shin = base_shin - flutter + 1.25 * split
    pt = max(bourree, _key(u, [(0.0, 0.0), (0.44, 0.0), (0.47, 1.0), (0.73, 1.0), (0.77, 0.0)]))
    wing = 0.12 * bourree
    arm_lead = _arm(u, [(0.0, BAS), (0.10, SECOND), (0.32, SECOND), (0.42, FIRST),
                        (0.52, HIGH_DIAG), (0.72, HIGH_DIAG), (0.86, SECOND), (0.98, BAS)])
    arm_back = _arm(u, [(0.0, BAS), (0.10, SECOND), (0.32, SECOND), (0.42, FIRST),
                        (0.52, SECOND), (0.72, SECOND), (0.86, SECOND), (0.98, BAS)])
    arm_lead = (arm_lead[0], arm_lead[1] + wing * math.sin(t * 1.6))
    arm_back = (arm_back[0], arm_back[1] + wing * math.sin(t * 1.6 + 0.9))
    hL, hR = _sides(side, arm_lead, arm_back)
    legL, legR = _sides(side, lead_thigh, back_thigh)
    shinL, shinR = _sides(side, lead_shin, back_shin)
    return _pose(hL, hR, legL, legR, shinL, shinR, pt, pt,
                 lean=0.1 * hang * side, tilt=-0.12 * hang * side, lift=0.55 * hang)


PHRASES = [_phrase_adagio, _phrase_developpe, _phrase_pirouette, _phrase_jete]


def _limb(a, side):
    """Direction of a limb at angle a (0 = down, turning outwards on this side)."""
    return side * math.sin(a), -math.cos(a)


def _side_pt(c, perp, side, d):
    """Point at distance d to the left (side -1) or right (side 1) of c."""
    return (c[0] + side * perp[0] * d, c[1] + side * perp[1] * d)


def _arm_ik(sh, target, L1, L2, out):
    """2-bone IK: elbow and reachable hand for a hand target. The elbow bends
    towards `out` (a direction away from the body) -> rounded ballet arms."""
    dx, dz = target[0] - sh[0], target[1] - sh[1]
    d = math.hypot(dx, dz)
    d = min(max(d, abs(L1 - L2) + 1e-4), L1 + L2 - 1e-4)
    a0 = math.atan2(dz, dx)
    ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
    al = math.acos(max(-1.0, min(1.0, ca)))
    best = None
    for sgn in (1, -1):
        e = (sh[0] + L1 * math.cos(a0 + sgn * al), sh[1] + L1 * math.sin(a0 + sgn * al))
        score = (e[0] - sh[0]) * out[0] + (e[1] - sh[1]) * out[1]
        if best is None or score > best[0]:
            best = (score, e)
    el = best[1]
    ha = (sh[0] + math.cos(a0) * d, sh[1] + math.sin(a0) * d)
    return el, ha


def dancer(t, W, H):
    """Built-in ballet dancer: an elongated, feminine human silhouette (long neck,
    hair bun, pointed feet) of 19 rounded limbs. She performs four phrases (adagio,
    développé, pirouette, grand jeté), one per MOVE_TIME, mirrored every round,
    while she travels slowly across the whole wall.
    Returns list of (ax, az, bx, bz, radius)."""
    m = t / MOVE_TIME
    n = int(m)
    u = m - n
    i = n % len(PHRASES)
    side = 1 if (n // len(PHRASES)) % 2 == 0 else -1
    p = PHRASES[i](u, t, side)
    f = _smooth((u - 0.94) / 0.06)                # tiny safety blend into the next phrase
    if f > 0:
        nn = n + 1
        p1 = PHRASES[nn % len(PHRASES)](0.0, t, 1 if (nn // len(PHRASES)) % 2 == 0 else -1)
        p = {k: p[k] * (1 - f) + p1[k] * f for k in p}

    s = H / 2.55                                  # figure scale relative to wall
    thigh, shin, upper, fore, foot = 0.50 * s, 0.50 * s, 0.31 * s, 0.30 * s, 0.11 * s

    # her feet stay on the floor (or on her toes); `lift` floats her up for the leap
    drops = []
    for k in ("L", "R"):
        fa = p["shin" + k] + (math.pi / 2 - p["shin" + k]) * (1.0 - p["pt" + k]) * 0.85
        drops.append(math.cos(p["leg" + k]) * thigh + math.cos(p["shin" + k]) * shin
                     + max(0.0, math.cos(fa)) * foot)
    floor = H * 0.03
    hz = floor + max(drops) + (p["lift"] + 0.015 * math.sin(t * 0.9)) * s

    # travel slowly from one end of the wall to the other and back
    half_w = 0.75 * s
    walk = 0.5 - 0.5 * math.cos(math.pi * t / WALK_TIME)
    hx = half_w + (W - 2 * half_w) * walk

    up = (math.sin(p["lean"]), math.cos(p["lean"]))     # torso direction
    perp = (up[1], -up[0])                              # to the right of the torso
    waist = (hx + up[0] * 0.24 * s, hz + up[1] * 0.24 * s)
    chest = (hx + up[0] * 0.55 * s, hz + up[1] * 0.55 * s)
    neck = (chest[0] + up[0] * 0.13 * s, chest[1] + up[1] * 0.13 * s)
    ht = p["lean"] + p["tilt"]
    head = (neck[0] + math.sin(ht) * 0.11 * s, neck[1] + math.cos(ht) * 0.11 * s)
    bun = (head[0] + math.sin(ht) * 0.11 * s, head[1] + math.cos(ht) * 0.11 * s)

    hipL, hipR = _side_pt((hx, hz), perp, -1, 0.08 * s), _side_pt((hx, hz), perp, 1, 0.08 * s)
    shc = (chest[0] - up[0] * 0.02 * s, chest[1] - up[1] * 0.02 * s)
    shL, shR = _side_pt(shc, perp, -1, 0.15 * s), _side_pt(shc, perp, 1, 0.15 * s)

    segs = [(hipL[0], hipL[1], hipR[0], hipR[1], 0.09 * s),         # hips
            (hx, hz, waist[0], waist[1], 0.08 * s),                 # narrow waist
            (waist[0], waist[1], chest[0], chest[1], 0.105 * s),    # chest
            (shL[0], shL[1], shR[0], shR[1], 0.05 * s),             # shoulders
            (chest[0], chest[1], neck[0], neck[1], 0.04 * s)]       # long neck
    segs.append((bun[0], bun[1], bun[0], bun[1], 0.045 * s))       # hair bun

    for sd, k, sh, hp in ((-1, "L", shL, hipL), (1, "R", shR, hipR)):
        # arm: hand target in the torso frame, elbow by IK, long fingers
        hxr, hzr = p["h" + k + "x"], p["h" + k + "z"]
        tgt = (sh[0] + (sd * perp[0] * hxr + up[0] * hzr) * s,
               sh[1] + (sd * perp[1] * hxr + up[1] * hzr) * s)
        out = (sd * perp[0] * 0.8 - up[0] * 0.2, sd * perp[1] * 0.8 - up[1] * 0.2)
        el, ha = _arm_ik(sh, tgt, upper, fore, out)
        fx, fz = ha[0] - el[0], ha[1] - el[1]
        fl = math.hypot(fx, fz) or 1.0
        fin = (ha[0] + fx / fl * 0.08 * s, ha[1] + fz / fl * 0.08 * s)
        # leg: thigh and shin angles, pointed or flat foot
        dx, dz = _limb(p["leg" + k], sd)
        kn = (hp[0] + dx * thigh, hp[1] + dz * thigh)
        dx, dz = _limb(p["shin" + k], sd)
        an = (kn[0] + dx * shin, kn[1] + dz * shin)
        fa = p["shin" + k] + (math.pi / 2 - p["shin" + k]) * (1.0 - p["pt" + k]) * 0.85
        dx, dz = _limb(fa, sd)
        toe = (an[0] + dx * foot, an[1] + dz * foot)
        segs += [(sh[0], sh[1], el[0], el[1], 0.042 * s),           # upper arm
                 (el[0], el[1], ha[0], ha[1], 0.033 * s),           # forearm
                 (ha[0], ha[1], fin[0], fin[1], 0.026 * s),         # hand and fingers
                 (hp[0], hp[1], kn[0], kn[1], 0.07 * s),            # thigh
                 (kn[0], kn[1], an[0], an[1], 0.05 * s),            # shin
                 (an[0], an[1], toe[0], toe[1], 0.032 * s)]         # foot
    segs.append((head[0], head[1], head[0], head[1], 0.1 * s))     # head (19 limbs)

    # pirouette: seen from the front, her body narrows while she turns sideways
    # (the round head and hair bun keep their width)
    sx = 0.3 + 0.7 * abs(math.cos(p["spin"]))
    if sx < 0.999:
        keep = (5, len(segs) - 1)
        segs = [a if j in keep else
                (hx + (a[0] - hx) * sx, a[1], hx + (a[2] - hx) * sx, a[3], a[4])
                for j, a in enumerate(segs)]

    # never leave the wall: if a hand or foot would stick out, shift her back inside
    pad = H * 0.01
    lo = min(min(a[0], a[2]) - a[4] for a in segs)
    hi = max(max(a[0], a[2]) + a[4] for a in segs)
    dx = 0.0
    if hi - lo > W - 2 * pad:
        dx = W * 0.5 - (lo + hi) * 0.5            # wall narrower than her: centre her
    elif lo < pad:
        dx = pad - lo
    elif hi > W - pad:
        dx = (W - pad) - hi
    if dx:
        segs = [(a[0] + dx, a[1], a[2] + dx, a[3], a[4]) for a in segs]
    return segs


def curves_to_segs(curves, thickness):
    """Turn Rhino curves into short segments in the wall plane (X, Z)."""
    segs = []
    for c in curves:
        if c is None:
            continue
        pl = c.ToPolyline(0.02, 0.1, 0.02, 0.5)
        if pl is None:
            continue
        pl = pl.ToPolyline()
        for i in range(pl.Count - 1):
            a, b = pl[i], pl[i + 1]
            segs.append((a.X, a.Z, b.X, b.Z, thickness))
    return segs


# ---------------------------------------------------------------- webcam (UDP)
UDP_PORT = 6000
# body landmarks of MediaPipe Pose: (start, end, thickness factor)
POSE_LIMBS = [(11, 12, 1.0), (11, 23, 1.0), (12, 24, 1.0), (23, 24, 1.0),     # torso outline
              (11, 13, 0.5), (13, 15, 0.45), (12, 14, 0.5), (14, 16, 0.45),  # arms
              (23, 25, 0.6), (25, 27, 0.5), (24, 26, 0.6), (26, 28, 0.5),    # legs
              (0, 0, 1.1)]                                                   # head (nose dot)


def read_webcam():
    """Read all waiting UDP messages from body_tracker.py, keep the newest.
    Returns (data or None, status text)."""
    import json
    import socket
    sock = sc.sticky.get("ledwall_udp")
    if sock is None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("127.0.0.1", UDP_PORT))
        except OSError as e:
            sock.close()
            return None, "webcam: cannot open port %d (%s)" % (UDP_PORT, e)
        sock.setblocking(False)
        sc.sticky["ledwall_udp"] = sock
    latest = None
    while True:
        try:
            pkt, _ = sock.recvfrom(65535)
            latest = pkt
        except (BlockingIOError, OSError):
            break
    if latest is not None:
        try:
            sc.sticky["ledwall_udp_last"] = (time.time(), json.loads(latest.decode("utf-8")))
        except ValueError:
            pass
    last = sc.sticky.get("ledwall_udp_last")
    if last is None or time.time() - last[0] > 1.0:
        return None, "webcam: waiting for body_tracker.py ..."
    data = last[1]
    n = len(data.get("people") or ([data["pts"]] if data.get("pts") else []))
    if n == 0:
        return data, "webcam: connected, no body in view"
    return data, "webcam: tracking %d %s" % (n, "person" if n == 1 else "people")


def close_webcam():
    sock = sc.sticky.pop("ledwall_udp", None)
    if sock is not None:
        sock.close()


def webcam_segs(data, W, H):
    """Landmarks (0..1 picture coords) of every person -> wall segments.
    Older tracker versions send one person as "pts"; newer ones a list "people"."""
    people = data.get("people")
    if people is None:
        people = [data.get("pts") or []]
    th = H * 0.045
    segs = []
    for pts in people:
        if len(pts) < 29:
            continue
        for a, b, f in POSE_LIMBS:
            pa, pb = pts[a], pts[b]
            if pa[2] < 0.5 or pb[2] < 0.5:
                continue
            segs.append((pa[0] * W, (1 - pa[1]) * H, pb[0] * W, (1 - pb[1]) * H, th * f))
    return segs


# colour of an LED that is off (a very dark navy, like the screen in the reference)
OFF_COLOR = System.Drawing.Color.FromArgb(12, 14, 30)


class MyComponent(Grasshopper.Kernel.GH_ScriptInstance):

    # ---------------------------------------------------------------- state
    def _state(self):
        key = "ledwall_v9_" + str(ghenv.Component.InstanceGuid)
        st = sc.sticky.get(key)
        if st is None:
            st = {"t": 0.0, "last": time.time(), "grid_key": None,
                  "energy": {}, "ink": {}, "particles": []}
            sc.sticky[key] = st
        return st

    # ------------------------------------------------------------ main loop
    def RunScript(self,
            run: bool,
            speed: float,
            width: float,
            height: float,
            spacing: float,
            glow: float,
            sparkle: int,
            hue: float,
            trail: float,
            body: list[Rhino.Geometry.Curve],
            webcam: bool):
        W = width or 6.0
        H = height or 3.5
        sp = max(spacing or 0.06, 0.02)
        glow = 0.3 if glow is None else glow
        sparkle = 40 if sparkle is None else int(sparkle)
        hue = 0.83 if hue is None else hue
        trail = 0.6 if trail is None else min(max(trail, 0.0), 0.99)
        speed = 1.0 if speed is None else speed

        st = self._state()
        now = time.time()
        tm = [time.perf_counter()]          # timing of the parts of this frame (shown in info)
        dt = min(now - st["last"], 0.1)
        st["last"] = now
        if run:
            st["t"] += dt * speed * 2.0
        t = st["t"]

        # LED grid (rebuilt only when size or spacing change)
        nx, nz = int(W / sp) + 1, int(H / sp) + 1
        gk = (nx, nz, sp)
        if st["grid_key"] != gk:
            st["energy"] = {}           # index -> brightness of the body, only for lit LEDs
            st["ink"] = {}              # index -> [r, g, b] streaks left by stream particles
            st["particles"] = []
            st["prev_segs"] = None
            rnd = random.Random(7)
            # every LED gets its own random number: glitter phase and dust pattern
            st["seed"] = [rnd.random() for _ in range(nx * nz)]
            # bokeh bubbles, spread over the wall (more near the floor); they rise later
            st["stars"] = [_new_bubble(rnd, W, H, H * rnd.random() ** 1.5)
                           for _ in range(int(nx * nz * STAR_DENSITY))]
            st["blooms"] = []
            st["pts"] = [rg.Point3d(ix * sp, 0, iz * sp) for iz in range(nz) for ix in range(nx)]
            off_cloud = rg.PointCloud()
            off_cloud.AddRange(st["pts"])
            st["off_cloud"] = off_cloud
            st["grid_key"] = gk         # set last, so a failed rebuild is retried
        energy = st["energy"]
        ink = st["ink"]
        seed = st["seed"]
        pts = st["pts"]

        # body segments: webcam > your curves > built-in dancer
        curves = [c for c in (body or []) if c is not None]
        cam, cam_status, mask = None, "", None
        if webcam:
            cam, cam_status = read_webcam()
        else:
            close_webcam()
        segs = []
        if cam is not None:
            segs = webcam_segs(cam, W, H)
            m = cam.get("mask") or {}
            if (m.get("data") or "").strip("0"):       # any body in the picture?
                mask = m
            source = "webcam"
        if not segs and mask is None:
            if curves:
                segs, source = curves_to_segs(curves, 0.06), "your curves"
            elif cam is not None:
                source = "webcam (nobody in view)"
            else:
                segs, source = dancer(t, W, H), "built-in dancer"
        if cam_status:
            source += " | " + cam_status

        # HIGH QUALITY: led_show.py sends the finished LED picture -> just show it
        if cam is not None and cam.get("led"):
            return self._show_led_picture(cam["led"], W, H, st, now, run, source)

        # 0) fade the body after-image and the stream streaks of the previous frame
        if run:
            for i in list(energy):
                e = energy[i] * trail
                if e < 0.03:
                    del energy[i]
                else:
                    energy[i] = e
            k = STREAM_TRAIL
            for i in list(ink):
                c = ink[i]
                c[0] *= k
                c[1] *= k
                c[2] *= k
                if c[0] + c[1] + c[2] < 45:          # faint streaks switch off (dark background)
                    del ink[i]

        tm.append(time.perf_counter())
        # 1) light LEDs covered by the body (soft 1-LED edge) and a sparse dust halo
        reach = max(glow, 0.0)
        half = sp * 0.5
        dust_t = t * 0.35
        for (ax, az, bx, bz, th) in segs:
            x0 = max(0, int((min(ax, bx) - th - reach - half) / sp))
            x1 = min(nx - 1, int((max(ax, bx) + th + reach + half) / sp) + 1)
            z0 = max(0, int((min(az, bz) - th - reach - half) / sp))
            z1 = min(nz - 1, int((max(az, bz) + th + reach + half) / sp) + 1)
            for iz in range(z0, z1 + 1):
                pz = iz * sp
                row = iz * nx
                for ix in range(x0, x1 + 1):
                    dist, ox, oz = _seg_closest(ix * sp, pz, ax, az, bx, bz)
                    d = dist - th
                    if d < half:
                        # 3D look: shade the limb like a round tube lit by LIGHT
                        r = min(dist / th, 1.0) if th > 1e-9 else 1.0
                        if dist > 1e-9:
                            nxx, nzz = ox / dist * r, oz / dist * r
                        else:
                            nxx = nzz = 0.0
                        ny = math.sqrt(max(0.0, 1.0 - r * r))
                        lam = nxx * LIGHT[0] + nzz * LIGHT[1] + ny * LIGHT[2]
                        v = SHADE_MIN + (1.0 - SHADE_MIN) * (lam if lam > 0 else 0.0)
                        if d > -half:
                            v *= 0.5 - d / sp             # anti-aliased edge
                    elif d < half + reach:
                        q = 1.0 - (d - half) / reach
                        # dust: only some LEDs, and which ones slowly changes
                        if (seed[row + ix] * 7.31 + dust_t) % 1.0 > DUST * q * q:
                            continue
                        v = 0.3 * q + 0.05
                    else:
                        continue
                    if v > energy.get(row + ix, 0.0):
                        energy[row + ix] = v

        # 1b) webcam silhouette: light every LED that falls inside your outline.
        #     The mask is a coarse grid (64 x 36 in old takes, 160 x 90 now), so every
        #     LED blends the 4 nearest grid cells (bilinear) instead of copying one cell:
        #     the outline becomes smooth instead of a staircase, and the edge fades softly.
        #     New masks are digits 0..9 ("levels": 9), old takes only 0/1 (levels 1).
        edge_cells = []
        if mask is not None:
            mw, mh, md = int(mask["w"]), int(mask["h"]), mask["data"]
            lv = float(mask.get("levels") or 1)
            mv = [(ord(c) - 48) / lv for c in md]                  # 0..1 per grid cell
            row_has = [any(mv[j * mw:(j + 1) * mw]) for j in range(mh)]
            # for every LED column: the two grid columns around it and the blend weight
            cols = []
            for ix in range(nx):
                f = min(max(ix * sp / W * mw - 0.5, 0.0), mw - 1.0)
                i0 = int(f)
                cols.append((i0, min(i0 + 1, mw - 1), f - i0))
            for iz in range(nz):
                f = min(max((1 - iz * sp / H) * mh - 0.5, 0.0), mh - 1.0)
                j0 = int(f)
                j1 = min(j0 + 1, mh - 1)
                if not (row_has[j0] or row_has[j1]):
                    continue
                wy = f - j0
                ra, rb = mv[j0 * mw:(j0 + 1) * mw], mv[j1 * mw:(j1 + 1) * mw]
                rv = [a + (b - a) * wy for a, b in zip(ra, rb)]
                vals = [rv[i0] + (rv[i1] - rv[i0]) * wx for i0, i1, wx in cols]
                row = iz * nx
                # 3D look: every horizontal run of body LEDs is shaded like a round tube
                ix = 0
                while ix < nx:
                    if vals[ix] <= MASK_LO:
                        ix += 1
                        continue
                    start = ix
                    while ix < nx and vals[ix] > MASK_LO:
                        ix += 1
                    n = ix - start
                    for k in range(n):
                        u = (2.0 * k + 1.0) / n - 1.0                     # -1 left edge .. 1 right edge
                        lam = u * LIGHT[0] + math.sqrt(max(0.0, 1.0 - u * u)) * LIGHT[2] + 0.2 * LIGHT[1]
                        a = min(1.0, (vals[start + k] - MASK_LO) / (MASK_HI - MASK_LO))
                        a = a * a * (3.0 - 2.0 * a)                       # soft edge (smoothstep)
                        energy[row + start + k] = a * (SHADE_MIN + (1.0 - SHADE_MIN) * min(1.0, max(0.0, lam)))
            # outline cells (body next to no body) are where sparkles are born
            for j in range(mh):
                if not row_has[j]:
                    continue
                for i in range(mw):
                    k = j * mw + i
                    if mv[k] >= 0.5 and (
                            i in (0, mw - 1) or j in (0, mh - 1) or
                            mv[k - 1] < 0.5 or mv[k + 1] < 0.5 or
                            mv[k - mw] < 0.5 or mv[k + mw] < 0.5):
                        edge_cells.append(((i + 0.5) / mw * W, (1 - (j + 0.5) / mh) * H))

        tm.append(time.perf_counter())
        # 2) stream particles: born on the limbs that MOVE, carried by their speed,
        #    then curled by a slow flow field.
        #    Particle = [x, z, vx, vz, life, hue, saturation, depth]; depth > 1 = near
        #    (bigger, brighter, faster), depth < 1 = far (small, dim, slower).
        parts = st["particles"]
        prev = st.get("prev_segs")
        st["prev_segs"] = segs
        moving = []                       # (x, z, vx, vz, speed, thickness)
        if run and segs and prev and len(prev) == len(segs) and dt > 1e-4:
            for (ax, az, bx, bz, th), (pax, paz, pbx, pbz, _) in zip(segs, prev):
                for u in (0.0, 0.5, 1.0):
                    x, z = ax + (bx - ax) * u, az + (bz - az) * u
                    vx = (x - (pax + (pbx - pax) * u)) / dt
                    vz = (z - (paz + (pbz - paz) * u)) / dt
                    v_ = math.hypot(vx, vz)
                    if H * 0.03 < v_ < H * 20:          # ignore still limbs and jumps
                        moving.append((x, z, vx, vz, v_, th))

        def _birth_hue(x):
            return hue + RAINBOW * (x / W - 0.5) + 0.06 * math.sin(t * 0.5) + random.uniform(-0.04, 0.04)

        if run and (segs or edge_cells):
            # white glitter dust drifting off the whole outline
            for _ in range(max(1, sparkle // 6)):
                ang = random.uniform(0, 2 * math.pi)
                if edge_cells:
                    px, pz = random.choice(edge_cells)
                else:
                    ax, az, bx, bz, th = random.choice(segs)
                    u = random.random()
                    px = ax + (bx - ax) * u + math.cos(ang) * th
                    pz = az + (bz - az) * u + math.sin(ang) * th
                v = random.uniform(0.05, 0.25) * H
                parts.append([px, pz, math.cos(ang) * v, math.sin(ang) * v,
                              random.uniform(0.5, 1.0), _birth_hue(px), 0.12,
                              1.0 + DEPTH * random.uniform(-0.6, 0.6)])
            # the coloured streams: many particles where the body moves fast
            if moving:
                total = sum(m[4] for m in moving)
                n_move = int(sparkle * min(2.0, total / (H * 1.5)))
                weights = [m[4] for m in moving]
                for m in random.choices(moving, weights=weights, k=n_move):
                    x, z, vx, vz, _, th = m
                    ang = random.uniform(0, 2 * math.pi)
                    k = random.uniform(0.2, 0.55)
                    px, pz = x + math.cos(ang) * th, z + math.sin(ang) * th
                    parts.append([px, pz, vx * k + random.gauss(0, 0.04) * H,
                                  vz * k + random.gauss(0, 0.04) * H, 1.0, _birth_hue(px),
                                  random.uniform(0.6, 0.9), 1.0 + DEPTH * random.uniform(-0.6, 0.6)])
        if run:
            alive = []
            drag = math.exp(-1.4 * dt * speed)
            for p in parts:
                # slow swirling flow field -> feathery curls
                fx = math.sin(p[1] / H * 5.0 + t * 0.7) + 0.5 * math.sin(p[1] / H * 11.0 - t * 1.3)
                fz = math.cos(p[0] / W * 5.0 - t * 0.6) + 0.5 * math.cos(p[0] / W * 9.0 + t * 1.1)
                p[2] = p[2] * drag + fx * FLOW * H * dt * speed
                p[3] = p[3] * drag + (fz * FLOW + RISE) * H * dt * speed
                p[0] += p[2] * dt * speed * p[7]          # parallax: near ones move faster
                p[1] += p[3] * dt * speed * p[7]
                p[4] -= dt * speed / PARTICLE_LIFE
                if p[4] > 0 and 0 <= p[0] <= W and 0 <= p[1] <= H:
                    alive.append(p)
            parts[:] = alive[-MAX_PARTICLES:]
            # each particle paints its LED; the paint fades slowly -> streaks.
            # The strongest colour wins (no adding up), so crowded streams stay
            # coloured instead of turning white.
            def _paint(j, r, g, b, k):
                c = ink.get(j)
                if c is None:
                    ink[j] = [r * k, g * k, b * k]
                elif r * k + g * k + b * k > c[0] + c[1] + c[2]:
                    c[0], c[1], c[2] = r * k, g * k, b * k

            for p in parts:
                i = int(round(p[1] / sp)) * nx + int(round(p[0] / sp))
                if 0 <= i < nx * nz:
                    life, dep = p[4], p[7]
                    r, g, b = _rgb(p[5] + STREAM_SHIFT * (1.0 - life), p[6],
                                   life ** 1.2 * min(1.0, dep ** 2))
                    _paint(i, r, g, b, 0.85)
                    if dep > 1.0 + DEPTH * 0.3:               # near particle: a soft "+"
                        ix = i % nx
                        for j, ok in ((i - nx, True), (i + nx, True), (i - 1, ix > 0), (i + 1, ix < nx - 1)):
                            if ok and 0 <= j < nx * nz:
                                _paint(j, r, g, b, 0.3)

        tm.append(time.perf_counter())
        # 3) colour of every LED that is not off: index -> (r, g, b), plus brightness
        cols, bright = {}, {}

        def _put(i, rgb, b):
            old = cols.get(i)
            if old is None:
                cols[i] = rgb
            else:
                cols[i] = (min(old[0] + rgb[0], 255), min(old[1] + rgb[1], 255), min(old[2] + rgb[2], 255))
            if b > bright.get(i, 0.0):
                bright[i] = min(b, 1.0)

        # a) bokeh: round coloured bubbles that rise slowly, twinkle and fade away
        #    towards the top; a faded bubble is born again near the floor.
        #    Some bubbles flash white once before they fade, like sunlight glinting on the sea.
        #    Bubble = [x, z, hue, saturation, phase, twinkle rate, big, level, rise speed, glint height]
        stars = st["stars"]
        for k_, bb in enumerate(stars):
            if run:
                bb[1] += bb[8] * H * dt * speed
                if bb[1] > H * BUBBLE_TOP:
                    stars[k_] = bb = _new_bubble(random, W, H, 0.0)
            x, z, h, s_, ph, rate, big, lvl, vz, glint = bb
            x += 0.04 * H * math.sin(t * 0.4 + ph)               # gentle side-to-side drift
            ix, iz = int(round(x / sp)), int(round(z / sp))
            if not (0 <= ix < nx and 0 <= iz < nz):
                continue
            i = iz * nx + ix
            up = z / (H * BUBBLE_TOP)
            fade = min(1.0, up * 8.0 + 0.3) * (1.0 - up)           # fade in at the bottom, out at the top
            b = STAR_LEVEL * lvl * fade * (0.5 + 0.5 * (0.5 + 0.5 * math.sin(t * rate + ph)) ** 2)
            flash = 0.0
            if glint > 0:
                # seconds from the moment this bubble passes its glint height
                ds = (up - glint) * BUBBLE_TOP / max(vz, 1e-6)
                if abs(ds) < GLINT_TIME:
                    q = 1.0 - abs(ds) / GLINT_TIME
                    flash = q * q * (0.7 + 0.3 * math.sin(t * 40.0 + ph * 7.0))   # quick shimmer
            if flash > 0.02:
                # the flash: a white star of 9 LEDs (bright centre, two LEDs per arm)
                _put(i, (255, 255, 255), 1.0)
                for dist_, k2 in ((1, 0.75), (2, 0.3)):
                    bf = flash * k2
                    cf = _rgb(h, 0.15, bf)
                    for j, ok in ((i - dist_ * nx, iz - dist_ >= 0), (i + dist_ * nx, iz + dist_ < nz),
                                  (i - dist_, ix - dist_ >= 0), (i + dist_, ix + dist_ < nx)):
                        if ok:
                            _put(j, cf, bf)
                continue
            _put(i, _rgb(h, s_, b), b)
            if big:
                b2 = b * 0.45
                c2 = _rgb(h, s_, b2)
                for j in (i - nx, i + nx):
                    if 0 <= j < nx * nz:
                        _put(j, c2, b2)
                if ix > 0:
                    _put(i - 1, c2, b2)
                if ix < nx - 1:
                    _put(i + 1, c2, b2)
        # a2) big glows: now and then (at most MAX_BLOOMS at once) a light flashes up on the
        #     blue band - quick and very bright, white-hot - then flickers like a flame while
        #     it sinks below the band and slowly fades away towards the bottom of the wall.
        #     Glow = [x, z, hue, saturation, age, flash time, full radius, drift, flicker phase]
        blooms = st["blooms"]
        if run and len(blooms) < MAX_BLOOMS and random.random() < BLOOM_RATE * dt * speed:
            blooms.append(_new_bloom(random, W, H))
        alive = []
        for bl in blooms:
            x, z, h, s_, age, flash_t, rmax, drift, fph = bl
            z_start = (BAND_Z + 0.05) * H
            if run:
                bl[4] = age = age + dt * speed
                if age > flash_t:                         # sinking, a little faster after a moment
                    fall = min(1.0, (age - flash_t) / 1.5)
                    bl[1] = z = z - BLOOM_FALL * H * fall * dt * speed
                    bl[0] = x = x + drift * dt * speed
            if z <= 0.0:                                  # reached the bottom: gone
                continue
            alive.append(bl)
            if age < flash_t:
                # the flash: grows fast to a little more than full size, white-hot
                g = age / flash_t
                r = rmax * (0.3 + 0.9 * g)
                peak = 0.8 + 2.0 * g
            else:
                a2 = age - flash_t
                settle = math.exp(-a2 / 0.35)             # the flash calms down in about half a second
                f = min(1.0, z / z_start)                 # 1 near the band, 0 at the bottom
                fade = f ** 0.7                           # dims slowly all the way down
                r = rmax * (0.7 + 0.3 * fade + 0.2 * settle)
                peak = (1.5 + 1.3 * settle) * fade
                # flicker: a fast shimmer plus now and then a short dip, like a flame
                fl = (0.5 + 0.5 * math.sin(t * 19.0 + fph)) * (0.5 + 0.5 * math.sin(t * 31.0 + fph * 1.7))
                dip = max(0.0, math.sin(t * 4.3 + fph * 3.0)) ** 10
                peak *= max(0.2, 1.0 - BLOOM_FLICKER * (0.55 * fl + 0.7 * dip))
            reach = r * 1.9                               # the soft halo reaches beyond the disc
            R = int(reach / sp) + 1
            icx, icz = int(round(x / sp)), int(round(z / sp))
            inv = 1.0 / (r * r)
            for iz in range(max(0, icz - R), min(nz, icz + R + 1)):
                ddz = iz * sp - z
                for ix in range(max(0, icx - R), min(nx, icx + R + 1)):
                    ddx = ix * sp - x
                    q = (ddx * ddx + ddz * ddz) * inv     # 0 at the centre, 1 at the radius
                    if q > 3.6:
                        continue
                    b = peak * (0.9 * math.exp(-1.2 * q) + 0.6 * math.exp(-9.0 * q))
                    if b < 0.03:
                        continue
                    # whiter where it is brightest (never below 0, or the colour breaks)
                    sat = s_ * min(1.0, 0.25 + 0.75 * q) * max(0.0, 1.0 - 0.5 * max(0.0, b - 0.8))
                    bc = min(1.0, b)
                    _put(iz * nx + ix, _rgb(h, sat, bc), bc)
        st["blooms"] = alive
        # b) blue light band floating a little above the bottom (not a ground line):
        #    a bright thin core with a soft glow above and below that gently waves,
        #    brighter lamps along it and sunlight-on-water sparkles (white flashes)
        if FLOOR_HEIGHT > 0:
            lamp = max(LAMP_SPACING, sp)
            half0 = max(FLOOR_HEIGHT * 0.5, sp)
            for ix in range(nx):
                x = ix * sp
                zc = BAND_Z * H + 0.04 * H * math.sin(x * 0.9 + t * 0.6) * math.sin(x * 0.37 - t * 0.25)
                izc = int(round(zc / sp))
                # the band swells and thins along its length, and the swells travel like waves
                sw = 0.5 + 0.5 * math.sin(x * 0.55 - t * 0.45 + 1.3 * math.sin(x * 0.21 + t * 0.3))
                sw2 = 0.5 + 0.5 * math.sin(x * 1.7 + t * 0.9)
                thick = 1.0 + BAND_SWELL * (sw * sw * 1.6 + 0.25 * sw2 - 0.55)
                half = max(sp, half0 * thick)
                reach_rows = int(2.0 * half / sp) + 1
                core_w = sp * (1.0 + 1.2 * sw * BAND_SWELL)      # the bright line is thicker in a swell
                dl = abs((x % lamp) - lamp * 0.5) / (lamp * 0.5)      # 1 between lamps, 0 at a lamp
                pulse = 0.5 + 0.5 * math.sin(t * 1.3 + int(x / lamp) * 1.7)
                spot = (1.0 - dl) ** 6 * (0.6 + 0.4 * pulse)
                for iz in range(max(0, izc - reach_rows), min(nz, izc + reach_rows + 1)):
                    dz = (iz * sp - zc) / half                     # 0 at the core, +-1 at the edge of the glow
                    fade = math.exp(-2.2 * dz * dz)
                    core = max(0.0, 1.0 - abs(iz * sp - zc) / core_w)   # the bright line
                    wave = 0.5 + 0.5 * math.sin(x * 2.2 - t * 1.6 + dz * 1.5) * math.sin(x * 0.9 + t * 0.7)
                    b = FLOOR_LEVEL * (fade * (0.45 + 0.3 * wave + 0.35 * spot) + 0.5 * core * (0.7 + 0.6 * spot))
                    if b < 0.04:
                        continue
                    sat = 0.8 - 0.35 * core - 0.5 * spot * fade
                    i = iz * nx + ix
                    if SEA_GLINTS > 0:
                        sd = seed[i]
                        g = (0.5 + 0.5 * math.sin(t * (3.0 + 5.0 * sd) + sd * 90.0)) ** 24
                        g *= SEA_GLINTS * fade * (0.4 + 0.6 * wave)
                        if g > 0.05:
                            b = b + g
                            sat = sat * (1.0 - min(1.0, g * 1.5))        # glints are white
                    b = min(1.0, b)
                    _put(i, _rgb(FLOOR_HUE, max(0.0, sat), b), b)
        # c) stream streaks
        for i, c in ink.items():
            r, g, b = int(c[0]), int(c[1]), int(c[2])
            _put(i, (r, g, b), max(r, g, b) / 255.0)
        # d) the body: twinkling white glitter, shaded like a 3D figure; the shadow
        #    side, the edge and the after-image take colour
        tw = t * 1.7
        for i, e in energy.items():
            sd = seed[i]
            g = 1.0 - GLITTER * (0.5 + 0.5 * math.sin(tw * (1.0 + 3.0 * sd) + sd * 40.0))
            if sd < 0.07:
                g = 1.0                                   # a few always-bright sparks
            w = min(1.0, e * 1.25) ** 2                   # lit side -> white, shadow side -> colour
            hr, hg, hb = _rgb(hue + RAINBOW * ((i % nx) / float(nx) - 0.5), 0.55, e)
            _put(i, (int(hr * (1 - w) + 238 * w * g), int(hg * (1 - w) + 240 * w * g),
                     int(hb * (1 - w) + 255 * w * g)), e * (0.8 + 0.2 * g))

        tm.append(time.perf_counter())
        # build the point cloud of lit LEDs in ONE .NET call (AddRange) instead of one
        # call per LED, and reuse colour objects (colours rounded to steps of 4) -
        # calls from Python into .NET are the slowest part of a frame.
        ccache = st.setdefault("color_cache", {})
        if len(ccache) > 40000:
            ccache.clear()
        lit_pts, lit_cols = [], []
        for i, c in cols.items():
            k = ((c[0] >> 2) << 12) | ((c[1] >> 2) << 6) | (c[2] >> 2)
            col = ccache.get(k)
            if col is None:
                col = ccache[k] = System.Drawing.Color.FromArgb(c[0] | 3, c[1] | 3, c[2] | 3)
            lit_pts.append(pts[i])
            lit_cols.append(col)
        lit = rg.PointCloud()
        if lit_pts:
            lit.AddRange(lit_pts, lit_cols)

        # keep for drawing
        self.W, self.H = W, H
        self.off_cloud = st["off_cloud"]
        self.lit = lit
        self.box = rg.BoundingBox(rg.Point3d(-0.2, -0.2, -0.2), rg.Point3d(W + 0.2, 0.2, H + 0.2))
        self.dot = max(3, int(sp * 70))

        # share this frame with the Lux Map component (lux_map/lux_map_component.py).
        # Only the LEDs that are on are copied, so this stays cheap.
        sc.sticky["luxmap_frame"] = {
            "nx": nx, "nz": nz, "W": W, "H": H,
            "cols": cols, "bright": bright, "t": now}

        tm.append(time.perf_counter())
        ms = [int((b - a) * 1000) for a, b in zip(tm, tm[1:])]
        info = ("LEDs: %d x %d = %d | lit: %d | particles: %d | glows: %d | body: %s"
                " | frame: %d ms (setup %d, body %d, particles %d, colours %d, drawing %d)") % (
            nx, nz, nx * nz, len(cols), len(parts), len(st["blooms"]), source,
            sum(ms), ms[0], ms[1], ms[2], ms[3], ms[4])

        # 4) keep animating: ask Grasshopper for another solution in ~10 ms
        if run:
            comp = ghenv.Component
            doc = comp.OnPingDocument()
            if doc is not None:
                def _again(d):
                    comp.ExpireSolution(False)
                doc.ScheduleSolution(10, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_again))
            # outputs stay empty while running (keeps it fast); pause to get them
            return info + " | pause (run = False) to output points", None, None

        off = OFF_COLOR
        out_cols = [off] * (nx * nz)
        for i, c in cols.items():
            out_cols[i] = System.Drawing.Color.FromArgb(c[0], c[1], c[2])
        return info, pts, out_cols

    # ------------------------------------------- picture from led_show.py
    def _show_led_picture(self, led, W, H, st, now, run, source):
        import base64
        gw, gh = int(led["w"]), int(led["h"])
        raw = base64.b64decode(led["rgb"])            # RGB bytes, bottom row first
        spx, spz = W / (gw - 1.0), H / (gh - 1.0)
        key = ("show", gw, gh, W, H)
        if st.get("show_key") != key:
            st["show_key"] = key
            st["show_pts"] = [rg.Point3d(ix * spx, 0, iz * spz) for iz in range(gh) for ix in range(gw)]
            oc = rg.PointCloud()
            oc.AddRange(st["show_pts"])
            st["show_off"] = oc
        pts = st["show_pts"]
        cols, bright = {}, {}
        lit = rg.PointCloud()
        for i in range(gw * gh):
            r, g, b = raw[3 * i], raw[3 * i + 1], raw[3 * i + 2]
            m = max(r, g, b)
            if m > 14:                                 # LED is on
                cols[i] = (r, g, b)
                bright[i] = m / 255.0
                lit.Add(pts[i], System.Drawing.Color.FromArgb(r, g, b))
        self.W, self.H = W, H
        self.off_cloud = st["show_off"]
        self.lit = lit
        self.box = rg.BoundingBox(rg.Point3d(-0.2, -0.2, -0.2), rg.Point3d(W + 0.2, 0.2, H + 0.2))
        self.dot = max(3, int(min(spx, spz) * 70))
        sc.sticky["luxmap_frame"] = {"nx": gw, "nz": gh, "W": W, "H": H,
                                     "cols": cols, "bright": bright, "t": now}
        info = "LEDs: %d x %d = %d | lit: %d | HIGH QUALITY picture from led_show.py | body: %s" % (
            gw, gh, gw * gh, len(cols), source)
        if run:
            comp = ghenv.Component
            doc = comp.OnPingDocument()
            if doc is not None:
                def _again(d):
                    comp.ExpireSolution(False)
                doc.ScheduleSolution(20, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_again))
            return info + " | pause (run = False) to output points", None, None
        out_cols = [OFF_COLOR] * (gw * gh)
        for i, c in cols.items():
            out_cols[i] = System.Drawing.Color.FromArgb(c[0], c[1], c[2])
        return info, pts, out_cols

    # ------------------------------------------------------------- drawing
    def get_ClippingBox(self):
        # tells Grasshopper where we draw, so the LEDs are not clipped away
        return getattr(self, "box", rg.BoundingBox.Empty)

    def DrawViewportMeshes(self, args):
        # black backing panel behind the LEDs
        if not hasattr(self, "W"):
            return
        mat = Rhino.Display.DisplayMaterial(System.Drawing.Color.Black)
        rect = rg.Mesh.CreateFromPlane(
            rg.Plane(rg.Point3d(self.W / 2, 0.02, self.H / 2), rg.Vector3d.XAxis, rg.Vector3d.ZAxis),
            rg.Interval(-self.W / 2 - 0.1, self.W / 2 + 0.1),
            rg.Interval(-self.H / 2 - 0.1, self.H / 2 + 0.1), 1, 1)
        args.Display.DrawMeshShaded(rect, mat)

    def DrawViewportWires(self, args):
        if not hasattr(self, "lit"):
            return
        d = args.Display
        d.DrawPointCloud(self.off_cloud, self.dot, OFF_COLOR)
        d.DrawPointCloud(self.lit, self.dot)
