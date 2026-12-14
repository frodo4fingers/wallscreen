#!/usr/bin/env python3
"""Generate the sprites for the "Lantern Tide" style.

The style animates a baked blue-hour painting of a fishing village (harbour.jpg, never changed
by this script). Two things are derived here:

  lantern.png  one paper sky lantern with its halo, drawn procedurally at 4x and scaled down;
               the scene scales, tilts and fades copies of it into a drifting flock
  glints.png   the warm reflections of the house lights on the water, cut out of the painting
               as many small tiles, each a brighter copy of its own pixels with an alpha mask;
               the scene lets each tile pulse and move a few pixels, and the rest of the
               painting stays still
  art.js       where each tile sits in the painting and in glints.png

Usage: python3 tools/lantern_tide.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "package/contents/ui/styles/lantern"

SIZE, SS = 256, 4                  # sprite canvas in pixels and its supersampling factor
BODY_W, BODY_H = 88, 112           # widest part of the paper body and its height, before the opening
CENTRE = (128, 128)                # body centre on the canvas

# Water with reflections: x from the first reflected column, y from the waterline of the houses.
WATER_X, WATER_Y = 1940, 930
FEATHER = 10                       # cross-fade width in pixels where tiles meet
Y_CUTS = [WATER_Y, 1085, 1255, 1440]
MIN_TILE = 300                     # tiles with less glint than this (alpha sum) stay baked
MAX_TILE_W = 240


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(t, stops):
    """Piecewise-linear colour ramp; stops is [(position, (r, g, b)), ...] sorted by position."""
    pos = [p for p, _ in stops]
    return np.stack([np.interp(t, pos, [c[i] for _, c in stops]) for i in range(3)], -1)


def noise(n, rng, cells):
    """Smooth value noise in -1..1 on an n x n grid."""
    small = Image.fromarray((rng.random((cells, cells)) * 255).astype(np.uint8))
    return np.asarray(small.resize((n, n), Image.BICUBIC), np.float32) / 127.5 - 1


def make_lantern():
    n = SIZE * SS
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    cx, cy = CENTRE[0] * SS, CENTRE[1] * SS
    half = BODY_W * SS / 2
    top = cy - BODY_H * SS / 2 - 4 * SS
    bottom = top + BODY_H * SS             # centre of the lip ellipse
    ry = 0.13 * half                       # the opening seen slightly from below
    t = (yy - top) / (bottom - top)
    dome = np.sqrt(np.clip(1 - ((0.3 - t) / 0.3) ** 2, 0, 1))
    hw = half * np.where(t < 0.3, 0.3 + 0.7 * dome,
                         1 - 0.28 * np.clip((t - 0.3) / 0.7, 0, 1) ** 1.3)
    dx = xx - cx
    u = np.clip(dx / hw, -1, 1)
    cyl = np.sqrt(1 - u * u)
    side = (t >= 0) & (t <= 1) & (np.abs(dx) <= hw)
    rim_r = half * 0.72
    below = (yy > bottom) & ((dx / rim_r) ** 2 + ((yy - bottom) / ry) ** 2 <= 1)
    inside = side | below

    # Paper lit from inside: deep red at the shaded crown, golden near the flame.
    g = np.clip(t, 0, 1) ** 1.5
    col = ramp(g, [(0, (168, 42, 28)), (0.35, (222, 92, 34)), (0.7, (250, 148, 48)), (1, (255, 208, 108))])
    col *= (0.66 + 0.34 * cyl ** 0.7)[..., None]
    glow = np.exp(-((u / 0.95) ** 2 + ((1 - t) / 0.5) ** 2))
    col += np.array([255, 214, 130], np.float32) * (0.32 * glow)[..., None]

    # Seams, hoop rings and the paper's uneven grain.
    seam = np.zeros_like(t)
    for k in range(-3, 4):
        d = np.abs(dx - hw * np.sin(k * np.pi / 7.5))
        seam = np.maximum(seam, np.exp(-(d / (1.3 * SS)) ** 2))
    ring = sum(np.exp(-((yy - (top + (bottom - top) * f)) / (w * SS)) ** 2) for f, w in ((0.46, 1.6), (0.84, 1.1)))
    grain = noise(n, rng, 64) * 0.035 + noise(n, rng, 9) * 0.05
    col *= (1 - 0.2 * seam - 0.16 * np.clip(ring, 0, 1) + grain)[..., None]
    crown = smoothstep(0.1, 0.0, t)
    col *= (1 - 0.35 * crown)[..., None]
    cap = np.exp(-((dx / (0.16 * half)) ** 2 + ((yy - top) / (2.5 * SS)) ** 2))
    col = col * (1 - 0.6 * cap)[..., None]

    # Lip: a dark amber hoop, then the bright opening below it.
    lip = smoothstep(0.93, 0.955, t)
    col = col * (1 - lip[..., None]) + np.array([132, 62, 24], np.float32) * lip[..., None]
    col = np.where(below[..., None], np.array([132, 62, 24], np.float32), col)
    opening = (dx / (rim_r * 0.86)) ** 2 + ((yy - bottom) / (ry * 0.74)) ** 2
    lit = ramp(np.clip(opening, 0, 1), [(0, (255, 248, 214)), (0.5, (255, 226, 150)), (1, (255, 190, 90))])
    col = np.where((opening <= 1)[..., None] & (yy >= bottom - ry * 0.74)[..., None], lit, col)

    body_a = inside.astype(np.float32)
    body = np.dstack([np.clip(col, 0, 255), body_a * 255])
    body = np.asarray(Image.fromarray(body.round().astype(np.uint8), "RGBA").resize((SIZE, SIZE), Image.LANCZOS),
                      np.float32)

    # Soft halo behind the body, centred on the lit lower half.
    py, px = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    d = np.hypot(px - CENTRE[0], py - (CENTRE[1] + 14))
    halo_a = (0.6 * np.exp(-(d / 34) ** 2) + 0.3 * np.exp(-(d / 74) ** 2)) * smoothstep(124, 88, d)
    halo_rgb = np.array([255, 150, 64], np.float32)

    a = body[..., 3:] / 255
    prem = body[..., :3] / 255 * a + halo_rgb / 255 * halo_a[..., None] * (1 - a)
    alpha = a[..., 0] + halo_a * (1 - a[..., 0])
    rgb = prem / np.maximum(alpha, 1e-4)[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 1) * 255, alpha * 255]).round().astype(np.uint8), "RGBA")


def weights(coord, cuts):
    """Partition of unity over the intervals between cuts, cross-fading over FEATHER at each cut."""
    steps = [smoothstep(c - FEATHER, c + FEATHER, coord) for c in cuts[1:-1]]
    lower = [np.ones_like(coord)] + steps
    upper = steps + [np.zeros_like(coord)]
    return [lo - up for lo, up in zip(lower, upper)]


def x_cuts(mask):
    """Column cuts through the gaps between reflected columns; wide runs are split at their valley."""
    prof = np.convolve(mask.sum(0), np.ones(9) / 9, "same")
    gap = prof < 6
    cuts, x = [0], 0
    while x < len(gap):
        if gap[x]:
            e = x
            while e < len(gap) and gap[e]:
                e += 1
            if 0 < x and e < len(gap):
                cuts.append((x + e) // 2)
            x = e
        else:
            x += 1
    cuts.append(len(gap))
    out = [cuts[0]]
    for a, b in zip(cuts, cuts[1:]):
        while b - a > MAX_TILE_W:
            lo, hi = a + int((b - a) * 0.3), a + int((b - a) * 0.7)
            a = lo + int(np.argmin(prof[lo:hi]))
            out.append(a)
        out.append(b)
    return out


def make_glints(painting):
    rgb = np.asarray(painting, np.float32)[WATER_Y:, WATER_X:]
    r, b = rgb[..., 0], rgb[..., 2]
    # The first rows are boat hulls and quay lamps, which must not move: fade the mask in below them.
    below_boats = smoothstep(960, 1010, np.arange(rgb.shape[0], dtype=np.float32) + WATER_Y)[:, None]
    warm = smoothstep(25, 80, r - b) * smoothstep(100, 170, r) * below_boats
    soft = np.asarray(Image.fromarray((warm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    bloom = np.asarray(Image.fromarray((warm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    # The tile colour is the painted colour made brighter; the bloom fringe is a plain amber.
    core = np.clip(rgb * 1.3 + np.array([14, 10, 0], np.float32), 0, 255)
    amber = np.array([255, 176, 84], np.float32)
    ha = 0.32 * bloom
    alpha = soft + (1 - soft) * ha
    col = (core * soft[..., None] + amber * (ha * (1 - soft))[..., None]) / np.maximum(alpha, 1e-4)[..., None]

    xs = np.arange(warm.shape[1], dtype=np.float32) + WATER_X
    ys = np.arange(warm.shape[0], dtype=np.float32) + WATER_Y
    cuts_x = [WATER_X + c for c in x_cuts(warm > 0.3)]
    tiles = []
    columns = weights(xs, cuts_x)
    for wy in weights(ys, Y_CUTS):
        for wx in columns:
            a = alpha * wy[:, None] * wx[None, :]
            if a.sum() < MIN_TILE:
                continue
            ix = np.flatnonzero(a.max(0) >= 1 / 255)
            iy = np.flatnonzero(a.max(1) >= 1 / 255)
            sx, sy = slice(ix[0], ix[-1] + 1), slice(iy[0], iy[-1] + 1)
            img = np.dstack([col[sy, sx], a[sy, sx] * 255]).round().astype(np.uint8)
            img[img[..., 3] == 0, :3] = 0
            tiles.append((ix[0] + WATER_X, iy[0] + WATER_Y, img))

    # One tall strip: tile i sits at y = sum of the heights above it.
    atlas = np.zeros((sum(t[2].shape[0] for t in tiles), max(t[2].shape[1] for t in tiles), 4), np.uint8)
    rows, y = [], 0
    for x0, y0, img in tiles:
        h, w = img.shape[:2]
        atlas[y:y + h, :w] = img
        rows.append([int(x0), int(y0), w, h, y])
        y += h
    return Image.fromarray(atlas, "RGBA"), rows


def main():
    make_lantern().save(OUT / "lantern.png", optimize=True)
    atlas, rows = make_glints(Image.open(OUT / "harbour.jpg").convert("RGB"))
    atlas.save(OUT / "glints.png", optimize=True)
    tiles = ",\n    ".join(str(r) for r in rows)
    (OUT / "art.js").write_text(
        ".pragma library\n\n"
        "// Generated by tools/lantern_tide.py together with the PNGs here; do not edit by hand.\n\n"
        "// x, y, width and height of each glint tile in the painting, and its y in glints.png\n"
        f"var GLINTS = [\n    {tiles}\n]\n")
    for f in sorted(OUT.iterdir()):
        print(f"{f.name}: {f.stat().st_size / 1e3:.0f} kB")
    print(f"{len(rows)} glint tiles, atlas {atlas.size[0]}x{atlas.size[1]}")


if __name__ == "__main__":
    main()
