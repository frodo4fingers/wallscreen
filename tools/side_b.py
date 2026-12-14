#!/usr/bin/env python3
"""Generate the overlays for the "Side B" style.

The style animates a baked rainy-dusk painting of a window nook (room.jpg, an AI-generated
picture that this script never changes). Four small areas of it move, and each gets its
sprites here, all in painting pixels (3440x1440):

  rain:  bead.png, trail.png   a drop and its wet streak; DROPS in art.js places about 70 trickles
                               on the open glass only, each stopping short of plants, books, the
                               lamp, the mug, the cat, the pillow and the turntable
  steam: steam_patch.png       the painted steam wisp, painted out (diffusion fill and grain)
         steam.png             three soft curling wisps that rise from the mug instead
  vinyl: label.png             the record label without its faint painted marks
         ink.png               the pressed ink design, 50 frames of one turn stacked, each drawn
                               straight into the label's ellipse
         spindle.png           the still spindle, cut from the painting so it stays on top
         glint.png             a tiny groove glint that orbits on the black disc
  cat:   cat.png               the ginger back, cut out with a feathered edge; the scene shows it
                               in vertical slices that rise a few pixels, most in the middle and
                               none at the head and the tail
  art.js                       where all of it sits, and the trickle table

Usage: python3 tools/side_b.py       (needs Pillow and NumPy)
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "package/contents/ui/styles/sideb"
ROOM = np.asarray(Image.open(OUT / "room.jpg").convert("RGB"), np.float32)
H, W = ROOM.shape[:2]

# Rain: the open glass is this rectangle minus the obstacles; a trickle stays clear of them by MARGIN.
GLASS = (152, 0, 2790, 1095)
MARGIN = 9
OBSTACLES = [
    [(150, 0), (445, 0), (445, 125), (350, 200), (265, 205), (250, 270), (160, 270), (150, 150)],   # vine, top left
    [(150, 520), (345, 520), (358, 700), (300, 800), (250, 880), (240, 900), (412, 900), (412, 1110), (150, 1110)],  # plant, photo, figurine, books
    [(1225, 1110), (1262, 1045), (1330, 1010), (1440, 990), (1500, 1000), (1500, 1110)],             # pillow, left
    [(2040, 1000), (2100, 1012), (2160, 1040), (2250, 1090), (2340, 1110), (2040, 1110)],            # pillow, right
    [(2378, 822), (2380, 800), (2400, 760), (2440, 715), (2490, 670), (2540, 645), (2580, 635),
     (2630, 642), (2690, 665), (2735, 705), (2760, 760), (2766, 822)],                               # lamp shade
    [(2535, 822), (2598, 822), (2600, 950), (2612, 1100), (2488, 1100), (2515, 950)],                # lamp stem
    [(2280, 985), (2480, 985), (2480, 1110), (2280, 1110)],                                          # mug
    [(2612, 0), (2800, 0), (2800, 440), (2700, 440), (2640, 300), (2615, 200)],                      # vine, top right
    [(2600, 880), (2800, 880), (2800, 1110), (2600, 1110)],                                          # turntable
]
N_DROPS = 70
SPEED = (6, 34)                    # px per second while a drop moves
LENGTH = (110, 520)                # path length in px

# Cat: the back is cut from CAT_BOX; breathing lifts vertical slices of it, none at the head and tail.
CAT_BOX = (1470, 900, 1880, 1262)  # x0, y0, x1, y1; the bottom edge is where the slices are anchored
CAT_SLICE = 20
CAT_RISE = (1485, 1600, 1740, 1865)   # amplitude: 0 at the rump, 1 from the 2nd to the 3rd, 0 at the head

# Steam: where the painted wisp runs (centre x, y, half-width) from the mug rim up to the lamp.
STEAM_PATH = [(2413, 992, 22), (2418, 975, 23), (2417, 955, 19), (2416, 940, 19), (2411, 915, 18),
              (2424, 898, 22), (2435, 880, 26), (2444, 862, 25), (2450, 848, 23), (2458, 828, 20)]
STEAM_FOOT = (2408, 1000)          # where new wisps start: the back of the mug's rim
WISP = (64, 64)                    # one wisp sprite; three side by side in steam.png

# Vinyl: the label ellipse, the pressed design's centre, its radius and the spindle's box.
LABEL = dict(cx=2958.5, cy=947.5, rx=82.5, ry=17.5)
INK = dict(cx=2957, cy=947, r=76)
INK_H = 36                          # rows per frame, an even number around the label's centre line
INK_FRAMES = 50                     # one turn takes 100 clock steps of 2 ticks: a frame per 2 ticks
SQUASH = LABEL["ry"] / LABEL["rx"]
SPINDLE_BOX = (2944, 934, 2968, 953)
DISC = dict(cx=2958, cy=948, rmin=100, rmax=245, k=0.2)   # groove glints orbit between these radii
N_GLINTS = 10

SS = 4                              # supersampling for drawn sprites
RNG = np.random.default_rng(23)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, sigma):
    """Separable Gaussian blur with mirrored edges."""
    r = int(sigma * 3) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    out = a.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[axis] = (r, r)
        p = np.pad(out, pad, mode="reflect")
        out = sum(w * np.take(p, np.arange(i, i + out.shape[axis]), axis=axis) for i, w in enumerate(k))
    return out


def rgba(rgb, alpha):
    a = np.clip(alpha, 0, 1)[..., None] * 255
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a], -1).astype(np.uint8), "RGBA")


def save(img, name):
    img.save(OUT / name, optimize=True)


def poly_mask(polys, margin=0):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon(p, fill=255)
    if margin:
        m = m.filter(ImageFilter.MaxFilter(2 * margin + 1))
    return np.asarray(m) > 0


def cat_mask(box):
    """The ginger fur as a mask: orange pixels, specks removed and holes in the shadows filled."""
    x0, y0, x1, y1 = box
    c = ROOM[y0:y1, x0:x1]
    m = (((c[..., 0] - c[..., 2]) > 45) & (c[..., 0] > 90)).astype(np.uint8) * 255
    im = Image.fromarray(m).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    im = im.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    filled = im.copy()
    ImageDraw.floodfill(filled, (0, 0), 128)            # the background, reached from the corner
    return (np.asarray(im) > 0) | (np.asarray(filled) != 128)   # whatever it did not reach is a hole


# ---------------------------------------------------------------------------------------- rain

def free_glass(cat):
    free = np.zeros((H, W), bool)
    gx0, gy0, gx1, gy1 = GLASS
    free[gy0:gy1, gx0:gx1] = True
    free &= ~poly_mask(OBSTACLES, MARGIN)
    free &= ~cat
    return free


def make_drops(free):
    """About N_DROPS trickles: [x, y0, length, n, phase, active, trail, size, k, surge].

    A drop crosses the glass n times per 20 minute cycle; it moves during the first `active`
    share of each crossing, in k stop-and-go surges, and is gone for the rest.
    """
    drops = []
    tries = 0
    while len(drops) < N_DROPS and tries < 20000:
        tries += 1
        x = int(RNG.integers(GLASS[0] + 12, GLASS[2] - 12))
        y0 = int(RNG.uniform(0, 0.85) ** 1.2 * GLASS[3])
        col = free[:, x - 3:x + 4].all(axis=1)
        if not col[y0]:
            continue
        end = y0 + int(RNG.integers(*LENGTH))
        run = np.nonzero(~col[y0:min(end, H)])[0]
        end = y0 + int(run[0]) if len(run) else min(end, GLASS[3])
        length = end - y0
        if length < 90 or any(abs(d[0] - x) < 26 and abs(d[1] - y0) < 200 for d in drops):
            continue
        active = round(float(RNG.uniform(0.45, 0.8)), 2)
        speed = RNG.uniform(*SPEED)
        n = max(8, round(speed * active * 1200 / length))
        drops.append([x, y0, length, n, round(float(RNG.random()), 3), active,
                      int(RNG.integers(24, 150)), round(float(RNG.uniform(0.75, 1.35)), 2),
                      int(RNG.integers(2, 5)), round(float(RNG.uniform(0.5, 0.9)), 2)])
    return drops


def make_bead():
    w, h = 14, 18
    yy, xx = (np.mgrid[0:h * SS, 0:w * SS].astype(np.float32) + 0.5) / SS
    u, v = (xx - w / 2) / 3.1, (yy - 9.5) / 4.3
    egg = u * u + (v / (1 + 0.12 * np.clip(-v, 0, 1))) ** 2    # a little narrower at the top
    body = smoothstep(1.0, 0.82, egg)
    halo = smoothstep(1.9, 1.0, egg) * 0.5
    rgb = np.zeros((h * SS, w * SS, 3), np.float32) + [150, 178, 225]
    alpha = 0.22 * body + 0.28 * halo * (1 - body)
    rgb = rgb * (1 - 0.7 * (halo * (1 - body))[..., None])              # a dark rim around the drop
    low = smoothstep(0.35, 0.95, v) * smoothstep(1.0, 0.5, np.abs(u) + 0.2) * body    # light gathers at the bottom
    rgb = rgb + (255 - rgb) * low[..., None]
    alpha = np.maximum(alpha, 0.55 * low)
    spec = np.exp(-(((xx - 5.6) / 0.85) ** 2 + ((yy - 7.2) / 1.0) ** 2))
    rgb = rgb + (255 - rgb) * spec[..., None]
    alpha = np.maximum(alpha, 0.95 * spec)
    save(rgba(rgb, alpha).resize((w, h), Image.LANCZOS), "bead.png")


def make_trail():
    w, h = 6, 64
    yy, xx = np.mgrid[0:h * SS, 0:w * SS].astype(np.float32) / SS
    t = yy / h
    width = 0.7 + 0.5 * t
    wobble = 0.35 * np.sin(t * 17 + 1.3)
    a = np.exp(-(((xx - w / 2 - wobble) / width) ** 2)) * (0.62 * smoothstep(0, 1, t) ** 1.5)
    rgb = np.zeros(a.shape + (3,), np.float32) + [196, 216, 248]
    save(rgba(rgb, a).resize((w, h), Image.LANCZOS), "trail.png")


# ---------------------------------------------------------------------------------------- steam

def make_steam_patch():
    """Paint the baked wisp out: a ribbon along STEAM_PATH is filled from its surroundings."""
    px = [p[1] for p in STEAM_PATH][::-1]
    cxs = [p[0] for p in STEAM_PATH][::-1]
    hws = [p[2] for p in STEAM_PATH][::-1]
    ys = np.arange(px[0] - 2, px[-1] + 1)
    cx, hw = np.interp(ys, px, cxs), np.interp(ys, px, hws)
    x0, x1 = int(min(cxs) - max(hws) - 14), int(max(cxs) + max(hws) + 14)
    y0, y1 = int(ys[0]), int(ys[-1]) + 1
    xs = np.arange(x0, x1)
    hard = (np.abs(xs[None, :] - cx[:, None]) <= hw[:, None]).astype(np.float32)
    mask = blur(hard, 3.0)
    region = ROOM[y0:y1, x0:x1].copy()
    known = blur(hard, 4.0) <= 0.01
    fill = region.copy()
    for r in range(fill.shape[0]):                      # start from a row-wise blend of both sides
        kx = np.nonzero(known[r])[0]
        for c in range(3):
            fill[r, :, c] = np.interp(np.arange(fill.shape[1]), kx, region[r, kx, c])
    for _ in range(500):                                # then relax it into the surroundings
        avg = fill.copy()
        avg[1:-1, 1:-1] = 0.25 * (fill[:-2, 1:-1] + fill[2:, 1:-1] + fill[1:-1, :-2] + fill[1:-1, 2:])
        fill = np.where(known[..., None], region, avg)
    high = (region - np.stack([blur(region[..., c], 2.0) for c in range(3)], -1))[known]
    grain = 1.48 * np.median(np.abs(high - np.median(high)))        # robust, so painted specks do not count
    noise = np.stack([blur(RNG.normal(0, 1, known.shape), 0.8)] * 3, -1) * grain * 1.5
    save(rgba(fill + noise, mask), "steam_patch.png")
    return x0, y0


def make_wisps():
    """Three soft S-shaped wisps side by side, each fading in at its foot and out at its head."""
    w, h = WISP
    sheet = np.zeros((h * SS, w * 3 * SS, 4), np.float32)
    yy, xx = np.mgrid[0:h * SS, 0:w * SS].astype(np.float32) / SS
    shapes = [(1.15, 0.0, 6.5), (1.45, 2.1, 7.5), (0.9, 4.0, 6.0)]     # waves per sprite, phase, amplitude
    for i, (waves, phase, amp) in enumerate(shapes):
        a = np.zeros_like(xx)
        for s in np.linspace(0, 1, 260):
            y = h - 2 - s * (h - 4)
            x = w / 2 + amp * (0.35 + 0.65 * s) * np.sin(2 * np.pi * waves * s + phase)
            r = 2.6 + 3.2 * s
            env = smoothstep(0, 0.22, s) * (1 - smoothstep(0.55, 1.0, s))
            a = np.maximum(a, env * np.exp(-(((xx - x) / r) ** 2 + ((yy - y) / (r * 1.4)) ** 2)))
        edge = np.clip(a * 1.5, 0, 1) ** 1.4                      # a soft body with a firmer edge
        core = np.clip((a - 0.45) * 2.2, 0, 1)
        rgb = np.zeros(a.shape + (3,), np.float32) + [214, 168, 138]
        rgb = rgb + (np.array([246, 214, 184], np.float32) - rgb) * core[..., None]
        sheet[:, i * w * SS:(i + 1) * w * SS, :3] = rgb
        sheet[:, i * w * SS:(i + 1) * w * SS, 3] = edge * 0.78
    save(rgba(sheet[..., :3], sheet[..., 3]).resize((w * 3, h), Image.LANCZOS), "steam.png")


# ---------------------------------------------------------------------------------------- vinyl

def make_label():
    """The label as the painting has it, but smooth: its painted rings and marks are blurred away."""
    cx, cy, rx, ry = LABEL["cx"], LABEL["cy"], LABEL["rx"], LABEL["ry"]
    x0, y0, x1, y1 = int(cx - rx) - 4, int(cy - ry) - 4, int(cx + rx) + 5, int(cy + ry) + 5
    reg = ROOM[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    d = ((xx - cx) / (rx - 2.5)) ** 2 + ((yy - cy) / (ry - 2.0)) ** 2
    bad = ((d >= 1) | (reg.mean(-1) < 120)).astype(np.float32)          # outside, spindle, dark lines
    valid = (blur(bad, 1.5) <= 0.05).astype(np.float32)
    num = np.stack([blur(reg[..., c] * valid, 9) for c in range(3)], -1)
    base = num / np.maximum(blur(valid, 9), 1e-3)[..., None]
    alpha = smoothstep(1.0, 0.8, np.sqrt(((xx - cx) / (rx - 2.0)) ** 2 + ((yy - cy) / (ry - 1.6)) ** 2))
    save(rgba(base, alpha), "label.png")
    return x0, y0


def make_spindle():
    x0, y0, x1, y1 = SPINDLE_BOX
    reg = ROOM[y0:y1, x0:x1]
    save(rgba(reg, smoothstep(125, 80, reg.mean(-1))), "spindle.png")


def ink_frame(turn):
    """The pressed design turned by `turn` degrees (clockwise from above) and seen in the label's
    perspective, so every frame is drawn straight into the ellipse instead of squashing a turning
    sprite on screen, which would alias. Oxblood and orange marks, lopsided on purpose so that the
    turning shows; the middle stays clear for the spindle."""
    r0 = INK["r"]
    w, h = 2 * (r0 + 6), INK_H
    yy, xx = (np.mgrid[0:h * SS, 0:w * SS].astype(np.float32) + 0.5) / SS
    xx -= w / 2
    yy = (yy - h / 2) / SQUASH                                   # back to the label's own plane
    r = np.hypot(xx, yy)
    th = (np.degrees(np.arctan2(yy, xx)) - turn + 360) % 360
    red, orange, brown = (118, 30, 26), (212, 92, 34), (58, 26, 22)
    rgb = np.zeros(r.shape + (3,), np.float32)
    alpha = np.zeros(r.shape, np.float32)

    def ink(mask, colour, strength=0.86):
        nonlocal rgb, alpha
        m = np.clip(mask, 0, 1)
        rgb = rgb * (1 - m[..., None]) + np.asarray(colour, np.float32) * m[..., None]
        alpha = np.maximum(alpha, m * strength)

    def band(a, b):
        return smoothstep(a - 0.5, a + 0.3, r) * smoothstep(b + 0.5, b - 0.3, r)

    def arc(t0, t1):
        t = (th - t0) % 360
        return smoothstep(-1.0, 1.0, t) * smoothstep(t1 - t0 + 1.0, t1 - t0 - 1.0, t)

    rad = np.radians(th)
    ink(band(r0 - 4.5, r0 - 3.0), red)                                                   # outer hairline
    ink(band(r0 - 8.5, r0 - 7.8), brown, 0.6)
    ticks = (np.sin(rad * 72 + 0.6) > 0.1) * (1 + 0.8 * (np.sin(rad * 11) > 0.3))
    ink(band(r0 - 7.2, r0 - 4.8) * np.clip(ticks, 0, 1) * (1 - arc(255, 300)), brown, 0.75)   # tick ring with a gap
    ink(band(24, 55) * arc(20, 205), red)                                                # big oxblood half moon
    ink(band(24, 55) * arc(210, 262), orange)                                            # orange wedge after it
    ink(band(40, 42.2) * arc(268, 350), orange, 0.9)                                     # thin orange arc
    ink(band(46, 47.4) * arc(285, 332), brown, 0.8)
    ink(band(58, 64) * arc(100, 150), orange, 0.85)                                      # stubby bands on the rim
    ink(band(58, 64) * arc(158, 172), red, 0.85)
    ink(band(26, 54) * arc(30, 36), brown, 0.7)                                          # fine lines cut into the half moon
    ink(band(26, 54) * arc(52, 54), brown, 0.7)
    ink(band(26, 54) * arc(160, 163), brown, 0.7)
    for ang, rr, size, colour in ((300, 58, 2.6, orange), (312, 58, 1.7, orange), (322, 58, 1.1, orange),
                                  (236, 17.5, 2.4, red), (74, 66, 2.0, orange)):
        px, py = rr * np.cos(np.radians(ang + turn)), rr * np.sin(np.radians(ang + turn))
        ink(smoothstep(size + 0.4, size - 0.4, np.hypot(xx - px, yy - py)), colour, 0.9)
    alpha = alpha * smoothstep(13, 15.5, r)                                              # keep the spindle free
    return rgba(rgb, alpha).resize((w, h), Image.LANCZOS)


def make_ink():
    """INK_FRAMES frames of one turn, stacked in ink.png; the scene shows one per clock step."""
    frames = [ink_frame(360 * i / INK_FRAMES) for i in range(INK_FRAMES)]
    sheet = Image.new("RGBA", (frames[0].width, INK_H * INK_FRAMES))
    for i, f in enumerate(frames):
        sheet.paste(f, (0, i * INK_H))
    save(sheet, "ink.png")
    return sheet.width


def make_glint():
    w, h = 40, 6
    yy, xx = (np.mgrid[0:h * SS, 0:w * SS].astype(np.float32) + 0.5) / SS
    a = np.exp(-(((yy - h / 2) / 0.9) ** 2)) * np.sin(np.pi * np.clip(xx / w, 0, 1)) ** 1.6
    rgb = np.zeros(a.shape + (3,), np.float32) + [255, 206, 150]
    save(rgba(rgb, a).resize((w, h), Image.LANCZOS), "glint.png")


def make_glints():
    """[radius, start angle, length scale, brightness] of each orbiting groove glint."""
    radii = np.sort(RNG.uniform(DISC["rmin"], DISC["rmax"], N_GLINTS))
    start = (np.arange(N_GLINTS) * 360 / N_GLINTS + RNG.uniform(-12, 12, N_GLINTS)) % 360
    RNG.shuffle(start)
    return [[round(float(r), 1), round(float(a), 1), round(float(RNG.uniform(0.6, 1.3)), 2),
             round(float(RNG.uniform(0.35, 0.8)), 2)] for r, a in zip(radii, start)]


# ---------------------------------------------------------------------------------------- cat

def make_cat():
    x0, y0, x1, y1 = CAT_BOX
    m = cat_mask(CAT_BOX).astype(np.uint8) * 255
    m = blur(np.asarray(Image.fromarray(m).filter(ImageFilter.MaxFilter(3)), np.float32) / 255, 1.3)
    yy = np.arange(y0, y1, dtype=np.float32)[:, None]
    m = m * smoothstep(y1, y1 - 70, yy)                     # the belly and tail stay with the painting
    save(rgba(ROOM[y0:y1, x0:x1], m), "cat.png")
    a, b, c, d = CAT_RISE
    centres = x0 + (np.arange((x1 - x0) // CAT_SLICE) + 0.5) * CAT_SLICE
    amp = smoothstep(a, b, centres) * (1 - smoothstep(c, d, centres))
    return [[i, round(float(v), 2)] for i, v in enumerate(amp) if v > 0.02]


# ---------------------------------------------------------------------------------------- main

def js(v):
    return json.dumps(v, separators=(", ", ": "))


def main():
    full = np.zeros((H, W), bool)                           # the whole cat, head included, for the rain
    full[880:1280, 1470:2100] = cat_mask((1470, 880, 2100, 1280))

    drops = make_drops(free_glass(full))
    make_bead()
    make_trail()
    steam_at = make_steam_patch()
    make_wisps()
    label_at = make_label()
    make_spindle()
    ink_w = make_ink()
    make_glint()
    glints = make_glints()
    slices = make_cat()

    x0, y0, x1, y1 = CAT_BOX
    ink_at = [INK["cx"] - ink_w // 2, INK["cy"] - INK_H // 2]
    lines = [
        ".pragma library",
        "",
        "// Generated by tools/side_b.py together with the PNGs here; do not edit by hand.",
        "// Positions are in painting pixels (3440x1440).",
        "",
        "// The cat's back: cut-out position, size, slice width and [slice, share of the rise].",
        f"var CAT = {{ x: {x0}, y: {y0}, w: {x1 - x0}, h: {y1 - y0}, slice: {CAT_SLICE}, slices: {js(slices)} }}",
        "",
        "// Painted-out steam patch, where the wisps start (middle of their foot, rim height) and",
        "// the size of one wisp.",
        f"var STEAM = {{ patch: {js(list(steam_at))}, x: {STEAM_FOOT[0]}, y: {STEAM_FOOT[1]}, w: {WISP[0]}, h: {WISP[1]} }}",
        "",
        "// Label patch, the ink frames (top-left, size of one, count), the spindle, the disc's",
        "// centre and squash; the groove glints orbit it as [radius, start angle, length scale,",
        "// brightness].",
        f"var VINYL = {{ label: {js(list(label_at))}, ink: {js(ink_at)}, size: {js([ink_w, INK_H])}, frames: {INK_FRAMES},",
        f"    spindle: {js(list(SPINDLE_BOX[:2]))}, disc: {js([DISC['cx'], DISC['cy'], DISC['k']])},",
        f"    glints: {js(glints)} }}",
        "",
        "// Trickles on the glass: x, y0, path length, crossings per cycle, phase, share of a crossing",
        "// spent moving, trail length, bead scale, surges per crossing, surge depth.",
        "var DROPS = [",
        ",\n".join("    " + js(d) for d in drops),
        "]",
        "",
    ]
    (OUT / "art.js").write_text("\n".join(lines))
    print(f"{len(drops)} drops, {len(slices)} cat slices, {len(glints)} glints")


if __name__ == "__main__":
    main()
