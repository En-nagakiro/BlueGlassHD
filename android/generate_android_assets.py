# -*- coding: utf-8 -*-
"""
Generate 100% original, zero-copyrighted Android adaptive icon & presplash assets
for Blue Glass Engine (Tsukihime Classic HD Shell APK).

Outputs (inside android/):
  - android-icon_foreground.png  (432x432 RGBA, moon emblem centered inside safe zone)
  - android-icon_background.png  (432x432 RGB opaque cobalt gradient)
  - android-presplash.jpg        (1280x720 RGB with 1px solid border #0c1428 per Ren'Py docs)
"""

import os
import numpy as np
from PIL import Image, ImageDraw

ANDROID_DIR = os.path.dirname(os.path.abspath(__file__))


def generate_adaptive_icons(out_dir=ANDROID_DIR):
    """Build 432x432 adaptive icon foreground (RGBA) and background (RGB) layers."""
    size = 432
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cx, cy = size / 2.0, size / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)

    # Background: full-bleed opaque deep cobalt twilight gradient
    nx = xx / float(size)
    ny = yy / float(size)
    bg = np.zeros((size, size, 3), dtype=np.uint8)
    bg[:, :, 0] = np.clip(12 + 24 * nx + 16 * ny, 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(22 + 38 * nx + 22 * ny, 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(62 + 74 * nx + 48 * ny, 0, 255).astype(np.uint8)
    # Subtle radial bloom behind moon
    bloom = np.exp(-((r / 170.0) ** 2.0))
    bg[:, :, 0] = np.clip(bg[:, :, 0] + bloom * 26.0, 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(bg[:, :, 1] + bloom * 56.0, 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(bg[:, :, 2] + bloom * 88.0, 0, 255).astype(np.uint8)

    bg_im = Image.fromarray(bg, mode="RGB")
    bg_path = os.path.join(out_dir, "android-icon_background.png")
    bg_im.save(bg_path, format="PNG", optimize=True)

    # Foreground: transparent RGBA with crisp lunar glow + pearl moon well within 132..264px safe area
    fg = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    glow = np.exp(-((r / 128.0) ** 2.0))
    g_arr = np.zeros((size, size, 4), dtype=np.uint8)
    g_arr[:, :, 0] = 132
    g_arr[:, :, 1] = 198
    g_arr[:, :, 2] = 255
    g_arr[:, :, 3] = np.clip(glow * 155.0, 0, 255).astype(np.uint8)
    fg.alpha_composite(Image.fromarray(g_arr, mode="RGBA"))

    # Outer delicate glass ring (r ~ 104px, safely inside 264px adaptive mask diameter)
    ring = np.exp(-(((r - 104.0) / 2.2) ** 2.0))
    r_arr = np.zeros((size, size, 4), dtype=np.uint8)
    r_arr[:, :, 0] = 196
    r_arr[:, :, 1] = 226
    r_arr[:, :, 2] = 255
    r_arr[:, :, 3] = np.clip(ring * 120.0, 0, 255).astype(np.uint8)
    fg.alpha_composite(Image.fromarray(r_arr, mode="RGBA"))

    # Full pearl moon disc (radius 84px -> diameter 168px inside safe circle)
    disc = np.clip((84.0 - r) / 3.0, 0.0, 1.0)
    m_arr = np.zeros((size, size, 4), dtype=np.uint8)
    shade = np.clip(1.0 - 0.14 * ((xx - cx + 28.0) / 96.0) ** 2, 0.82, 1.0)
    m_arr[:, :, 0] = np.clip(234 * shade, 0, 255).astype(np.uint8)
    m_arr[:, :, 1] = np.clip(242 * shade, 0, 255).astype(np.uint8)
    m_arr[:, :, 2] = 255
    m_arr[:, :, 3] = np.clip(disc * 255.0, 0, 255).astype(np.uint8)
    fg.alpha_composite(Image.fromarray(m_arr, mode="RGBA"))

    fg_path = os.path.join(out_dir, "android-icon_foreground.png")
    fg.save(fg_path, format="PNG", optimize=True)
    return bg_path, fg_path


def generate_presplash(out_dir=ANDROID_DIR):
    """Build 1280x720 RGB presplash with a 1px monocolored #0c1428 border (Ren'Py requirement)."""
    w, h = 1280, 720
    border_rgb = (12, 20, 40)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2.0, h / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)

    # Smooth radial vignette that settles cleanly to border_rgb at edges
    edge_fade = np.exp(-(((xx - cx) / 520.0) ** 2 + ((yy - cy) / 300.0) ** 2))
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[:, :, 0] = border_rgb[0] + edge_fade * 14.0
    img[:, :, 1] = border_rgb[1] + edge_fade * 28.0
    img[:, :, 2] = border_rgb[2] + edge_fade * 58.0

    # Soft lunar halo + crescent-lit pearl moon
    halo = np.exp(-((r / 195.0) ** 2.0))
    img[:, :, 0] += halo * 62.0
    img[:, :, 1] += halo * 108.0
    img[:, :, 2] += halo * 164.0

    # Thin concentric glass halo ring
    ring = np.exp(-(((r - 122.0) / 2.0) ** 2.0))
    img[:, :, 0] += ring * 70.0
    img[:, :, 1] += ring * 96.0
    img[:, :, 2] += ring * 130.0

    # Full moon disc (radius 96px)
    disc = np.clip((96.0 - r) / 2.8, 0.0, 1.0)
    shade = np.clip(1.0 - 0.14 * ((xx - cx + 32.0) / 110.0) ** 2, 0.82, 1.0)
    moon_r = 234.0 * shade
    moon_g = 242.0 * shade
    moon_b = 255.0
    img[:, :, 0] = img[:, :, 0] * (1.0 - disc) + moon_r * disc
    img[:, :, 1] = img[:, :, 1] * (1.0 - disc) + moon_g * disc
    img[:, :, 2] = img[:, :, 2] * (1.0 - disc) + moon_b * disc

    arr = np.clip(img, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, mode="RGB")

    # Enforce exact 1px monocolored border required by Ren'Py android-presplash.jpg spec
    draw = ImageDraw.Draw(im)
    draw.rectangle([0, 0, w - 1, h - 1], outline=border_rgb, width=2)

    out_path = os.path.join(out_dir, "android-presplash.jpg")
    im.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path


def main():
    os.makedirs(ANDROID_DIR, exist_ok=True)
    bg_p, fg_p = generate_adaptive_icons(ANDROID_DIR)
    pre_p = generate_presplash(ANDROID_DIR)
    print(f"[OK] Generated Android icon & presplash assets:")
    for p in (bg_p, fg_p, pre_p):
        print(f"  - {os.path.relpath(p, os.path.dirname(ANDROID_DIR))} ({os.path.getsize(p):,} B)")


if __name__ == "__main__":
    main()
