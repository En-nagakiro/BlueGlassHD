# -*- coding: utf-8 -*-
"""
Tsukihime Classic HD - Plan A "Frosted Mist" (薄雾琉璃) UI Asset Builder
=========================================================================
Generates:
  1. Verifies 100% open-source (SIL OFL 1.1 / IPA v1.0) fonts in game/fonts/
  2. Option B Asymmetric Title Backdrop (gui/main_menu.webp)
  3. Silky 16-bit dithered Frosted Mist inner backdrop (gui/game_menu.webp) - ZERO ghost blobs!
  4. Monochrome Frosted Mist Flowchart rounded masks, rims, badges & bottom scrim gradients
  5. Full 2x-supersampled 9-slice rounded frosted-glass cards, capsule pills,
     iOS/macOS pill toggle switches, circular-thumb sliders, soft dots & aspect schematics
"""

import os
import io
import struct
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "Tsukihime_HD", "game")
GUI_DIR = os.path.join(GAME, "gui")
MIST_DIR = os.path.join(GUI_DIR, "mist")
FONTS_DIR = os.path.join(GAME, "fonts")
NSA_PATH = os.environ.get("TSUKIHIME_NSA", "")


def bundle_fonts():
    """Verify the 100% open-source (SIL OFL 1.1 / IPA v1.0) bundled font suite in game/fonts/."""
    os.makedirs(FONTS_DIR, exist_ok=True)
    required = [
        "lxgw_xihei.ttf",
        "notoserif_sc.otf",
        "lxgw_wenkai.ttf",
        "notosans_med.otf",
        "lora_reg.ttf",
        "lora_italic.ttf",
        "LICENSES.txt",
    ]
    for fn in required:
        p = os.path.join(FONTS_DIR, fn)
        if os.path.exists(p):
            print(f"[OK] Open-source font asset present: fonts/{fn}")
        else:
            print(f"[WARN] Missing open-source font asset: fonts/{fn}")


def draw_rr_sprite(w, h, radius, fill, outline=None, outline_w=1, top_highlight=None, pad=0, shadow=None):
    """Render a 2x supersampled crisp anti-aliased rounded-rectangle RGBA sprite."""
    S = 2
    tw, th = (w + pad * 2) * S, (h + pad * 2) * S
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    if shadow:
        scol, sblur, soffy = shadow
        sl = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sl)
        sd.rounded_rectangle(
            [pad * S, (pad + soffy) * S, (pad + w) * S - 1, (pad + h + soffy) * S - 1],
            radius=radius * S, fill=scol
        )
        sl = sl.filter(ImageFilter.GaussianBlur(radius=sblur * S))
        im.alpha_composite(sl)

    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = pad * S, pad * S, (pad + w) * S - 1, (pad + h) * S - 1
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius * S, fill=fill)

    if top_highlight:
        # Subtle inner specular top highlight sheen for frosted glass realism
        hl = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hl)
        hd.rounded_rectangle([x0 + S, y0 + S, x1 - S, y0 + S * 3], radius=max(1, (radius - 1) * S), fill=top_highlight)
        im.alpha_composite(hl)

    if outline:
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(
            [x0, y0, x1, y1], radius=radius * S, fill=None,
            outline=outline, width=max(1, int(round(outline_w * S)))
        )

    return im.resize((w + pad * 2, h + pad * 2), Image.Resampling.LANCZOS)


def make_silky_mesh(w, h, c_tl, c_br, glow_pos, glow_col, glow_rad, seed=11, grain=0.9):
    """Ultra-smooth 16-bit dithered ambient mesh gradient with zero banding and zero ghost blobs."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / float(w)
    ny = yy / float(h)
    t = np.clip(0.55 * nx + 0.45 * ny, 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)

    arr = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        arr[:, :, ch] = c_tl[ch] * (1.0 - t) + c_br[ch] * t

    gx, gy = glow_pos[0] * w, glow_pos[1] * h
    dist = np.sqrt(((xx - gx) / (w * glow_rad)) ** 2 + ((yy - gy) / (h * glow_rad * 1.3)) ** 2)
    g_w = np.exp(-(dist ** 2))
    for ch in range(3):
        arr[:, :, ch] += glow_col[ch] * g_w

    # Second subtle bottom-left mist lift for natural balance
    gx2, gy2 = 0.16 * w, 0.85 * h
    dist2 = np.sqrt(((xx - gx2) / (w * 0.48)) ** 2 + ((yy - gy2) / (h * 0.55)) ** 2)
    g_w2 = np.exp(-(dist2 ** 2))
    arr[:, :, 0] += 6.0 * g_w2
    arr[:, :, 1] += 9.0 * g_w2
    arr[:, :, 2] += 14.0 * g_w2

    rng = np.random.default_rng(seed)
    arr += rng.normal(0.0, grain, size=(h, w, 3)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def build_frosted_mist_sprites():
    os.makedirs(MIST_DIR, exist_ok=True)
    slider_dir = os.path.join(GUI_DIR, "slider")
    os.makedirs(slider_dir, exist_ok=True)

    # 1. Floating Left Rail & Frosted Glass Cards (9-slice ready: 96x96 with 24px borders)
    draw_rr_sprite(96, 96, 20, fill=(255, 255, 255, 13), outline=(220, 234, 250, 26), outline_w=1).save(os.path.join(MIST_DIR, "rail.png"))
    draw_rr_sprite(96, 96, 18, fill=(255, 255, 255, 14), outline=(220, 234, 250, 26), outline_w=1).save(os.path.join(MIST_DIR, "card.png"))
    draw_rr_sprite(96, 96, 18, fill=(255, 255, 255, 24), outline=(218, 234, 250, 56), outline_w=1).save(os.path.join(MIST_DIR, "card_hover.png"))
    draw_rr_sprite(96, 96, 18, fill=(158, 194, 228, 36), outline=(174, 208, 238, 145), outline_w=1.5).save(os.path.join(MIST_DIR, "card_sel.png"))
    draw_rr_sprite(96, 96, 22, fill=(20, 26, 38, 244), outline=(216, 232, 248, 52), outline_w=1).save(os.path.join(MIST_DIR, "modal.png"))

    # 1b. Uniform Rounded Corner Masks & Dark Thumbnail Backing (64x64, 9-slice ready)
    draw_rr_sprite(64, 64, 12, fill=(255, 255, 255, 255)).save(os.path.join(MIST_DIR, "mask_rr12.png"))
    draw_rr_sprite(64, 64, 10, fill=(255, 255, 255, 255)).save(os.path.join(MIST_DIR, "mask_rr10.png"))
    draw_rr_sprite(64, 64, 12, fill=(12, 16, 24, 255), outline=(220, 234, 250, 22), outline_w=1).save(os.path.join(MIST_DIR, "thumb_bg.png"))

    # 2. Segmented Capsule Track & Smooth Active/Hover/Danger/Gold Pills (80x48 & 80x40)
    draw_rr_sprite(80, 48, 24, fill=(8, 11, 18, 128), outline=(220, 234, 250, 24), outline_w=1).save(os.path.join(MIST_DIR, "seg_track.png"))
    draw_rr_sprite(80, 40, 20, fill=(168, 200, 232, 50), outline=(194, 220, 246, 108), outline_w=1).save(os.path.join(MIST_DIR, "pill_active.png"))
    draw_rr_sprite(80, 40, 20, fill=(255, 255, 255, 16), outline=(220, 234, 250, 34), outline_w=1).save(os.path.join(MIST_DIR, "pill_idle.png"))
    draw_rr_sprite(80, 40, 20, fill=(255, 255, 255, 28), outline=(220, 234, 250, 62), outline_w=1).save(os.path.join(MIST_DIR, "pill_hover.png"))
    draw_rr_sprite(80, 40, 20, fill=(212, 132, 146, 48), outline=(226, 156, 168, 118), outline_w=1).save(os.path.join(MIST_DIR, "pill_rose.png"))
    draw_rr_sprite(80, 40, 20, fill=(220, 196, 138, 44), outline=(234, 212, 158, 120), outline_w=1).save(os.path.join(MIST_DIR, "pill_gold.png"))

    # 3. Navigation & Tracklist Soft Rounded Capsules (80x46)
    draw_rr_sprite(80, 46, 14, fill=(168, 200, 232, 38), outline=(186, 216, 244, 82), outline_w=1).save(os.path.join(MIST_DIR, "nav_sel.png"))
    draw_rr_sprite(80, 46, 14, fill=(255, 255, 255, 15), outline=None).save(os.path.join(MIST_DIR, "nav_hover.png"))
    draw_rr_sprite(80, 46, 14, fill=(214, 134, 148, 28), outline=(226, 154, 168, 56), outline_w=1).save(os.path.join(MIST_DIR, "nav_rose_hover.png"))
    draw_rr_sprite(80, 46, 14, fill=(224, 200, 144, 30), outline=(234, 212, 158, 72), outline_w=1).save(os.path.join(MIST_DIR, "nav_gold_hover.png"))

    # 4. In-Game Choice Frosted Rounded Bars (96x66)
    draw_rr_sprite(96, 66, 16, fill=(14, 20, 30, 214), outline=(214, 228, 246, 52), outline_w=1).save(os.path.join(MIST_DIR, "choice_idle.png"))
    draw_rr_sprite(96, 66, 16, fill=(32, 46, 68, 234), outline=(174, 208, 238, 138), outline_w=1.5).save(os.path.join(MIST_DIR, "choice_hover.png"))

    # 5. Quick Menu Soft Floating Capsule
    draw_rr_sprite(80, 36, 18, fill=(12, 16, 24, 184), outline=(218, 232, 248, 30), outline_w=1).save(os.path.join(MIST_DIR, "quick_pill.png"))

    # 6. Modern Rounded Capsule Toggle Switches (60x32, 2x supersampled!)
    def make_toggle(on, track_col, fname):
        S = 2
        w, h = 60, 32
        im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([1, 1, w * S - 2, h * S - 2], radius=16 * S, fill=track_col, outline=(220, 234, 250, 44), width=2)
        # Soft drop shadow + pure white circular knob
        kx = (w - 27) * S if on else 5 * S
        ky = 5 * S
        kd = 22 * S
        sh = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.ellipse([kx, ky + 3, kx + kd, ky + kd + 3], fill=(0, 0, 0, 65))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=4))
        im.alpha_composite(sh)
        d = ImageDraw.Draw(im)
        d.ellipse([kx, ky, kx + kd, ky + kd], fill=(246, 250, 255, 255))
        im.resize((w, h), Image.Resampling.LANCZOS).save(os.path.join(MIST_DIR, fname))

    make_toggle(True,  (146, 184, 218, 235), "toggle_on.png")
    make_toggle(False, (255, 255, 255, 30),  "toggle_off.png")

    # 7. Smooth Rounded-Cap Sliders & Circular Soft-Shadow Knob (slider/hairline_*.png)
    S = 2
    # Filled track (32x22 -> rounded 6px bar centered vertically y=8..13)
    im = Image.new("RGBA", (32 * S, 22 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 8 * S, 32 * S - 1, 14 * S - 1], radius=3 * S, fill=(162, 198, 230, 240))
    im.resize((32, 22), Image.Resampling.LANCZOS).save(os.path.join(slider_dir, "hairline_fill.png"))

    # Unfilled track
    im = Image.new("RGBA", (32 * S, 22 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 8 * S, 32 * S - 1, 14 * S - 1], radius=3 * S, fill=(220, 232, 248, 38))
    im.resize((32, 22), Image.Resampling.LANCZOS).save(os.path.join(slider_dir, "hairline_track.png"))

    # Circular soft-shadow white thumb (22x22)
    def make_thumb(ring_col, radius_px, fname):
        tw = 22
        im = Image.new("RGBA", (tw * S, tw * S), (0, 0, 0, 0))
        sh = Image.new("RGBA", (tw * S, tw * S), (0, 0, 0, 0))
        cx = (tw * S) // 2
        r = radius_px * S
        ImageDraw.Draw(sh).ellipse([cx - r, cx - r + 3, cx + r, cx + r + 3], fill=(0, 0, 0, 75))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=4)))
        ImageDraw.Draw(im).ellipse([cx - r, cx - r, cx + r, cx + r], fill=(246, 250, 255, 255), outline=ring_col, width=4)
        im.resize((tw, tw), Image.Resampling.LANCZOS).save(os.path.join(slider_dir, fname))

    make_thumb((162, 198, 230, 255), 8, "hairline_thumb.png")
    make_thumb((212, 232, 250, 255), 9, "hairline_thumb_hover.png")

    # 8. Soft Anti-Aliased Indicator Dots (12x12)
    for col, fname in [
        ((162, 198, 230, 255), "dot_accent.png"),
        ((224, 200, 144, 255), "dot_gold.png"),
        ((134, 218, 190, 255), "dot_mint.png"),
        ((108, 124, 144, 180), "dot_dim.png"),
    ]:
        im = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([4, 4, 20, 20], fill=col)
        im.resize((12, 12), Image.Resampling.LANCZOS).save(os.path.join(MIST_DIR, fname))

    # 8a. Original Frosted Mist NVL Click-to-Continue Icons (4x supersampled -> 44x40 retina PNGs)
    # Displayed at ~0.5x scale (22x20 logical px at 33px story font) for crisp HiDPI & mobile scaling.
    def _draw_rounded_chevron(draw_obj, pts, width, color):
        draw_obj.line(pts, fill=color, width=width, joint="curve")
        r = width * 0.5
        for px, py in pts:
            draw_obj.ellipse([px - r, py - r, px + r, py + r], fill=color)

    def make_ctc_icon(chevrons, fname, halo_col=None):
        W4, H4 = 176, 160
        im = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))

        # Subtle dark legibility drop-shadow so icon stays clear over bright daytime CGs
        sh = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for pts, w_px, _col in chevrons:
            s_pts = [(x, y + 5) for (x, y) in pts]
            _draw_rounded_chevron(sd, s_pts, w_px + 4, (4, 8, 16, 180))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=6)))

        # Optional ultra-subtle lunar bloom for page-break distinction (never neon)
        if halo_col is not None:
            hl = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
            hd = ImageDraw.Draw(hl)
            for pts, w_px, _col in chevrons:
                _draw_rounded_chevron(hd, pts, w_px + 10, halo_col)
            im.alpha_composite(hl.filter(ImageFilter.GaussianBlur(radius=10)))

        # Crisp anti-aliased foreground strokes with rounded endcaps
        fg = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg)
        for pts, w_px, col in chevrons:
            _draw_rounded_chevron(fd, pts, w_px, col)
        im.alpha_composite(fg)
        im.resize((44, 40), Image.Resampling.LANCZOS).save(os.path.join(MIST_DIR, fname))

    # ctc_line.png: understated single downward chevron in translucent ice-white (#DCE6F2)
    make_ctc_icon(
        [
            ([(42, 62), (90, 110), (138, 62)], 16, (220, 230, 242, 240)),
        ],
        "ctc_line.png",
        halo_col=None,
    )
    # ctc_page.png: distinct stacked double downward chevron in softly brighter moon-ice (#A6CBE8)
    make_ctc_icon(
        [
            ([(44, 30), (90, 72), (136, 30)], 15, (166, 203, 232, 212)),
            ([(44, 82), (90, 126), (136, 82)], 17, (178, 215, 244, 255)),
        ],
        "ctc_page.png",
        halo_col=(166, 203, 232, 58),
    )

    # 8b. Restrained Monochrome Frosted-Mist Flowchart Node Rims, Badges & Meta Box
    draw_rr_sprite(64, 64, 10, fill=(15, 20, 30, 240), outline=(186, 204, 226, 28), outline_w=1).save(os.path.join(MIST_DIR, "fc_node_locked.png"))
    draw_rr_sprite(64, 64, 10, fill=None, outline=(206, 224, 244, 48), outline_w=1).save(os.path.join(MIST_DIR, "fc_node_rim_idle.png"))
    draw_rr_sprite(64, 64, 10, fill=None, outline=(172, 212, 244, 185), outline_w=1.5).save(os.path.join(MIST_DIR, "fc_node_rim_here.png"))
    draw_rr_sprite(64, 64, 10, fill=None, outline=(164, 210, 248, 215), outline_w=1.5).save(os.path.join(MIST_DIR, "fc_node_rim_hover.png"))
    draw_rr_sprite(64, 64, 10, fill=None, outline=(174, 220, 255, 248), outline_w=2).save(os.path.join(MIST_DIR, "fc_node_rim_sel.png"))
    draw_rr_sprite(44, 22, 6, fill=(10, 14, 22, 216), outline=(198, 218, 240, 56), outline_w=1).save(os.path.join(MIST_DIR, "fc_badge_bg.png"))
    draw_rr_sprite(64, 64, 12, fill=(10, 14, 22, 132), outline=(214, 228, 246, 26), outline_w=1).save(os.path.join(MIST_DIR, "fc_meta_box.png"))

    def make_bottom_scrim(w, h, start_ratio, max_alpha, fname):
        """Smooth vertical dark bottom scrim for crisp single-line captions over thumbnails & previews."""
        arr = np.zeros((h, w, 4), dtype=np.uint8)
        ny = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        t = np.clip((ny - start_ratio) / max(1e-4, 1.0 - start_ratio), 0.0, 1.0)
        s = t * t * (3.0 - 2.0 * t)
        arr[:, :, 0] = 8
        arr[:, :, 1] = 12
        arr[:, :, 2] = 20
        arr[:, :, 3] = np.clip(s * max_alpha, 0, 255).astype(np.uint8)
        Image.fromarray(arr, mode="RGBA").save(os.path.join(MIST_DIR, fname))

    make_bottom_scrim(16, 96, 0.36, 228.0, "fc_thumb_grad.png")
    make_bottom_scrim(16, 288, 0.56, 222.0, "fc_preview_grad.png")

    # 9. Rounded Miniature 16:9 Aspect Ratio Schematic Illustrations (160x90)
    def make_schematic(kind, selected, fname):
        S = 2
        w, h = 160, 90
        im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        inner_col = (154, 192, 226, 240) if selected else (106, 134, 166, 200)
        border_col = (210, 226, 244, 135) if selected else (200, 218, 238, 75)
        if kind == "ambient":
            d.rounded_rectangle([2, 2, w * S - 3, h * S - 3], radius=10 * S, fill=(68, 86, 110, 175), outline=border_col, width=2)
            d.rounded_rectangle([20 * S, 4 * S, (w - 20) * S, (h - 4) * S], radius=5 * S, fill=inner_col)
        elif kind == "black":
            d.rounded_rectangle([2, 2, w * S - 3, h * S - 3], radius=10 * S, fill=(14, 17, 24, 225), outline=border_col, width=2)
            d.rounded_rectangle([20 * S, 4 * S, (w - 20) * S, (h - 4) * S], radius=5 * S, fill=inner_col)
        else:
            d.rounded_rectangle([2, 2, w * S - 3, h * S - 3], radius=10 * S, fill=inner_col, outline=border_col, width=2)
        im.resize((w, h), Image.Resampling.LANCZOS).save(os.path.join(MIST_DIR, fname))

    for k in ("ambient", "black", "full"):
        make_schematic(k, False, f"sch_{k}.png")
        make_schematic(k, True,  f"sch_{k}_sel.png")

    # Clean up retired legacy Flowchart sprites if present
    for stale_path in (
        os.path.join(GUI_DIR, "flowchart_bg.webp"),
        os.path.join(GUI_DIR, "fc_ribbon.png"),
        os.path.join(GUI_DIR, "fc_day_line.png"),
        os.path.join(MIST_DIR, "fc_here_halo.png"),
        os.path.join(MIST_DIR, "fc_sel_halo.png"),
        os.path.join(MIST_DIR, "pill_mint.png"),
    ):
        if os.path.isfile(stale_path):
            try:
                os.remove(stale_path)
            except OSError:
                pass

    print("[OK] Built all 2x-supersampled Plan A Frosted Mist glass sprites, toggles & sliders")


def build_silky_inner_backdrops():
    W, H = 1920, 1080
    # Pure Frosted Mist Inner Backdrop (gui/game_menu.webp) - shared across Gallery, Sound Test, Settings & Flowchart
    gm = make_silky_mesh(W, H, (16, 20, 28), (27, 34, 46), (0.78, 0.24), (22, 34, 52), 0.56, seed=11, grain=0.85)
    gm_out = os.path.join(GUI_DIR, "game_menu.webp")
    gm.save(gm_out, "WEBP", quality=94, method=4)
    print(f"[OK] Built pure silky Frosted Mist Backdrop: {gm_out} ({os.path.getsize(gm_out)//1024} KB)")


def build_refined_music_disc_and_icons():
    # Minimalist Frosted Obsidian Lunar Disc (matching Plan A soft silver-blue + dusty rose!)
    S = 1024
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = S // 2, S // 2
    d.ellipse([24, 24, S - 24, S - 24], fill=(16, 21, 30, 255), outline=(188, 210, 234, 110), width=4)
    for rad in range(160, 470, 24):
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(176, 198, 224, 20), width=2)
    d.arc([110, 110, S - 110, S - 110], start=280, end=355, fill=(162, 198, 230, 155), width=5)
    d.arc([165, 165, S - 165, S - 165], start=110, end=175, fill=(214, 154, 164, 115), width=4)
    d.ellipse([cx - 122, cy - 122, cx + 122, cy + 122], fill=(22, 28, 40, 255), outline=(210, 226, 244, 130), width=3)
    d.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], outline=(162, 198, 230, 120), width=2)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(12, 16, 24, 255), outline=(224, 236, 248, 175), width=3)
    im.resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(GUI_DIR, "music_disc.png"))

    # Softened thin-stroke icons
    icons_dir = os.path.join(GUI_DIR, "icons")
    os.makedirs(icons_dir, exist_ok=True)
    L = 192
    im = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (164, 182, 204, 210)
    d.arc([64, 34, 128, 102], start=180, end=360, fill=col, width=8)
    d.line([(64, 68), (64, 90)], fill=col, width=8)
    d.line([(128, 68), (128, 90)], fill=col, width=8)
    d.rounded_rectangle([46, 88, 146, 162], radius=12, outline=col, width=8)
    d.ellipse([88, 114, 104, 130], fill=col)
    d.line([(96, 126), (96, 144)], fill=col, width=6)
    im.resize((44, 44), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "lock.png"))

    # Crisp soft-mint checkmark icon used on seen choices (gui/icons/check.png)
    S = 128
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([(24, 68), (52, 96), (104, 34)], fill=(146, 207, 185, 255), width=14, joint="curve")
    im.resize((32, 32), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "check.png"))
    print("[OK] Updated Frosted Mist music disc & soft pastel icons")


def build_original_ui_audio(audio_dir=None):
    """
    Synthesize 100% original procedural Frosted Mist glass/chime UI SFX (44.1kHz 16-bit PCM WAV).
    Zero third-party audio samples — 100% open-source clean!
    """
    import wave
    out_dir = audio_dir or os.path.join(GAME, "audio")
    os.makedirs(out_dir, exist_ok=True)
    sr = 44100

    def save_wav(fname, samples):
        pcm = np.clip(samples * 32767.0, -32768, 32767).astype("<i2")
        with wave.open(os.path.join(out_dir, fname), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    # 1. ui_hover.wav: ultra-soft muted glass tick (38 ms)
    t = np.linspace(0.0, 0.038, int(sr * 0.038), endpoint=False, dtype=np.float32)
    env = np.sin(np.minimum(t / 0.004, 1.0) * (np.pi / 2.0)) * np.exp(-t * 115.0)
    sig = 0.14 * env * (0.72 * np.sin(2 * np.pi * 1180.0 * t) + 0.28 * np.sin(2 * np.pi * 2360.0 * t))
    save_wav("ui_hover.wav", sig)

    # 2. ui_click.wav: clean crisp frosted-glass confirm chime (95 ms)
    t = np.linspace(0.0, 0.095, int(sr * 0.095), endpoint=False, dtype=np.float32)
    env = np.sin(np.minimum(t / 0.003, 1.0) * (np.pi / 2.0)) * np.exp(-t * 44.0)
    sig = 0.24 * env * (
        0.65 * np.sin(2 * np.pi * 880.0 * t)
        + 0.25 * np.sin(2 * np.pi * 1318.5 * t)
        + 0.10 * np.sin(2 * np.pi * 2637.0 * t) * np.exp(-t * 40.0)
    )
    save_wav("ui_click.wav", sig)

    # 3. ui_cancel.wav: gentle descending double-tap (115 ms)
    t = np.linspace(0.0, 0.115, int(sr * 0.115), endpoint=False, dtype=np.float32)
    freq = 660.0 * np.exp(-t * 3.8)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    env = np.sin(np.minimum(t / 0.004, 1.0) * (np.pi / 2.0)) * np.exp(-t * 36.0)
    sig = 0.22 * env * (0.78 * np.sin(phase) + 0.22 * np.sin(phase * 2.0) * np.exp(-t * 30.0))
    save_wav("ui_cancel.wav", sig)

    # 4. ui_choice.wav: crystalline lunar bell resonance (220 ms)
    t = np.linspace(0.0, 0.220, int(sr * 0.220), endpoint=False, dtype=np.float32)
    env = np.sin(np.minimum(t / 0.004, 1.0) * (np.pi / 2.0)) * np.exp(-t * 17.5)
    sig = 0.26 * env * (
        0.55 * np.sin(2 * np.pi * 783.99 * t)
        + 0.30 * np.sin(2 * np.pi * 1174.66 * t)
        + 0.15 * np.sin(2 * np.pi * 1567.98 * t) * np.exp(-t * 12.0)
    )
    save_wav("ui_choice.wav", sig)
    print(f"[OK] Synthesized 4 original open-source UI chimes in {out_dir}")


def build_original_window_icon(gui_dir=None, proj_dir=None):
    """Render a 100% original procedural Blue Glass Moon window icon (PNG + multi-size ICO)."""
    g_dir = gui_dir or GUI_DIR
    p_dir = proj_dir or os.path.join(ROOT, "Tsukihime_HD")
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx, cy = S / 2.0, S / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)

    # Deep cobalt rounded-square badge
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = np.zeros((S, S, 4), dtype=np.uint8)
    ny = yy / float(S)
    nx = xx / float(S)
    bg[:, :, 0] = np.clip(14 + 28 * nx + 18 * ny, 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(24 + 44 * nx + 24 * ny, 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(68 + 78 * nx + 54 * ny, 0, 255).astype(np.uint8)
    bg[:, :, 3] = 255
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([20, 20, S - 20, S - 20], radius=104, fill=255)
    bg_im = Image.fromarray(bg, mode="RGBA")
    bg_im.putalpha(mask)
    im.alpha_composite(bg_im)

    # Soft cyan lunar glow + crisp pale pearl full moon with subtle crescent shadow ring
    glow = np.exp(-((r / 175.0) ** 2.0))
    g_arr = np.zeros((S, S, 4), dtype=np.uint8)
    g_arr[:, :, 0] = 132
    g_arr[:, :, 1] = 198
    g_arr[:, :, 2] = 255
    g_arr[:, :, 3] = np.clip(glow * 140.0, 0, 255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(g_arr, mode="RGBA"))

    disc = np.clip((132.0 - r) / 4.0, 0.0, 1.0)
    m_arr = np.zeros((S, S, 4), dtype=np.uint8)
    shade = np.clip(1.0 - 0.14 * ((xx - cx + 45.0) / 140.0) ** 2, 0.82, 1.0)
    m_arr[:, :, 0] = np.clip(234 * shade, 0, 255).astype(np.uint8)
    m_arr[:, :, 1] = np.clip(242 * shade, 0, 255).astype(np.uint8)
    m_arr[:, :, 2] = 255
    m_arr[:, :, 3] = np.clip(disc * 255.0, 0, 255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(m_arr, mode="RGBA"))

    # Crisp glass rim outline
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([22, 22, S - 22, S - 22], radius=102, outline=(196, 222, 248, 95), width=6)

    icon_256 = im.resize((256, 256), Image.Resampling.LANCZOS)
    icon_256.save(os.path.join(g_dir, "window_icon.png"))
    icon_256.save(os.path.join(p_dir, "icon.ico"), format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print(f"[OK] Built original Blue Glass Moon window_icon.png & icon.ico")


def build_heroine_portrait_assets(game_dir=None):
    """
    Build 2x-supersampled soft bottom-feathered transparent heroine portraits
    (normal + high-affection expressions), pastel rounded progress bars & ending pills
    for Plan 3 Near/Far Layered Heroine Affection cards.
    NOTE: Portraits are user-derived BYOA assets generated locally from imported tachi sprites!
    """
    g_root = game_dir or GAME
    gui_dir = os.path.join(g_root, "gui")
    mist_dir = os.path.join(gui_dir, "mist")
    p_dir = os.path.join(gui_dir, "portraits")
    tachi_dir = os.path.join(g_root, "images", "tachi")
    os.makedirs(p_dir, exist_ok=True)
    os.makedirs(mist_dir, exist_ok=True)

    specs = [
        # (key, norm_tachi, warm_tachi, w, h, height_zoom, rgb)
        ("arc",    "ark_t01a.webp",  "ark_t08.webp",  236, 288, 1.64, (222, 200, 148)),
        ("ciel",   "cel_t01a.webp",  "cel_t03.webp",  236, 288, 1.64, (152, 194, 226)),
        ("akiha",  "aki_t01a.webp",  "aki_t04a.webp", 176, 304, 1.34, (214, 152, 163)),
        ("hisui",  "his_t01.webp",   "his_t02.webp",  176, 304, 1.34, (154, 201, 207)),
        ("kohaku", "koha_t01a.webp", "koha_t03.webp", 176, 304, 1.34, (221, 182, 146)),
    ]

    def make_portrait(src_fn, tw, th, height_zoom, dst_path):
        src_path = os.path.join(tachi_dir, src_fn)
        if not os.path.isfile(src_path):
            return
        im_orig = Image.open(src_path).convert("RGBA")
        orig_h = float(max(1, im_orig.height))
        bbox = im_orig.getbbox()
        im = im_orig.crop(bbox) if bbox else im_orig

        # Scale strictly by original character canvas height so narrow/wide poses
        # (e.g. arc_norm vs arc_warm, arc vs ciel) share identical head-to-body proportions!
        scale = (th / orig_h) * height_zoom
        nw = max(1, int(round(im.width * scale)))
        nh = max(1, int(round(im.height * scale)))
        im_s = im.resize((nw, nh), Image.Resampling.LANCZOS)

        # Center horizontally on the upper head/face region (top 28% of sprite) rather than
        # full-body bbox so flared sleeves/arms never pull the face off-center.
        a_arr = np.array(im_s.getchannel("A"))
        head_band = a_arr[: max(1, int(nh * 0.28)), :]
        _, hx = np.where(head_band > 40)
        head_cx = float((int(hx.min()) + int(hx.max())) * 0.5) if len(hx) > 20 else (nw * 0.5)

        top_pad = int(round(th * 0.06))
        x_off = int(round(tw * 0.5 - head_cx))
        cropped = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        cropped.alpha_composite(im_s, dest=(x_off, top_pad))

        # Soft bottom alpha feathering + crisp rounded corner clip (radius 14)
        arr = np.array(cropped, dtype=np.float32)
        fade_px = 38
        fade = np.ones((th,), dtype=np.float32)
        fade[th - fade_px:] = np.linspace(1.0, 0.0, fade_px, dtype=np.float32) ** 1.3
        arr[:, :, 3] *= fade[:, None]
        cropped = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")

        S = 2
        mask = Image.new("L", (tw * S, th * S), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw * S - 1, th * S - 1], radius=14 * S, fill=255)
        mask = mask.resize((tw, th), Image.Resampling.LANCZOS)
        a = np.minimum(np.array(cropped.getchannel("A")), np.array(mask))
        cropped.putalpha(Image.fromarray(a, mode="L"))
        cropped.save(dst_path)

    # Neutral rounded progress track (32x10)
    draw_rr_sprite(32, 10, 5, fill=(220, 234, 250, 34)).save(os.path.join(mist_dir, "prog_track.png"))

    for key, norm_fn, warm_fn, tw, th, zb, rgb in specs:
        make_portrait(norm_fn, tw, th, zb, os.path.join(p_dir, f"{key}_norm.png"))
        make_portrait(warm_fn, tw, th, zb, os.path.join(p_dir, f"{key}_warm.png"))
        # Soft dark-mist portrait backing frame tinted delicately with route pastel
        draw_rr_sprite(96, 96, 16, fill=(14, 20, 30, 196), outline=(*rgb, 78), outline_w=1).save(os.path.join(mist_dir, f"pbox_{key}.png"))
        # Pastel rounded progress bar fill (32x10)
        draw_rr_sprite(32, 10, 5, fill=(*rgb, 235)).save(os.path.join(mist_dir, f"prog_{key}.png"))
        # Cleared ending pastel capsule pill (80x36)
        draw_rr_sprite(80, 36, 18, fill=(*rgb, 48), outline=(*rgb, 138), outline_w=1).save(os.path.join(mist_dir, f"epill_{key}.png"))

    print(f"[OK] Built 10 feathered heroine portraits (normal + warm) in {p_dir}")


def _exact_edt_banded(seed_mask, radius=14):
    """Exact 2D Euclidean Distance Transform up to `radius` px in pure vectorized NumPy."""
    INF = float((radius + 2) ** 2 * 2)
    vy = np.where(seed_mask, 0.0, INF).astype(np.float32)
    for dy in range(1, radius + 1):
        d2 = float(dy * dy)
        vy[dy:, :] = np.where(seed_mask[:-dy, :] & (d2 < vy[dy:, :]), d2, vy[dy:, :])
        vy[:-dy, :] = np.where(seed_mask[dy:, :] & (d2 < vy[:-dy, :]), d2, vy[:-dy, :])
    best = vy.copy()
    for dx in range(1, radius + 1):
        d2 = float(dx * dx)
        best[:, dx:] = np.minimum(best[:, dx:], vy[:, :-dx] + d2)
        best[:, :-dx] = np.minimum(best[:, :-dx], vy[:, dx:] + d2)
    return np.sqrt(np.minimum(best, float((radius + 1) ** 2))).astype(np.float32)


def _alpha_over_f32(dst_rgb, dst_a, src_rgb, src_a):
    """Straight-alpha Porter-Duff Over composite in float32."""
    inv = 1.0 - src_a
    out_a = src_a + dst_a * inv
    out_rgb = src_rgb * src_a[:, :, None] + dst_rgb * (dst_a * inv)[:, :, None]
    return out_rgb / np.maximum(out_a, 1e-6)[:, :, None], out_a


def _periodic_fft_noise(w, h, beta=3.2, min_freq=2.0, max_freq=52.0, seed=42):
    """Generate a mathematically X-periodic ultra-smooth 2D fBM field via 2D FFT (zero swirl artifacts)."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.rfftfreq(w)[None, :] * w
    dist = np.sqrt((fx * (h / float(w))) ** 2 + fy ** 2)
    amp = np.zeros_like(dist, dtype=np.float32)
    valid = (dist >= min_freq) & (dist <= max_freq)
    amp[valid] = 1.0 / (dist[valid] ** (beta * 0.5))
    amp *= np.exp(-((dist / (max_freq * 0.80)) ** 4))
    phase = rng.uniform(0.0, 2.0 * np.pi, size=dist.shape)
    spec = amp * (np.cos(phase) + 1j * np.sin(phase))
    spec[0, 0] = 0.0
    field = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
    std = float(field.std()) + 1e-6
    return (field - float(field.mean())) / std


def _render_volumetric_cloud_strip(w, h, seed, palette, mode="cumulus",
                                   max_alpha=245, light_step=(13, -18),
                                   optical_k=1.35, res_scale=0.667):
    """
    Synthesize a horizontally seamless (C-infinity periodic in X) anime-grade
    volumetric cumulus or wispy cloud strip using overlapping multi-scale soft
    cloud billows + smooth 3-octave high-beta fBM cotton erosion + Beer-Lambert
    raymarched moonlight transmittance (zero marble swirls, zero seams!).
    """
    rng = np.random.default_rng(seed)
    sw = max(128, int(round(w * res_scale)))
    sh = max(64, int(round(h * res_scale)))
    sc = sw / 960.0
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    dens = np.zeros((sh, sw), dtype=np.float32)

    if mode == "cumulus":
        # 1. Clustered billowing cumulus towers along a dramatic wavy horizon silhouette (periodic in sw!)
        n_towers = 17
        tower_xs = np.linspace(0, sw, n_towers, endpoint=False) + rng.uniform(-24 * sc, 24 * sc, size=n_towers)
        wave = np.sin(np.linspace(0, 4.0 * np.pi, n_towers, endpoint=False) + 0.55)
        tower_ys = sh * (0.48 + 0.17 * wave + rng.uniform(-0.06, 0.06, size=n_towers))
        puffs = []
        for tx, ty in zip(tower_xs, tower_ys):
            puffs.append((tx % sw, ty + rng.uniform(24, 56) * sc, rng.uniform(92, 146) * sc, rng.uniform(58, 94) * sc, rng.uniform(0.55, 0.85)))
            for _ in range(rng.integers(7, 11)):
                px = (tx + rng.normal(0, 56 * sc)) % sw
                py = ty + rng.normal(-11 * sc, 29 * sc)
                rx = rng.uniform(34, 76) * sc
                ry = rx * rng.uniform(0.64, 0.88)
                puffs.append((px, py, rx, ry, rng.uniform(0.40, 0.76)))
            for _ in range(rng.integers(6, 10)):
                px = (tx + rng.normal(0, 74 * sc)) % sw
                py = ty + rng.normal(-22 * sc, 32 * sc)
                rx = rng.uniform(16, 38) * sc
                ry = rx * rng.uniform(0.64, 0.88)
                puffs.append((px, py, rx, ry, rng.uniform(0.24, 0.52)))
        for bx in np.linspace(0, sw, 20, endpoint=False):
            puffs.append(((bx + rng.uniform(-20, 20) * sc) % sw, sh * rng.uniform(0.84, 1.07), rng.uniform(86, 140) * sc, rng.uniform(48, 78) * sc, rng.uniform(0.55, 0.82)))

    elif mode == "high":
        # Sleek horizontal gossamer cirrus ribbons drifting quietly across the upper sky
        puffs = []
        n_clusters = 6
        c_xs = np.linspace(0, sw, n_clusters, endpoint=False) + rng.uniform(-42 * sc, 42 * sc, size=n_clusters)
        for cx in c_xs:
            cy = sh * rng.uniform(0.20, 0.64)
            for _ in range(rng.integers(5, 8)):
                px = (cx + rng.normal(0, 88 * sc)) % sw
                py = cy + rng.normal(0, 11 * sc)
                rx = rng.uniform(62, 138) * sc
                ry = rx * rng.uniform(0.14, 0.26)
                puffs.append((px, py, rx, ry, rng.uniform(0.18, 0.36)))

    elif mode == "default_mist":
        # Dreamy moonlit nocturnal horizon veil echoing original title1.jpg's distant clouds
        puffs = []
        n_banks = 12
        b_xs = np.linspace(0, sw, n_banks, endpoint=False) + rng.uniform(-34 * sc, 34 * sc, size=n_banks)
        for bx in b_xs:
            by = sh * rng.uniform(0.56, 0.92)
            for _ in range(rng.integers(5, 9)):
                px = (bx + rng.normal(0, 76 * sc)) % sw
                py = by + rng.normal(0, 24 * sc)
                rx = rng.uniform(68, 148) * sc
                ry = rx * rng.uniform(0.30, 0.50)
                puffs.append((px, py, rx, ry, rng.uniform(0.24, 0.46)))

    else:  # "near" - silky translucent mist banks gliding gently across the bottom
        puffs = []
        n_banks = 13
        b_xs = np.linspace(0, sw, n_banks, endpoint=False) + rng.uniform(-30 * sc, 30 * sc, size=n_banks)
        for bx in b_xs:
            by = sh * rng.uniform(0.48, 0.92)
            for _ in range(rng.integers(5, 9)):
                px = (bx + rng.normal(0, 68 * sc)) % sw
                py = by + rng.normal(0, 26 * sc)
                rx = rng.uniform(56, 126) * sc
                ry = rx * rng.uniform(0.36, 0.56)
                puffs.append((px, py, rx, ry, rng.uniform(0.26, 0.50)))

    # Accumulate soft metaball puffs with exact toroidal X distance!
    for px, py, rx, ry, wt in puffs:
        dx = np.abs(xx - px)
        dx = np.minimum(dx, sw - dx)
        dy = yy - py
        r2 = (dx / rx) ** 2 + (dy / ry) ** 2
        g = np.clip(1.0 - r2 * 0.52, 0.0, 1.0)
        dens += (g * g * g) * wt

    # Smooth 3-octave high-beta periodic fBM (velvety painterly wisps without noisy sponge grain!)
    fbm_lo = _periodic_fft_noise(sw, sh, beta=3.3, min_freq=2.0, max_freq=24.0, seed=seed + 11)
    fbm_mid = _periodic_fft_noise(sw, sh, beta=2.8, min_freq=8.0, max_freq=56.0, seed=seed + 29)
    fbm_hi = _periodic_fft_noise(sw, sh, beta=2.6, min_freq=24.0, max_freq=98.0, seed=seed + 53)
    cotton = fbm_lo * 0.24 + fbm_mid * 0.11 + fbm_hi * 0.032

    ny = np.linspace(0.0, 1.0, sh, dtype=np.float32)[:, None]
    if mode == "cumulus":
        raw = dens + cotton * (0.28 + 0.44 * np.clip(dens, 0.0, 1.0)) - 0.35
        alpha_f = np.clip(raw / 0.54, 0.0, 1.0)
        top_env = np.clip(ny / 0.18, 0.0, 1.0)
        alpha_f *= top_env * top_env * (3.0 - 2.0 * top_env)
    elif mode == "high":
        raw = dens + cotton * 0.26 - 0.38
        alpha_f = np.clip(raw / 0.58, 0.0, 1.0)
        env = np.clip(ny / 0.18, 0.0, 1.0) * np.clip((1.0 - ny) / 0.32, 0.0, 1.0)
        alpha_f *= env * env * (3.0 - 2.0 * env)
    elif mode == "default_mist":
        raw = dens + cotton * 0.28 - 0.28
        alpha_f = np.clip(raw / 0.68, 0.0, 1.0)
        top_env = np.clip(ny / 0.48, 0.0, 1.0)
        alpha_f *= top_env * top_env * (3.0 - 2.0 * top_env)
    else:
        raw = dens + cotton * 0.27 - 0.32
        alpha_f = np.clip(raw / 0.60, 0.0, 1.0)
        top_env = np.clip(ny / 0.32, 0.0, 1.0)
        alpha_f *= top_env * top_env * (3.0 - 2.0 * top_env)

    # Gentle periodic smoothing on alpha_f for silky anime painterly silhouettes
    pad_a = 6
    af_pad = np.concatenate([alpha_f[:, -pad_a:], alpha_f, alpha_f[:, :pad_a]], axis=1)
    af_sm = np.array(
        Image.fromarray(np.clip(af_pad * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.1)),
        dtype=np.float32,
    ) / 255.0
    alpha_f = af_sm[:, pad_a:-pad_a]

    # Smooth asymptotic volumetric density for Beer-Lambert raymarching toward the Moon (no flat plateau clamp!)
    vol_d = 1.85 * np.tanh((alpha_f * (0.65 + 0.56 * np.clip(dens, 0.0, 2.2))) / 1.85)
    ldx, ldy = light_step
    opt_depth = np.zeros_like(vol_d)
    n_steps = 15 if mode == "default_mist" else 20
    step_scale = 0.28 * sc
    for step_i in range(1, n_steps + 1):
        swt = 0.135 * (0.90 ** (step_i - 1))
        ox = int(round(ldx * step_i * step_scale))
        oy = int(round(ldy * step_i * step_scale))
        shifted_x = np.roll(vol_d, -ox, axis=1)
        shifted = np.zeros_like(vol_d)
        if oy < 0:
            k = -oy
            if k < sh:
                shifted[k:, :] = shifted_x[:sh - k, :]
        elif oy > 0:
            k = oy
            if k < sh:
                shifted[:sh - k, :] = shifted_x[k:, :]
        else:
            shifted = shifted_x
        opt_depth += shifted * swt

    # Periodic horizontal smooth blur on optical depth for buttery painterly scattering
    pad_b = 16
    od_pad = np.concatenate([opt_depth[:, -pad_b:], opt_depth, opt_depth[:, :pad_b]], axis=1)
    od_max = max(float(od_pad.max()), 1e-4)
    od_sm = np.array(
        Image.fromarray(np.clip((od_pad / od_max) * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=4.2)),
        dtype=np.float32,
    ) * (od_max / 255.0)
    opt_depth = od_sm[:, pad_b:-pad_b]

    # Beer-Lambert transmittance + backlit silver-lining + C-infinity smooth sigmoid billow sculpting
    # (tanh prevents hard-clipped flat lilac/dark camouflage plateaus inside thick cumulus volumes!)
    trans = np.exp(-opt_depth * optical_k)
    silver_rim = (
        np.clip(1.0 - vol_d * 0.62, 0.0, 1.0)
        * np.clip(trans * 1.15, 0.0, 1.0)
        * np.clip(1.0 - ny * 0.72, 0.0, 1.0)
        * 0.36
    )
    sculpt_sig = 0.5 + 0.5 * np.tanh(fbm_lo * 0.62 + fbm_mid * 0.28 + fbm_hi * 0.10)
    inner_sculpt = (
        sculpt_sig
        * (0.17 + 0.18 * (1.0 - trans))
        * (1.0 - np.exp(-np.maximum(dens, 0.0) * 1.15))
    )
    lit = np.clip(trans * 0.84 + silver_rim + inner_sculpt, 0.0, 1.0)
    lit = np.clip(lit ** 0.86, 0.0, 1.0)

    c0, c1, c2, c3 = [np.array(c, dtype=np.float32) for c in palette]
    rgb = np.zeros((sh, sw, 3), dtype=np.float32)
    s1 = np.clip(lit / 0.36, 0.0, 1.0)
    s1 = s1 * s1 * (3.0 - 2.0 * s1)
    s2 = np.clip((lit - 0.36) / 0.36, 0.0, 1.0)
    s2 = s2 * s2 * (3.0 - 2.0 * s2)
    s3 = np.clip((lit - 0.72) / 0.28, 0.0, 1.0)
    s3 = s3 * s3 * (3.0 - 2.0 * s3)
    for ch in range(3):
        v = c0[ch] * (1.0 - s1) + c1[ch] * s1
        v = v * (1.0 - s2) + c2[ch] * s2
        v = v * (1.0 - s3) + c3[ch] * s3
        rgb[:, :, ch] = v

    # Subtle periodic airbrush polish on RGB for dreamy anime cumulus softness (preserves seam periodicity!)
    pad_c = 8
    rgb_u8 = np.clip(rgb, 0, 255).astype(np.uint8)
    rgb_pad = np.concatenate([rgb_u8[:, -pad_c:, :], rgb_u8, rgb_u8[:, :pad_c, :]], axis=1)
    blur_r = 1.6 if mode == "default_mist" else 1.25
    rgb_sm = np.array(
        Image.fromarray(rgb_pad, mode="RGB").filter(ImageFilter.GaussianBlur(radius=blur_r)),
        dtype=np.uint8,
    )[:, pad_c:-pad_c, :]

    rgba_s = np.zeros((sh, sw, 4), dtype=np.uint8)
    rgba_s[:, :, :3] = rgb_sm
    rgba_s[:, :, 3] = np.clip((alpha_f ** 0.90) * max_alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba_s, mode="RGBA").resize((w, h), Image.Resampling.LANCZOS)


def _draw_multiscale_starfield(base_rgba, seed, count, mcx, mcy, mr_excl, x_min=40, y_max_ratio=0.70, left_soften_x=0):
    """Draw realistic 3-tier multi-magnitude starry sky (pinpoints + medium stars + faint diffraction stars)."""
    W, H = base_rgba.size
    rng = np.random.default_rng(seed)
    star_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_layer)
    for _ in range(count):
        sx_i = int(rng.integers(x_min, W - 30))
        sy_i = int(rng.integers(18, int(H * y_max_ratio)))
        if ((sx_i - mcx) ** 2 + (sy_i - mcy) ** 2) < mr_excl ** 2:
            continue
        left_att = 0.52 if (left_soften_x and sx_i < left_soften_x) else 1.0
        tier = rng.random()
        tint = (212, 232, 255) if rng.random() < 0.68 else (240, 230, 255)
        if tier < 0.70:
            br = int(rng.integers(48, 125) * left_att)
            sd.point((sx_i, sy_i), fill=(*tint, br))
        elif tier < 0.93:
            br = int(rng.integers(110, 195) * left_att)
            sd.ellipse([sx_i, sy_i, sx_i + 1, sy_i + 1], fill=(*tint, br))
        else:
            br = int(rng.integers(165, 240) * left_att)
            sd.ellipse([sx_i - 1, sy_i - 1, sx_i + 1, sy_i + 1], fill=(*tint, br))
            sd.line([(sx_i - 4, sy_i), (sx_i + 4, sy_i)], fill=(*tint, br // 3), width=1)
            sd.line([(sx_i, sy_i - 4), (sx_i, sy_i + 4)], fill=(*tint, br // 3), width=1)
    return Image.alpha_composite(base_rgba, star_layer)


def _detect_moon_circle(s_lum):
    """
    Adaptive full-moon circle detector resilient across normal, darkened, low-contrast,
    heavily recompressed JPEG, and HD title1.jpg editions.
    """
    sh, sw = s_lum.shape
    sky_strip = s_lum[:max(4, int(sh * 0.06)), :]
    sky_l = float(np.percentile(sky_strip, 50))
    core_patch = s_lum[int(sh * 0.22):int(sh * 0.48), int(sw * 0.22):int(sw * 0.78)]
    moon_l = float(np.percentile(core_patch, 92)) if core_patch.size else 235.0
    dyn = moon_l - sky_l
    if dyn < 42.0:
        return sw * 0.4992, sh * 0.5115, sw * 0.3211, sky_l, moon_l

    bright_th = sky_l + 0.64 * dyn
    sy_n, sx_n = np.mgrid[0:sh, 0:sw].astype(np.float32)
    upper_bright = (s_lum > bright_th) & (sy_n < sh * 0.52) & (sx_n > sw * 0.14) & (sx_n < sw * 0.86)
    ys_b, xs_b = np.where(upper_bright)
    if len(xs_b) > max(80, int(sw * sh * 0.002)):
        src_cx_n = float(xs_b.min() + xs_b.max()) * 0.5
        src_r_n = float(xs_b.max() - xs_b.min()) * 0.5
        # Guard against degenerate radius on extreme synthetic inputs
        if sw * 0.18 <= src_r_n <= sw * 0.46:
            src_cy_n = float(ys_b.min()) + src_r_n
            return src_cx_n, src_cy_n, src_r_n, sky_l, moon_l
    return sw * 0.4992, sh * 0.5115, sw * 0.3211, sky_l, moon_l


def _extract_kanji_sdf_from_title(src_rgb, src_cx_n, src_cy_n, src_r_n, target_kh=574):
    """
    Extract 100% intact (preserving both rising top ears of `月`), image-adaptive,
    subpixel-continuous 3x-supersampled Euclidean SDF of the authentic `月姫` calligraphy
    from title1.jpg. Resilient across normal, dark (0.65x), low-contrast, JPEG-recompressed,
    640x480 / 800x600 / HD editions, with automatic fallback.
    """
    sw, sh = src_rgb.size
    scale_ref = sw / 640.0
    s_arr = np.array(src_rgb, dtype=np.float32)
    s_lum = 0.299 * s_arr[:, :, 0] + 0.587 * s_arr[:, :, 1] + 0.114 * s_arr[:, :, 2]

    sky_l = float(np.percentile(s_lum[:max(4, int(sh * 0.06)), :], 50))
    core_patch = s_lum[int(sh * 0.22):int(sh * 0.48), int(sw * 0.22):int(sw * 0.78)]
    moon_l = float(np.percentile(core_patch, 92)) if core_patch.size else 235.0
    dyn = max(1.0, moon_l - sky_l)

    S = 3
    if dyn < 32.0:
        return np.full((target_kh * S, 240 * S // 2), 30.0, dtype=np.float32), S

    # Generous central column starting above the top moon rim so row 0 is guaranteed night sky
    x0 = max(0, int(round(src_cx_n - src_r_n * 0.30)))
    x1 = min(sw, int(round(src_cx_n + src_r_n * 0.30)))
    y0 = max(0, int(round(src_cy_n - src_r_n * 1.08)))
    y1 = min(sh, int(round(sh * 0.680)))
    crop_lum = s_lum[y0:y1, x0:x1]
    ch, cw = crop_lum.shape
    if ch < 20 or cw < 10:
        return np.full((target_kh * S, 240 * S // 2), 30.0, dtype=np.float32), S

    cy_g, cx_g = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    cdist_n = np.sqrt((cx_g - src_cx_n) ** 2 + (cy_g - src_cy_n) ** 2)

    # Auto-detect clean bright moon gap separating bottom of `姫` from English subtitle below
    gap_y_cut = y1
    gap_bright_th = sky_l + 0.68 * dyn
    col_in = np.abs(np.arange(x0, x1) - src_cx_n) <= src_r_n * 0.24
    for r_abs in range(int(round(sh * 0.63)), min(y1, int(round(sh * 0.685)))):
        r_rel = r_abs - y0
        if 0 <= r_rel < ch and np.any(col_in) and float(crop_lum[r_rel, col_in].min()) > gap_bright_th:
            gap_y_cut = r_abs
            break

    # Adaptive topological sky removal: flood-fill dark outer sky & antialiased sky-moon transition rim
    # strictly outside cdist_n >= 0.996 * r so the full curved sky rim is cleanly excluded while both
    # rising top ears of `月` (at cdist_n ~ 0.993..0.995 * r) stay 100% intact across all editions!
    sky_th = sky_l + 0.56 * dyn
    dark_sky = (crop_lum < sky_th) & (cdist_n >= src_r_n * 0.996)
    is_sky = np.zeros_like(dark_sky, dtype=bool)
    stack = []
    for c in range(cw):
        if dark_sky[0, c]:
            is_sky[0, c] = True
            stack.append((0, c))
    side_max_r = min(ch, max(14, int(round(ch * 0.30))))
    for r in range(side_max_r):
        for c in (0, cw - 1):
            if dark_sky[r, c] and not is_sky[r, c]:
                is_sky[r, c] = True
                stack.append((r, c))
    while stack:
        cr, cc = stack.pop()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = cr + dr, cc + dc
            if 0 <= nr < ch and 0 <= nc < cw and dark_sky[nr, nc] and not is_sky[nr, nc]:
                is_sky[nr, nc] = True
                stack.append((nr, nc))

    # Exclude outer dark sky + anything outside the lunar circumference (never enters ears inside 0.996*r!)
    sky_pad = is_sky | (cdist_n >= src_r_n * 0.9985)

    k3 = max(3, int(round(3 * scale_ref)) | 1)
    k15 = max(5, int(round(15 * scale_ref)) | 1)

    # Local moon background luminance estimation so strokes have uniform calligraphic weight
    moon_fill_val = float(np.clip(moon_l, 80.0, 255.0))
    moon_lum_u8 = np.clip(np.where(~sky_pad, crop_lum, moon_fill_val), 0, 255).astype(np.uint8)
    bg_est = np.array(
        Image.fromarray(moon_lum_u8, mode="L")
        .filter(ImageFilter.MaxFilter(k15))
        .filter(ImageFilter.GaussianBlur(radius=3.2 * scale_ref)),
        dtype=np.float32,
    )
    bg_floor = sky_l + 0.64 * dyn
    bg_est = np.maximum(bg_est, bg_floor)

    # Estimate actual calligraphic ink floor from the darkest pixels in the kanji core
    valid_zone = (~sky_pad) & (np.abs(cx_g - src_cx_n) <= src_r_n * 0.25) & (cy_g <= gap_y_cut)
    core_vals = crop_lum[valid_zone & (cdist_n < src_r_n * 0.85)]
    ink_floor = float(np.percentile(core_vals, 3)) if core_vals.size > 40 else (sky_l + 0.04 * dyn)
    ink_floor = min(ink_floor, sky_l + 0.25 * dyn)

    ink_f = np.where(
        valid_zone,
        np.clip((bg_est - crop_lum) / np.maximum(bg_est - ink_floor, 38.0), 0.0, 1.0),
        0.0,
    ).astype(np.float32)

    # Filter out isolated tiny JPEG specks AND any detached outer-rim slivers (must reach inside 0.94*r)
    min_comp = max(14, int(round(22 * scale_ref * scale_ref)))
    bin_nat = ink_f > 0.38
    visited = np.zeros_like(bin_nat, dtype=bool)
    keep = np.zeros_like(bin_nat, dtype=bool)
    for r in range(ch):
        for c in range(cw):
            if bin_nat[r, c] and not visited[r, c]:
                st = [(r, c)]
                comp = []
                visited[r, c] = True
                touches_interior = False
                while st:
                    cr, cc = st.pop()
                    comp.append((cr, cc))
                    if cdist_n[cr, cc] < src_r_n * 0.94:
                        touches_interior = True
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < ch and 0 <= nc < cw and bin_nat[nr, nc] and not visited[nr, nc]:
                            visited[nr, nc] = True
                            st.append((nr, nc))
                if len(comp) >= min_comp and touches_interior:
                    for cr, cc in comp:
                        keep[cr, cc] = True

    keep_soft = np.array(
        Image.fromarray((keep.astype(np.uint8) * 255), mode="L").filter(ImageFilter.MaxFilter(k3)),
        dtype=np.float32,
    ) > 127.0
    ink_clean = np.where(keep_soft, ink_f, 0.0).astype(np.float32)

    ky_i, kx_i = np.where(ink_clean > 0.38)
    if len(kx_i) < max(40, min_comp * 2):
        # Fallback if an unusual custom/modded title1 image bridged sky into moon
        fb_zone = (cdist_n < src_r_n * 0.96) & (np.abs(cx_g - src_cx_n) <= src_r_n * 0.25) & (cy_g <= gap_y_cut)
        ink_clean = np.where(
            fb_zone,
            np.clip((bg_floor - crop_lum) / max(38.0, bg_floor - ink_floor), 0.0, 1.0),
            0.0,
        ).astype(np.float32)
        ky_i, kx_i = np.where(ink_clean > 0.38)
    if len(kx_i) < 10:
        return np.full((target_kh * S, 240 * S // 2), 30.0, dtype=np.float32), S

    pad = max(6, int(round(8 * scale_ref)))
    by0, by1 = max(0, int(ky_i.min()) - pad), min(ch, int(ky_i.max()) + pad + 1)
    bx0, bx1 = max(0, int(kx_i.min()) - pad), min(cw, int(kx_i.max()) + pad + 1)
    tight_h_nat = float(ky_i.max() - ky_i.min() + 1)

    scale_to_target = target_kh / max(1.0, tight_h_nat)
    ss_w = max(60, int(round((bx1 - bx0) * scale_to_target * S)))
    ss_h = max(120, int(round((by1 - by0) * scale_to_target * S)))

    # 3x-supersampled LANCZOS upscaling + tight edge-preserving smoothing
    # (smooths 640x480 curve staircase WITHOUT rounding off sharp 90-deg corners, ear tips, or needle tails!)
    ink_ss = np.array(
        Image.fromarray(ink_clean[by0:by1, bx0:bx1], mode="F").resize((ss_w, ss_h), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    ink_ss = np.clip(ink_ss, 0.0, 1.0)
    ink_ss_sm = np.array(
        Image.fromarray(np.clip(ink_ss * 255.0, 0, 255).astype(np.uint8), mode="L")
        .filter(ImageFilter.GaussianBlur(radius=0.92)),
        dtype=np.float32,
    ) / 255.0

    # Exact Euclidean distance field + subpixel zero-contour refinement (eliminates binary staircase!)
    iso = 0.495
    inside = ink_ss_sm >= iso
    # Remove tiny detached subpixel noise islands (e.g., 1px JPEG rim specks near top ears of `月`)
    min_ss_comp = 45 * S * S
    ih_s, iw_s = inside.shape
    vis_i = np.zeros_like(inside, dtype=bool)
    clean_inside = np.zeros_like(inside, dtype=bool)
    ys_in, xs_in = np.where(inside)
    for r0, c0 in zip(ys_in.tolist(), xs_in.tolist()):
        if vis_i[r0, c0]:
            continue
        stk = [(r0, c0)]
        vis_i[r0, c0] = True
        comp = []
        while stk:
            cr, cc = stk.pop()
            comp.append((cr, cc))
            if cr > 0 and inside[cr - 1, cc] and not vis_i[cr - 1, cc]:
                vis_i[cr - 1, cc] = True
                stk.append((cr - 1, cc))
            if cr + 1 < ih_s and inside[cr + 1, cc] and not vis_i[cr + 1, cc]:
                vis_i[cr + 1, cc] = True
                stk.append((cr + 1, cc))
            if cc > 0 and inside[cr, cc - 1] and not vis_i[cr, cc - 1]:
                vis_i[cr, cc - 1] = True
                stk.append((cr, cc - 1))
            if cc + 1 < iw_s and inside[cr, cc + 1] and not vis_i[cr, cc + 1]:
                vis_i[cr, cc + 1] = True
                stk.append((cr, cc + 1))
        if len(comp) >= min_ss_comp:
            for cr, cc in comp:
                clean_inside[cr, cc] = True
    inside = clean_inside if np.any(clean_inside) else inside
    d_out = _exact_edt_banded(inside, radius=24)
    d_in = _exact_edt_banded(~inside, radius=14)
    sdf_bin = np.where(inside, -(d_in - 0.5), (d_out - 0.5)).astype(np.float32)

    gy, gx = np.gradient(ink_ss_sm)
    gmag = np.sqrt(gx * gx + gy * gy).astype(np.float32)
    sdf_sub = np.clip((iso - ink_ss_sm) / np.maximum(gmag, 0.14), -2.0, 2.0)
    # Only apply subpixel gradient refinement where `inside` actually exists nearby (never revive culled specks!)
    near_w = np.clip(1.0 - np.abs(sdf_bin) / 2.2, 0.0, 1.0)
    near_w = near_w * near_w * (3.0 - 2.0 * near_w)
    sdf_ss = (sdf_bin * (1.0 - near_w) + sdf_sub * near_w).astype(np.float32)
    return sdf_ss, S


def build_user_derived_title_art(title1_img, out_gui_dir=None):
    """
    BYOA User-Derived Title Art Synthesizer (runs locally from user's own title1.jpg!).
    Generates from original 640x480 title1.jpg:
      1. gui/main_menu.webp           - Serene midnight-blue moon + dreamy horizon mist + 3x-SS subpixel SDF sumi-ink `月姫`
      2. gui/title_eclipse_moon.png   - Spotless cratered full moon + seamless radiant pearl-aqua halo (960x960 at 850,16)
      3. gui/title_eclipse_kanji.png  - Pure alabaster `月姫` with crisp deep-navy contour & cobalt-cyan back-glow (360x670 at 1150,160)
    """
    g_dir = out_gui_dir or GUI_DIR
    os.makedirs(g_dir, exist_ok=True)
    W, H = 1920, 1080
    MCX, MCY, MR = 1330.5, 495.5, 346.0

    src = title1_img.convert("RGB")
    sw, sh = src.size
    s_arr = np.array(src, dtype=np.float32)
    s_lum = 0.299 * s_arr[:, :, 0] + 0.587 * s_arr[:, :, 1] + 0.114 * s_arr[:, :, 2]

    # Adaptive full-moon detection resilient across dark/low-contrast/HD title1.jpg variants
    src_cx_n, src_cy_n, src_r_n, sky_l_n, moon_l_n = _detect_moon_circle(s_lum)

    # 1. Extract intact-ear, crisp-corner subpixel-continuous 3x-SS Euclidean SDF `月姫` calligraphy
    sdf_ss, S = _extract_kanji_sdf_from_title(src, src_cx_n, src_cy_n, src_r_n, target_kh=574)

    # 1a. Render Default Sumi-Indigo `月姫` sprite (crisp 3x-SS subpixel AA, deep sumi-sapphire ink & whisper lunar wrap)
    sh_s, sw_s = sdf_ss.shape
    p_ss = 20 * S
    Hs_d, Ws_d = sh_s + p_ss * 2, sw_s + p_ss * 2
    sdf_d = np.full((Hs_d, Ws_d), 30.0, dtype=np.float32)
    sdf_d[p_ss:p_ss + sh_s, p_ss:p_ss + sw_s] = sdf_ss
    fill_d = np.clip(0.5 - sdf_d / (0.55 * S), 0.0, 1.0)
    ny_d = np.linspace(0.0, 1.0, Hs_d, dtype=np.float32)[:, None]
    core_d = np.clip(-sdf_d / (3.4 * S), 0.0, 1.0)
    # Subtle calligraphic top-left lunar edge sheen on lustrous obsidian-sapphire sumi ink
    dgy, dgx = np.gradient(sdf_d)
    dnorm = np.sqrt(dgx * dgx + dgy * dgy) + 1e-5
    ink_rim_band = np.clip(1.0 + sdf_d / (2.0 * S), 0.0, 1.0) * fill_d
    ink_sheen = np.clip((-dgx * 0.55 - dgy * 0.83) / dnorm, 0.0, 1.0) * ink_rim_band
    ink_r = 5.0 + 5.0 * ny_d + 4.0 * (1.0 - core_d) + 15.0 * ink_sheen
    ink_g = 10.0 + 10.0 * ny_d + 8.0 * (1.0 - core_d) + 24.0 * ink_sheen
    ink_b = 26.0 + 22.0 * ny_d + 18.0 * (1.0 - core_d) + 42.0 * ink_sheen
    fill_d_u8 = Image.fromarray(np.clip(fill_d * 255.0, 0, 255).astype(np.uint8), mode="L")
    wrap_a = np.array(fill_d_u8.filter(ImageFilter.GaussianBlur(radius=1.8 * S)), dtype=np.float32) / 255.0 * 0.16
    inv_d = 1.0 - fill_d
    out_ad = fill_d + wrap_a * inv_d
    safe_d = np.maximum(out_ad, 1e-6)
    def_rgba = np.zeros((Hs_d, Ws_d, 4), dtype=np.uint8)
    def_rgba[:, :, 0] = np.clip((ink_r * fill_d + 206.0 * wrap_a * inv_d) / safe_d, 0, 255).astype(np.uint8)
    def_rgba[:, :, 1] = np.clip((ink_g * fill_d + 226.0 * wrap_a * inv_d) / safe_d, 0, 255).astype(np.uint8)
    def_rgba[:, :, 2] = np.clip((ink_b * fill_d + 252.0 * wrap_a * inv_d) / safe_d, 0, 255).astype(np.uint8)
    def_rgba[:, :, 3] = np.clip(out_ad * 255.0, 0, 255).astype(np.uint8)
    def_logo_im = Image.fromarray(def_rgba, mode="RGBA").resize((Ws_d // S, Hs_d // S), Image.Resampling.LANCZOS)

    # 1b. Render Eclipse Iconic Luminous Alabaster `月姫` sprite (exact 360x670 at xpos 1150, ypos 160)
    #     Pure radiant snow-white calligraphy cleanly framed by a crisp uniform deep sapphire-navy
    #     contour (~2.25 target px, 3x-SS antialiased) + symmetric cobalt-indigo luminous halo
    #     (zero muddy grey drop shadow — pops with razor clarity across both white moon & lavender clouds!).
    kw_out, kh_out = 360, 670
    Ws_e, Hs_e = kw_out * S, kh_out * S
    sdf_e = np.full((Hs_e, Ws_e), 30.0, dtype=np.float32)
    ox_e = (Ws_e - sw_s) // 2
    oy_e = (Hs_e - sh_s) // 2 + int(round(3 * S))
    sy0_e, sy1_e = max(0, oy_e), min(Hs_e, oy_e + sh_s)
    sx0_e, sx1_e = max(0, ox_e), min(Ws_e, ox_e + sw_s)
    sdf_e[sy0_e:sy1_e, sx0_e:sx1_e] = sdf_ss[sy0_e - oy_e:sy1_e - oy_e, sx0_e - ox_e:sx1_e - ox_e]

    fill_e = np.clip(0.5 - sdf_e / (0.55 * S), 0.0, 1.0)
    # Crisp, uniform deep navy-indigo stroke contour (~2.25 target px via exact Euclidean SDF!)
    rim_w = 2.25 * S
    rim_a = np.clip((rim_w - sdf_e) / (0.65 * S), 0.0, 1.0) * 0.97

    rim_u8 = Image.fromarray(np.clip(rim_a * 255.0, 0, 255).astype(np.uint8), mode="L")
    # Symmetric cobalt-indigo outer glow hugging the dark outline + wide ethereal cyan-amethyst atmosphere
    glow_inner = np.array(rim_u8.filter(ImageFilter.GaussianBlur(radius=4.4 * S)), dtype=np.float32) / 255.0
    aura_wide = np.array(rim_u8.filter(ImageFilter.GaussianBlur(radius=14.5 * S)), dtype=np.float32) / 255.0

    # Pure luminous snow-pearl interior with ultra-subtle top-to-bottom cool luster (never muddy!)
    ny_e = np.linspace(0.0, 1.0, Hs_e, dtype=np.float32)[:, None]
    f_r = np.clip(255.0 - 6.0 * ny_e, 0.0, 255.0)
    f_g = np.clip(255.0 - 3.0 * ny_e, 0.0, 255.0)
    f_b = np.full_like(f_r, 255.0)

    aura_rgb = np.zeros((Hs_e, Ws_e, 3), dtype=np.float32)
    aura_rgb[:, :, 0] = 74.0 + 52.0 * ny_e
    aura_rgb[:, :, 1] = 152.0 - 48.0 * ny_e
    aura_rgb[:, :, 2] = 255.0

    c_out, a_out = aura_rgb, np.clip(aura_wide * 0.36, 0.0, 1.0)
    c_out, a_out = _alpha_over_f32(
        c_out, a_out,
        np.broadcast_to(np.array([16.0, 32.0, 114.0], dtype=np.float32), (Hs_e, Ws_e, 3)),
        np.clip(glow_inner * 0.44, 0.0, 1.0),
    )
    c_out, a_out = _alpha_over_f32(
        c_out, a_out,
        np.broadcast_to(np.array([11.0, 21.0, 74.0], dtype=np.float32), (Hs_e, Ws_e, 3)),
        rim_a,
    )
    c_out, a_out = _alpha_over_f32(c_out, a_out, np.stack([f_r, f_g, f_b], axis=2), fill_e)

    kanji_out_path = os.path.join(g_dir, "title_eclipse_kanji.png")
    if int((fill_e > 0.5).sum()) >= 500 * S * S:
        k_rgba = np.zeros((Hs_e, Ws_e, 4), dtype=np.uint8)
        k_rgba[:, :, :3] = np.clip(c_out, 0, 255).astype(np.uint8)
        k_rgba[:, :, 3] = np.clip(a_out * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(k_rgba, mode="RGBA").resize((kw_out, kh_out), Image.Resampling.LANCZOS).save(
            kanji_out_path
        )
    elif os.path.isfile(kanji_out_path):
        try:
            os.remove(kanji_out_path)
        except OSError:
            pass

    # 2. Spotless Moon Surface Healing (ZERO vertical cliff at 12:30, ZERO mirrored 154-deg twin blotch, ZERO radial spokes!):
    #    (a) Seed strictly on actual kanji ink strictly inside r < 0.968*R (never catches dark sky rim!),
    #        dilate tightly around the strokes, and run local-first harmonic diffusion so the authentic
    #        lunar mare at 12:30 flows continuously across the healed strokes without any luminance cliff.
    #    (b) Heal lower subtitle/button zone using a 96-deg rotation (maps clean textured eastern lunar
    #        highlands instead of mirroring the dark 11 o'clock crater upside-down at 6 o'clock!).
    #    (c) Azimuthally-smoothed soft outer-rim completion across r > 0.90*R so dark-sky falloff never
    #        bleeds in AND radial spokes can never form!
    up_w, up_h = 2560, 1920
    up = src.resize((up_w, up_h), Image.Resampling.LANCZOS)
    up_arr = np.array(up, dtype=np.float32)
    src_cx = src_cx_n * (up_w / float(sw))
    src_cy = src_cy_n * (up_h / float(sh))
    src_r = src_r_n * (up_w / float(sw))
    uy, ux = np.mgrid[0:up_h, 0:up_w].astype(np.float32)
    dx_m = ux - src_cx
    dy_m = uy - src_cy
    udist = np.sqrt(dx_m * dx_m + dy_m * dy_m)

    up_lum = 0.299 * up_arr[:, :, 0] + 0.587 * up_arr[:, :, 1] + 0.114 * up_arr[:, :, 2]
    d_w, d_h = up_w // 4, up_h // 4
    healed_up = up_arr.copy()

    def _f32_blur(arr2d, r, passes=3):
        out = arr2d.astype(np.float32, copy=True)
        k = 2 * r + 1
        for _ in range(passes):
            p = np.pad(out, ((0, 0), (r, r)), mode="edge")
            cs = np.cumsum(np.pad(p, ((0, 0), (1, 0))), axis=1)
            out = (cs[:, k:] - cs[:, :-k]) / float(k)
            p = np.pad(out, ((r, r), (0, 0)), mode="edge")
            cs = np.cumsum(np.pad(p, ((1, 0), (0, 0))), axis=0)
            out = (cs[k:, :] - cs[:-k, :]) / float(k)
        return out

    # (a) Stroke-conforming convex-span kanji healing mask strictly inside the bright disc (r < 0.968*R!)
    #     Bridging each row's leftmost-to-rightmost kanji ink prevents trapped interior islands between
    #     the two vertical legs of `月` from forming vertical ghost pills!
    ax_rel = np.abs(dx_m) / max(1.0, src_r)
    ink_th_heal = sky_l_n + 0.56 * max(40.0, moon_l_n - sky_l_n)
    k_ink_seed = (ax_rel <= 0.24) & (uy <= up_h * 0.668) & (udist < src_r * 0.968) & (up_lum < ink_th_heal)
    k_seed_ds_arr = np.array(
        Image.fromarray((k_ink_seed.astype(np.uint8) * 255)).resize((d_w, d_h), Image.Resampling.BILINEAR),
        dtype=np.uint8,
    ) > 40
    k_hull_ds = k_seed_ds_arr.copy()
    for _r in range(d_h):
        _cols = np.where(k_seed_ds_arr[_r])[0]
        if _cols.size >= 2:
            k_hull_ds[_r, int(_cols[0]) : int(_cols[-1]) + 1] = True
    k_seed_ds = Image.fromarray((k_hull_ds.astype(np.uint8) * 255), mode="L")
    k_med_ds = k_seed_ds.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(radius=8.5))
    k_tight_ds = k_seed_ds.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(radius=3.0))
    k_heal_mask = np.maximum(
        np.array(k_med_ds.resize((up_w, up_h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 * 1.35,
        np.array(k_tight_ds.resize((up_w, up_h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 * 1.95,
    )
    k_heal_mask = np.clip(k_heal_mask, 0.0, 1.0)
    k_heal_mask = k_heal_mask * k_heal_mask * (3.0 - 2.0 * k_heal_mask)

    # Local-first 3-scale harmonic diffusion strictly from spotless unmasked lunar pixels (r < 0.945*R)
    valid_w2 = ((k_heal_mask < 0.05) & (uy < up_h * 0.605) & (udist < src_r * 0.945)).astype(np.float32)
    vw_ds = valid_w2.reshape(d_h, 4, d_w, 4).mean(axis=(1, 3))
    vw_near = _f32_blur(vw_ds, r=14)
    vw_mid = _f32_blur(vw_ds, r=32)
    vw_far = _f32_blur(vw_ds, r=56)
    fallback_moon = np.array([237.0, 236.0, 247.0], dtype=np.float32)
    near_mix = np.clip((vw_near - 0.04) / 0.24, 0.0, 1.0)
    near_mix = near_mix * near_mix * (3.0 - 2.0 * near_mix)
    mid_mix = np.clip((vw_mid - 0.04) / 0.26, 0.0, 1.0)
    mid_mix = mid_mix * mid_mix * (3.0 - 2.0 * mid_mix)
    far_conf = np.clip(vw_far / 0.006, 0.0, 1.0)

    # Organic lunar mare detail synthesis woven gently inside healed mask
    heal_tex_ds = (
        _periodic_fft_noise(d_w, d_h, beta=3.1, min_freq=3.0, max_freq=18.0, seed=4411) * 3.4
        + _periodic_fft_noise(d_w, d_h, beta=2.7, min_freq=12.0, max_freq=48.0, seed=4417) * 2.0
    ).astype(np.float32)
    heal_tex_full = np.array(
        Image.fromarray(heal_tex_ds, mode="F").resize((up_w, up_h), Image.Resampling.BICUBIC),
        dtype=np.float32,
    )
    tex_scale = (1.0, 0.92, 0.72)

    for ch in range(3):
        ch_ds = (up_arr[:, :, ch] * valid_w2).reshape(d_h, 4, d_w, 4).mean(axis=(1, 3))
        est_near = np.clip(_f32_blur(ch_ds, r=14) / np.maximum(vw_near, 1e-6), 0.0, 255.0)
        est_mid = np.clip(_f32_blur(ch_ds, r=32) / np.maximum(vw_mid, 1e-6), 0.0, 255.0)
        est_far = np.clip(_f32_blur(ch_ds, r=56) / np.maximum(vw_far, 1e-6), 0.0, 255.0)
        est_far = est_far * far_conf + fallback_moon[ch] * (1.0 - far_conf)
        est = est_mid * mid_mix + est_far * (1.0 - mid_mix)
        est = est_near * near_mix + est * (1.0 - near_mix)
        fill_full = np.array(
            Image.fromarray(est, mode="F").resize((up_w, up_h), Image.Resampling.BICUBIC),
            dtype=np.float32,
        ) + heal_tex_full * tex_scale[ch]
        healed_up[:, :, ch] = healed_up[:, :, ch] * (1.0 - k_heal_mask) + np.clip(fill_full, 0.0, 255.0) * k_heal_mask

    # (b) Heal lower subtitle/button zone strictly from the spotless UPPER hemisphere (vertical mirror +
    #     slight eastward shift clamped inside r <= 0.87*R so ZERO subtitle text, ZERO lower clouds, and
    #     ZERO upside-down twin of the 11 o'clock dark mare blob can ever appear!)
    sdx = -dx_m * 0.78 + src_r * 0.16
    sdy = -np.abs(dy_m) * 0.88 - src_r * 0.04
    srad = np.sqrt(sdx * sdx + sdy * sdy)
    scl = np.where(srad > src_r * 0.87, (src_r * 0.87) / np.maximum(srad, 1e-4), 1.0)
    rot_x = np.clip(np.rint(src_cx + sdx * scl).astype(np.int32), 0, up_w - 1)
    rot_y = np.clip(np.rint(src_cy + sdy * scl).astype(np.int32), 0, up_h - 1)
    bot_mask = (uy > up_h * 0.578) & (udist < src_r * 1.04)
    bt = np.clip((uy - up_h * 0.578) / (up_h * 0.084), 0.0, 1.0)
    bot_blend = bt * bt * (3.0 - 2.0 * bt)
    healed_copy = healed_up.copy()
    for ch in range(3):
        rotated = healed_copy[rot_y, rot_x, ch]
        healed_up[:, :, ch] = np.where(bot_mask, healed_up[:, :, ch] * (1.0 - bot_blend) + rotated * bot_blend, healed_up[:, :, ch])

    # (c) Smooth azimuthally-averaged outer-rim completion across r > 0.895*R (zero dark-sky bleed, zero radial spokes!)
    n_ang = 360
    ang_grid = np.linspace(-np.pi, np.pi, n_ang, endpoint=False, dtype=np.float32)
    r_samp = src_r * 0.895
    sx_ring = np.clip(np.rint(src_cx + np.cos(ang_grid) * r_samp).astype(np.int32), 0, up_w - 1)
    sy_ring = np.clip(np.rint(src_cy + np.sin(ang_grid) * r_samp).astype(np.int32), 0, up_h - 1)
    ring_cols = np.zeros((n_ang, 3), dtype=np.float32)
    for ch in range(3):
        raw_ring = healed_up[sy_ring, sx_ring, ch].astype(np.float32)
        # Smooth periodically around the circumference (kernel ~ 21 deg) so no sharp angular cliff can stretch into spokes!
        pad_r = 24
        rr = np.concatenate([raw_ring[-pad_r:], raw_ring, raw_ring[:pad_r]])
        k_w = np.exp(-0.5 * (np.arange(-18, 19, dtype=np.float32) / 7.5) ** 2)
        k_w /= k_w.sum()
        sm_r = np.convolve(rr, k_w, mode="same")[pad_r:-pad_r]
        ring_cols[:, ch] = sm_r
    ang_idx = np.clip(((np.arctan2(dy_m, dx_m) + np.pi) / (2.0 * np.pi) * n_ang).astype(np.int32) % n_ang, 0, n_ang - 1)
    rim_blend = np.clip((udist - src_r * 0.895) / (src_r * 0.068), 0.0, 1.0)
    rim_blend = rim_blend * rim_blend * (3.0 - 2.0 * rim_blend)
    for ch in range(3):
        rim_est = ring_cols[ang_idx, ch]
        healed_up[:, :, ch] = healed_up[:, :, ch] * (1.0 - rim_blend) + rim_est * rim_blend

    box_r = int(round(src_r * 1.04))
    cx_i, cy_i = int(round(src_cx)), int(round(src_cy))
    pad_m = np.zeros((box_r * 2, box_r * 2, 3), dtype=np.float32)
    pad_m[:, :] = np.array([232.0, 236.0, 248.0], dtype=np.float32)
    y0s, y1s = max(0, cy_i - box_r), min(up_h, cy_i + box_r)
    x0s, x1s = max(0, cx_i - box_r), min(up_w, cx_i + box_r)
    pad_m[y0s - (cy_i - box_r):y1s - (cy_i - box_r), x0s - (cx_i - box_r):x1s - (cx_i - box_r)] = healed_up[y0s:y1s, x0s:x1s]

    target_box = int(round(MR * 2.08))
    moon_sq = np.array(
        Image.fromarray(np.clip(pad_m, 0, 255).astype(np.uint8), mode="RGB").resize((target_box, target_box), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )

    moon_canvas = np.full((H, W, 3), 235.0, dtype=np.float32)
    mx_l = int(round(MCX - target_box / 2.0))
    my_t = int(round(MCY - target_box / 2.0))
    moon_canvas[my_t:my_t + target_box, mx_l:mx_l + target_box] = moon_sq

    # --- 3. Synthesize Refined Default Serene Midnight-Blue Title Screen (gui/main_menu.webp) ---
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = xx / float(W), yy / float(H)
    mdist = np.sqrt((xx - MCX) ** 2 + (yy - MCY) ** 2)

    serene = np.zeros((H, W, 3), dtype=np.float32)
    s_tl = np.array([4.0, 7.0, 18.0], dtype=np.float32)
    s_tr = np.array([13.0, 28.0, 72.0], dtype=np.float32)
    s_bl = np.array([7.0, 11.0, 26.0], dtype=np.float32)
    s_br = np.array([22.0, 42.0, 96.0], dtype=np.float32)
    sx_g = nx ** 0.90
    for ch in range(3):
        t_row = s_tl[ch] * (1.0 - sx_g) + s_tr[ch] * sx_g
        b_row = s_bl[ch] * (1.0 - sx_g) + s_br[ch] * sx_g
        serene[:, :, ch] = t_row * (1.0 - ny) + b_row * ny

    # Silky silver-white -> tranquil moonlit periwinkle -> deep midnight sapphire scatter (distinct from Eclipse cyan!)
    d_out_def = np.maximum(0.0, mdist - MR)
    wide_glow = np.exp(-((mdist / 700.0) ** 1.75))
    mid_glow = np.exp(-((d_out_def / 170.0) ** 1.52))
    near_glow = np.exp(-((d_out_def / 42.0) ** 1.52))
    limb_kiss = np.exp(-((d_out_def / 11.0) ** 1.55))
    serene[:, :, 0] += 14.0 * wide_glow + 24.0 * mid_glow + 54.0 * near_glow + 84.0 * limb_kiss
    serene[:, :, 1] += 25.0 * wide_glow + 38.0 * mid_glow + 68.0 * near_glow + 92.0 * limb_kiss
    serene[:, :, 2] += 52.0 * wide_glow + 64.0 * mid_glow + 96.0 * near_glow + 112.0 * limb_kiss

    # Crisp cool silver-pearl lunar mare tonal grading + natural spherical sheen + seamless luminous edge
    def_lum = 0.299 * moon_canvas[:, :, 0] + 0.587 * moon_canvas[:, :, 1] + 0.114 * moon_canvas[:, :, 2]
    def_inner = mdist < MR * 0.94
    dp_hi = float(np.percentile(def_lum[def_inner], 96)) if np.any(def_inner) else 248.0
    dp_lo = float(np.percentile(def_lum[def_inner], 4)) if np.any(def_inner) else 198.0
    dm_t = np.clip((def_lum - dp_lo) / max(28.0, dp_hi - dp_lo), 0.0, 1.0)
    dm_t = 0.22 + 0.78 * (dm_t ** 0.94)
    def_micro = _periodic_fft_noise(W // 2, H // 2, beta=2.7, min_freq=10.0, max_freq=68.0, seed=2049)
    def_micro_full = np.array(
        Image.fromarray(def_micro, mode="F").resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    )
    dm_t = np.clip(dm_t + def_micro_full * 0.020, 0.0, 1.0)
    dc_mare = np.array([186.0, 194.0, 220.0], dtype=np.float32)
    dc_high = np.array([244.0, 247.0, 255.0], dtype=np.float32)
    m_def = np.zeros((H, W, 3), dtype=np.float32)
    for ch in range(3):
        graded_d = dc_mare[ch] * (1.0 - dm_t) + dc_high[ch] * dm_t
        m_def[:, :, ch] = graded_d * 0.80 + moon_canvas[:, :, ch] * 0.20

    disc_a = np.clip((MR + 2.5 - mdist) / 7.5, 0.0, 1.0)
    disc_a = disc_a * disc_a * (3.0 - 2.0 * disc_a)
    d_in_def = np.maximum(0.0, MR - mdist)
    def_rim_bloom = np.exp(-((d_in_def / 18.0) ** 1.65)) * 0.36
    m_def[:, :, 0] = np.clip(m_def[:, :, 0] + (252.0 - m_def[:, :, 0]) * def_rim_bloom, 0, 255)
    m_def[:, :, 1] = np.clip(m_def[:, :, 1] + (254.0 - m_def[:, :, 1]) * def_rim_bloom, 0, 255)
    m_def[:, :, 2] = np.clip(m_def[:, :, 2] + (255.0 - m_def[:, :, 2]) * def_rim_bloom, 0, 255)
    for ch in range(3):
        serene[:, :, ch] = serene[:, :, ch] * (1.0 - disc_a) + m_def[:, :, ch] * disc_a

    rng = np.random.default_rng(2000)
    serene += rng.normal(0.0, 0.55, size=(H, W, 3)).astype(np.float32)
    ser_im = Image.fromarray(np.clip(serene, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    ser_im = _draw_multiscale_starfield(
        ser_im, seed=2000, count=150, mcx=MCX, mcy=MCY, mr_excl=MR + 68,
        x_min=140, y_max_ratio=0.72, left_soften_x=540,
    )

    # Silky moonlit nocturnal horizon veil (smooth C-inf shading, zero dark blotches!)
    def_mist = _render_volumetric_cloud_strip(
        W, 430, seed=4012, mode="default_mist",
        palette=((12, 22, 54), (28, 52, 108), (82, 118, 184), (174, 204, 244)),
        max_alpha=72, light_step=(8, -14), optical_k=1.08, res_scale=0.5,
    )
    dm_arr = np.array(def_mist, dtype=np.float32)
    mx_f = np.clip((np.linspace(0.0, 1.0, W, dtype=np.float32) - 0.24) / 0.42, 0.0, 1.0)
    mx_f = mx_f * mx_f * (3.0 - 2.0 * mx_f)
    dm_arr[:, :, 3] *= mx_f[None, :]
    mist_full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mist_full.paste(Image.fromarray(np.clip(dm_arr, 0, 255).astype(np.uint8), mode="RGBA"), (0, H - 430))
    ser_im = Image.alpha_composite(ser_im, mist_full)

    # Composite intact-ear crisp-corner 3x-SS SDF sumi-indigo `月姫` centered on moon
    logo_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lx = int(round(MCX - def_logo_im.width / 2.0))
    ly = int(round(MCY - def_logo_im.height / 2.0 + 3))
    logo_layer.paste(def_logo_im, (lx, ly))
    ser_im = Image.alpha_composite(ser_im, logo_layer)

    mm_out = os.path.join(g_dir, "main_menu.webp")
    ser_im.convert("RGB").save(mm_out, "WEBP", quality=94, method=4)

    # --- 4. Synthesize Standalone Eclipse Full Moon Layer (gui/title_eclipse_moon.png, 960x960 at 850,16) ---
    #     Seamless continuous pure-white radiant limb blooming directly from pale silver-lavender moon
    #     into glowing pearl-aqua -> ice-cyan -> cobalt atmospheric corona (ZERO dark circular seam, ZERO hard donut ring!)
    CW = 960
    mx0, my0 = 850, 16
    moon_patch = np.zeros((CW, CW, 3), dtype=np.float32)
    sy0, sy1 = max(0, my0), min(H, my0 + CW)
    sx0, sx1 = max(0, mx0), min(W, mx0 + CW)
    moon_patch[sy0 - my0:sy1 - my0, sx0 - mx0:sx1 - mx0] = moon_canvas[sy0:sy1, sx0:sx1]

    cyy, cxx = np.mgrid[0:CW, 0:CW].astype(np.float32)
    cdist = np.sqrt((cxx - CW / 2.0) ** 2 + (cyy - CW / 2.0) ** 2)
    m_lum = 0.299 * moon_patch[:, :, 0] + 0.587 * moon_patch[:, :, 1] + 0.114 * moon_patch[:, :, 2]

    # Delicate luminous silver-lavender lunar surface matching the reference mood
    disc_inner = cdist < MR * 0.94
    p_hi = float(np.percentile(m_lum[disc_inner], 96)) if np.any(disc_inner) else 248.0
    p_lo = float(np.percentile(m_lum[disc_inner], 4)) if np.any(disc_inner) else 198.0
    mare_t = np.clip((m_lum - p_lo) / max(28.0, p_hi - p_lo), 0.0, 1.0)
    mare_t = 0.18 + 0.82 * (mare_t ** 0.92)
    micro_lo = _periodic_fft_noise(CW, CW, beta=2.9, min_freq=5.0, max_freq=26.0, seed=907)
    micro_hi = _periodic_fft_noise(CW, CW, beta=2.5, min_freq=18.0, max_freq=96.0, seed=909)
    mare_t = np.clip(mare_t + micro_lo * 0.026 + micro_hi * 0.018, 0.0, 1.0)

    c_mare = np.array([170.0, 180.0, 214.0], dtype=np.float32)
    c_high = np.array([236.0, 241.0, 252.0], dtype=np.float32)
    m_rgb = np.zeros((CW, CW, 3), dtype=np.float32)
    for ch in range(3):
        graded = c_mare[ch] * (1.0 - mare_t) + c_high[ch] * mare_t
        m_rgb[:, :, ch] = np.clip(graded * 0.84 + (moon_patch[:, :, ch] * 0.90) * 0.16, 0, 250)

    # Continuous inner limb bloom up to blazing pure white (254, 255, 255) right at cdist == MR!
    d_in = np.maximum(0.0, MR - cdist)
    inner_bloom = np.exp(-((d_in / 24.0) ** 1.55))
    inner_bloom_core = np.exp(-((d_in / 8.5) ** 1.70))
    limb_w = np.clip(inner_bloom * 0.68 + inner_bloom_core * 0.32, 0.0, 1.0)
    m_rgb[:, :, 0] = m_rgb[:, :, 0] * (1.0 - limb_w) + 254.0 * limb_w
    m_rgb[:, :, 1] = m_rgb[:, :, 1] * (1.0 - limb_w) + 255.0 * limb_w
    m_rgb[:, :, 2] = m_rgb[:, :, 2] * (1.0 - limb_w) + 255.0 * limb_w

    # Smooth monotonic outer radiant bloom: white at MR -> luminous pearl-aqua -> glowing ice-cyan -> transparent
    d_out = np.maximum(0.0, cdist - MR)
    edge_fade = np.clip((CW / 2.0 - cdist) / 56.0, 0.0, 1.0)
    edge_fade = edge_fade * edge_fade * (3.0 - 2.0 * edge_fade)
    # Continuous alpha = 1.0 at d_out=0, smoothly decaying outward with radiant pearl-aqua -> ice-cyan aura!
    halo_a = (
        0.54 * np.exp(-((d_out / 24.0) ** 1.50))
        + 0.34 * np.exp(-((d_out / 66.0) ** 1.45))
        + 0.12 * np.exp(-((d_out / 128.0) ** 1.50))
    ) * edge_fade
    disc_c = np.clip((MR + 1.5 - cdist) / 4.0, 0.0, 1.0)
    disc_c = disc_c * disc_c * (3.0 - 2.0 * disc_c)
    tot_a = disc_c + (1.0 - disc_c) * halo_a

    # Seamless color ramp: matches (254, 255, 255) at d_out=0, transitions cleanly to reference pearl-aqua -> ice-cyan!
    t_aq = 1.0 - np.exp(-((d_out / 22.0) ** 1.35))
    t_cy = 1.0 - np.exp(-((d_out / 74.0) ** 1.30))
    h_rgb = np.zeros((CW, CW, 3), dtype=np.float32)
    h_rgb[:, :, 0] = 254.0 * (1.0 - t_aq) + (140.0 * (1.0 - t_cy) + 56.0 * t_cy) * t_aq
    h_rgb[:, :, 1] = 255.0 * (1.0 - t_aq) + (246.0 * (1.0 - t_cy) + 186.0 * t_cy) * t_aq
    h_rgb[:, :, 2] = 255.0

    moon_rgba = np.zeros((CW, CW, 4), dtype=np.uint8)
    for ch in range(3):
        moon_rgba[:, :, ch] = np.clip(h_rgb[:, :, ch] * (1.0 - disc_c) + m_rgb[:, :, ch] * disc_c, 0, 255).astype(np.uint8)
    moon_rgba[:, :, 3] = np.clip(tot_a * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(moon_rgba, mode="RGBA").save(os.path.join(g_dir, "title_eclipse_moon.png"))

    print(f"[OK] Synthesized BYOA user-derived title art (main_menu.webp + seamless eclipse moon & crisp SDF kanji) in {g_dir}")


def build_title_particle_sprites(out_gui_dir=None):
    """
    Build 5 original 4x-supersampled astronomical starry-night particle sprites
    in gui/particles/ for real-time per-particle animation on both Default & Eclipse title screens:
      1. star_glint.png        (96x96)  - needle-fine 4-point celestial starlight twinkle
      2. moon_dust.png         (64x64)  - ultra-fine silver-ice-blue moonlight dust mote
      3. moon_dust_violet.png  (64x64)  - ultra-fine pale-violet mist light dust mote (Eclipse crevices)
      4. meteor_silver.png     (256x24) - slender silver-white shooting star with gossamer fading tail
      5. meteor_cyan.png       (256x24) - slender pale-cyan shooting star with gossamer fading tail
    Contains ZERO copyrighted artwork — 100% open-source procedural graphics!
    """
    g_dir = out_gui_dir or GUI_DIR
    p_dir = os.path.join(g_dir, "particles")
    os.makedirs(p_dir, exist_ok=True)

    # Clean any legacy crystal-shard or unused bokeh sprites so zero dead assets remain
    for stale_p in (
        "glass_shard_cyan.png",
        "glass_shard_silver.png",
        "glass_shard_violet.png",
        "bokeh_soft.png",
    ):
        sp = os.path.join(p_dir, stale_p)
        if os.path.isfile(sp):
            try:
                os.remove(sp)
            except OSError:
                pass

    # 1. Ultra-Refined Celestial 4-Point Starlight Twinkle (96x96 4x-SS — needle-fine silk rays)
    S, sz = 4, 96
    N = sz * S
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    dx = (xx - N * 0.5) / float(N * 0.5)
    dy = (yy - N * 0.5) / float(N * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    ray_v = np.exp(-np.abs(dx) * 76.0) * np.exp(-(np.abs(dy) / 0.52) ** 1.45)
    ray_h = np.exp(-np.abs(dy) * 76.0) * np.exp(-(np.abs(dx) / 0.40) ** 1.45)
    core = np.exp(-((r / 0.052) ** 1.80))
    halo = np.exp(-((r / 0.18) ** 1.95)) * 0.30
    edge_fade = np.clip((0.94 - r) / 0.24, 0.0, 1.0)
    inten = np.clip((core * 1.15 + (ray_v + ray_h) * 0.78 + halo) * edge_fade, 0.0, 1.0)
    core_w = np.clip(core * 1.45, 0.0, 1.0)
    rgba = np.zeros((N, N, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(184.0 + 71.0 * core_w, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(228.0 + 27.0 * core_w, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = 255
    rgba[:, :, 3] = np.clip(inten * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").resize((sz, sz), Image.Resampling.LANCZOS).save(os.path.join(p_dir, "star_glint.png"))

    # 2 & 3. Ultra-fine glowing moonlit dust motes (64x64 4x-SS — pinpoint jewel core + velvety aura)
    def make_dust_mote(fname, halo_rgb):
        sd, szd = 4, 64
        Nd = szd * sd
        yyd, xxd = np.mgrid[0:Nd, 0:Nd].astype(np.float32)
        r_d = np.sqrt(((xxd - Nd * 0.5) / (Nd * 0.45)) ** 2 + ((yyd - Nd * 0.5) / (Nd * 0.45)) ** 2)
        core_d = np.exp(-((r_d / 0.14) ** 2.0))
        halo_d = np.exp(-((r_d / 0.46) ** 2.0)) * 0.40
        alpha_d = np.clip((core_d + halo_d) * np.clip((1.0 - r_d) / 0.28, 0.0, 1.0), 0.0, 1.0)
        out = np.zeros((Nd, Nd, 4), dtype=np.uint8)
        for ch in range(3):
            out[:, :, ch] = np.clip(halo_rgb[ch] + (255.0 - halo_rgb[ch]) * core_d, 0, 255).astype(np.uint8)
        out[:, :, 3] = np.clip(alpha_d * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(out, mode="RGBA").resize((szd, szd), Image.Resampling.LANCZOS).save(os.path.join(p_dir, fname))

    make_dust_mote("moon_dust.png", (184.0, 228.0, 255.0))
    make_dust_mote("moon_dust_violet.png", (216.0, 186.0, 255.0))

    # 4 & 5. Slender Astronomical Shooting Star Streaks (256x24 4x-SS -> head at u=0.89, gossamer fading tail -> u=0.03)
    def make_meteor_streak(fname, tail_rgb):
        sm, mw, mh = 4, 256, 24
        Nw, Nh = mw * sm, mh * sm
        yym, xxm = np.mgrid[0:Nh, 0:Nw].astype(np.float32)
        u = xxm / float(Nw)
        v = (yym - Nh * 0.5) / float(Nh * 0.5)
        u_head = 0.89

        # Crisp pinpoint meteor head (slender luminous nucleus + tiny airy halo, never a fat blob)
        du_h = (u - u_head) / 0.011
        dv_h = v / 0.145
        head_core = np.exp(-(du_h * du_h + dv_h * dv_h))
        head_halo = np.exp(-(((u - u_head) / 0.030) ** 2 + (v / 0.34) ** 2)) * 0.34

        # Razor-thin tapered tail trailing leftward from u_head -> 0.03
        t_tail = np.clip((u_head - u) / (u_head - 0.03), 0.0, 1.0)
        in_tail = np.clip((u_head + 0.012 - u) / 0.014, 0.0, 1.0) * np.clip((u - 0.025) / 0.075, 0.0, 1.0)
        sigma_core = 0.072 * (1.0 - 0.72 * t_tail) + 0.015
        sigma_sheath = 0.20 * (1.0 - 0.58 * t_tail) + 0.035
        tail_falloff = (1.0 - t_tail) ** 2.30
        tail_core = np.exp(-((v / sigma_core) ** 2)) * tail_falloff * in_tail * 0.92
        tail_sheath = np.exp(-((v / sigma_sheath) ** 2)) * ((1.0 - t_tail) ** 2.75) * in_tail * 0.24

        # Zero out cleanly before vertical borders so rotated GL2 bilinear sampling never clips
        v_fade = np.clip((0.92 - np.abs(v)) / 0.22, 0.0, 1.0)
        inten_m = np.clip((head_core * 1.15 + head_halo + tail_core + tail_sheath) * v_fade, 0.0, 1.0)
        hot_w = np.clip(head_core * 1.25 + tail_core * 0.65, 0.0, 1.0)

        out = np.zeros((Nh, Nw, 4), dtype=np.uint8)
        for ch in range(3):
            out[:, :, ch] = np.clip(tail_rgb[ch] * (1.0 - hot_w) + 255.0 * hot_w, 0, 255).astype(np.uint8)
        out[:, :, 3] = np.clip(inten_m * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(out, mode="RGBA").resize((mw, mh), Image.Resampling.LANCZOS).save(os.path.join(p_dir, fname))

    make_meteor_streak("meteor_silver.png", (196.0, 220.0, 255.0))
    make_meteor_streak("meteor_cyan.png", (130.0, 232.0, 255.0))
    print(f"[OK] Built 5 astronomical 4x-SS starry-night particle sprites in {p_dir}")


def build_eclipse_sky_and_clouds(out_gui_dir=None):
    """
    Build 100% original procedural Eclipse sky, Default & Eclipse breathing lunar auras,
    3 seamless Beer-Lambert volumetric cloud layers, left readability veil & optical particle sprites.
    Contains ZERO copyrighted artwork — safe to track directly in open-source Git!
    """
    g_dir = out_gui_dir or GUI_DIR
    os.makedirs(g_dir, exist_ok=True)
    W, H = 1920, 1080
    MCX, MCY, MR = 1330.5, 495.5, 346.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = xx / float(W)
    ny = yy / float(H)
    mdist = np.sqrt((xx - MCX) ** 2 + (yy - MCY) ** 2)

    # --- A. Pure Saturated Royal Cobalt-Indigo -> Violet Twilight Sky ---
    sky = np.zeros((H, W, 3), dtype=np.float32)
    c_tl = np.array([10.0, 14.0, 56.0], dtype=np.float32)
    c_tr = np.array([14.0, 48.0, 206.0], dtype=np.float32)
    c_bl = np.array([34.0, 20.0, 94.0], dtype=np.float32)
    c_br = np.array([86.0, 48.0, 184.0], dtype=np.float32)

    sx = nx ** 0.82
    sy = ny ** 1.02
    for ch in range(3):
        top_c = c_tl[ch] * (1.0 - sx) + c_tr[ch] * sx
        bot_c = c_bl[ch] * (1.0 - sx) + c_br[ch] * sx
        sky[:, :, ch] = top_c * (1.0 - sy) + bot_c * sy

    sky_glow = np.exp(-((mdist / 590.0) ** 1.80))
    sky[:, :, 0] += 34.0 * sky_glow
    sky[:, :, 1] += 88.0 * sky_glow
    sky[:, :, 2] += 146.0 * sky_glow

    vgx, vgy = 0.48 * W, 0.84 * H
    vdist = np.sqrt(((xx - vgx) / (W * 0.56)) ** 2 + ((yy - vgy) / (H * 0.44)) ** 2)
    vg = np.exp(-(vdist ** 2))
    sky[:, :, 0] += 84.0 * vg
    sky[:, :, 1] += 28.0 * vg
    sky[:, :, 2] += 118.0 * vg

    rng = np.random.default_rng(200012)
    sky += rng.normal(0.0, 0.72, size=(H, W, 3)).astype(np.float32)
    sky_im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    sky_im = _draw_multiscale_starfield(
        sky_im, seed=200012, count=125, mcx=MCX, mcy=MCY, mr_excl=MR + 60,
        x_min=40, y_max_ratio=0.68, left_soften_x=480,
    )

    ecl_out = os.path.join(g_dir, "main_menu_eclipse_sky.webp")
    sky_im.convert("RGB").save(ecl_out, "WEBP", quality=94, method=4)

    # --- B. Breathing Additive Lunar Corona & Default Subtle Midnight Aura (960x960, outer rim ONLY) ---
    CW = 960
    cyy, cxx = np.mgrid[0:CW, 0:CW].astype(np.float32)
    cdist = np.sqrt((cxx - CW / 2.0) ** 2 + (cyy - CW / 2.0) ** 2)
    outer_t = np.clip((cdist - MR * 0.86) / (MR * 0.16), 0.0, 1.0)
    outer_mask = outer_t * outer_t * (3.0 - 2.0 * outer_t)
    edge_clip = np.clip((CW / 2.0 - cdist) / 68.0, 0.0, 1.0)
    edge_clip = edge_clip * edge_clip * (3.0 - 2.0 * edge_clip)
    t_outer = np.clip((cdist - MR * 0.94) / 145.0, 0.0, 1.0)

    # B1. Eclipse silky pearl-aqua -> ice-cyan atmospheric Rayleigh shimmer corona (wide soft breath, zero hard ring!)
    ring = (
        np.exp(-(((cdist - MR * 1.01) / 48.0) ** 2)) * 0.44
        + np.exp(-((np.maximum(0.0, cdist - MR * 0.97) / 142.0) ** 1.48)) * 0.56
    ) * outer_mask * edge_clip
    cor = np.zeros((CW, CW, 4), dtype=np.uint8)
    cor[:, :, 0] = np.clip(182.0 * (1.0 - t_outer) + 84.0 * t_outer, 0, 255).astype(np.uint8)
    cor[:, :, 1] = np.clip(242.0 * (1.0 - t_outer) + 172.0 * t_outer, 0, 255).astype(np.uint8)
    cor[:, :, 2] = 255
    cor[:, :, 3] = np.clip(ring * 86.0, 0, 255).astype(np.uint8)
    Image.fromarray(cor, mode="RGBA").save(os.path.join(g_dir, "title_eclipse_corona.png"))

    # B2. Default Menu serene slow-breathing silver-ice -> sapphire rim aura
    d_ring = (
        np.exp(-(((cdist - MR * 1.01) / 48.0) ** 2)) * 0.38
        + np.exp(-((np.maximum(0.0, cdist - MR * 0.97) / 136.0) ** 1.55)) * 0.44
    ) * outer_mask * edge_clip
    d_cor = np.zeros((CW, CW, 4), dtype=np.uint8)
    d_cor[:, :, 0] = np.clip(198.0 * (1.0 - t_outer) + 106.0 * t_outer, 0, 255).astype(np.uint8)
    d_cor[:, :, 1] = np.clip(226.0 * (1.0 - t_outer) + 148.0 * t_outer, 0, 255).astype(np.uint8)
    d_cor[:, :, 2] = 255
    d_cor[:, :, 3] = np.clip(d_ring * 66.0, 0, 255).astype(np.uint8)
    Image.fromarray(d_cor, mode="RGBA").save(os.path.join(g_dir, "title_default_aura.png"))

    # --- C. Three Horizontally Seamless Volumetric Beer-Lambert Cloud Layers ---
    cloud_high = _render_volumetric_cloud_strip(
        1920, 420, seed=108, mode="high",
        palette=((44, 46, 158), (116, 112, 224), (210, 208, 255), (250, 250, 255)),
        max_alpha=106, light_step=(12, 10), optical_k=0.86, res_scale=0.667,
    )
    cloud_high.save(os.path.join(g_dir, "title_cloud_high.png"))

    cloud_far = _render_volumetric_cloud_strip(
        1920, 560, seed=2026, mode="cumulus",
        palette=((38, 24, 122), (118, 66, 206), (222, 178, 252), (255, 248, 255)),
        max_alpha=244, light_step=(12, -16), optical_k=1.28, res_scale=0.667,
    )
    cloud_far.save(os.path.join(g_dir, "title_cloud_far.png"))

    cloud_near = _render_volumetric_cloud_strip(
        1920, 430, seed=7741, mode="near",
        palette=((50, 32, 144), (140, 88, 222), (234, 202, 255), (255, 250, 255)),
        max_alpha=146, light_step=(10, -14), optical_k=1.06, res_scale=0.667,
    )
    cloud_near.save(os.path.join(g_dir, "title_cloud_near.png"))

    # --- D. Velvet-Indigo Left Menu Readability Veil ---
    vw = 780
    veil = np.zeros((H, vw, 4), dtype=np.uint8)
    vx = np.linspace(0.0, 1.0, vw, dtype=np.float32)[None, :]
    vy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    tx = np.clip((vx - 0.18) / 0.82, 0.0, 1.0)
    hx = 1.0 - (tx * tx * (3.0 - 2.0 * tx))
    lower_boost = 0.78 + 0.22 * np.clip((vy - 0.35) / 0.55, 0.0, 1.0)
    veil[:, :, 0] = 14
    veil[:, :, 1] = 10
    veil[:, :, 2] = 44
    veil[:, :, 3] = np.clip(hx * lower_boost * 218.0, 0, 255).astype(np.uint8)
    Image.fromarray(veil, mode="RGBA").save(os.path.join(g_dir, "title_eclipse_left_veil.png"))

    # --- E. Astronomical Starry-Night Particle Sprites (star glints, slender meteors & ultra-fine dust) ---
    build_title_particle_sprites(out_gui_dir=g_dir)
    for stale_mote in ("title_motes_a.png", "title_motes_b.png"):
        stale_p = os.path.join(g_dir, stale_mote)
        if os.path.isfile(stale_p):
            try:
                os.remove(stale_p)
            except OSError:
                pass
    print(f"[OK] Built original procedural Eclipse sky, auras, 3 seamless clouds & optical particle sprites in {g_dir}")


def main():
    bundle_fonts()
    build_frosted_mist_sprites()
    build_silky_inner_backdrops()
    build_refined_music_disc_and_icons()
    build_original_ui_audio()
    build_original_window_icon()
    build_eclipse_sky_and_clouds()
    print("=== Open-Source Frosted Mist UI Asset Build Complete (Zero Copyrighted Assets) ===")


if __name__ == "__main__":
    main()
