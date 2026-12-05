# -*- coding: utf-8 -*-
"""
Blue Glass Engine - Unified Multi-Edition BYOA (Bring Your Own Assets) Importer
===============================================================================
Imports legally owned original Tsukihime (2000) / Tsukibako / Fan-Translated
assets locally into Tsukihime_HD/game/ so the open-source repository remains
100% free of copyrighted artwork, audio, and script text.

Supported Editions & Formats:
  - Archives : arc.nsa, arc1..9.nsa (raw + SPB + LZSS), arc.sar, and loose directories
  - Scripts  : 0.txt, split 00..99.txt, encrypted nscript.dat (^ 0x84 XOR)
  - Encodings: Auto-detected UTF-8 / GB18030 (SC) / Shift-JIS CP932 (JP) / Big5 (TC)
  - Audio    : WAV / FLAC / OGG / MP3 with automatic CD-DA track02..11 offset mapping
  - Quality  : --quality fast (pure CPU, ~10s, zero GPU needed)
               --quality hd   (optional Vulkan Real-ESRGAN 4x upscale)
               --hd-pack DIR  (reuse pre-upscaled local bg/cg/tachi/word folders)
"""

import os
import re
import io
import sys
import json
import time
import shutil
import zipfile
import tempfile
import argparse
import subprocess
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from PIL import Image

if getattr(sys, "frozen", False):
    ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _SCRIPTS_DIR = os.path.join(ROOT, "scripts")
    _PY_PKG_DIR = os.path.join(ROOT, "Tsukihime_HD", "game", "python-packages")
    for _p in (_PY_PKG_DIR, _SCRIPTS_DIR):
        if _p not in sys.path:
            sys.path.insert(0, _p)

import build_ui_theme as ui_theme
import transpile_tsukihime as transpiler
from bghd_importer import (
    FULL_RGB_WORDS,
    MOBILE_PACK_FORMAT,
    MOBILE_PACK_MIN_ENGINE_VERSION,
    MOBILE_PACK_SCHEMA_VERSION,
    NScripterVFS,
    OPTIONAL_MOBILE_FONTS,
    PORTRAIT_SPECS,
    RPA3_KEY as _RPA3_KEY,
    StreamingRPA3Writer,
    collect_vfs_image_jobs as _collect_vfs_image_jobs,
    decompress_lzss as _decompress_lzss,
    decompress_spb as _decompress_spb,
    discover_and_decode_script_from_dir as discover_and_decode_script,
    discover_audio_sources_from_dir as _discover_audio_sources_core,
    extract_splash_quote as _extract_splash_quote,
    find_title_vfs_key as _find_title_vfs_key,
    generate_image_definitions as _generate_image_definitions_core,
    is_valid_mobile_zip_entry as _is_valid_mobile_zip_entry,
    normalize_manifest_lang as _normalize_manifest_lang,
    sha256_file as _sha256_file,
    write_byoa_meta as _write_byoa_meta,
    write_rpa3_archive,
)

_ALPHA_SNAP_LUT = [
    0 if (255 - i) < 12 else (255 if (255 - i) > 243 else (255 - i))
    for i in range(256)
]


def split_nscripter_alpha_image(im_rgb):
    """
    Split an NScripter ':a;' double-width side-by-side image (left=RGB, right=inverted alpha mask)
    into a clean RGBA PIL Image with JPEG edge cleanup (fast pure-Pillow LUT).
    """
    im = im_rgb.convert("RGB")
    w, h = im.size
    half = w // 2
    rgb = im.crop((0, 0, half, h))
    # Inverted grayscale alpha: white (255) = transparent, black (0) = opaque,
    # snapping JPEG mosquito noise near pure 0 / pure 255 via LUT.
    alpha = im.crop((half, 0, half * 2, h)).convert("L").point(_ALPHA_SNAP_LUT)
    rgb.putalpha(alpha)
    return rgb


def _discover_audio_sources(vfs, source_dir):
    se_items, bgm_items, cd_offset = _discover_audio_sources_core(
        vfs, source_dir, prefer_compressed=False
    )
    if cd_offset == -1:
        print("      [INFO] Detected CD-DA track02..11 offset; remapping to 01..10.")
    return se_items, bgm_items, cd_offset


def import_audio(vfs, source_dir, target_game):
    """
    Import original SE (from VFS wave/*, se/*, sound/*) and multi-format BGM (WAV/FLAC/OGG/MP3)
    with automatic CD-DA track02..11 offset detection and stale-extension cleanup.
    Returns audio_ext_map: {"01": "01.wav", "se_01": "se_01.wav", ...}
    """
    audio_dst = os.path.join(target_game, "audio")
    os.makedirs(audio_dst, exist_ok=True)
    ext_map = {}

    def _clean_stale_audio(stem, keep_ext):
        if stem.startswith("ui_"):
            return
        for old_ext in (".wav", ".flac", ".ogg", ".mp3"):
            if old_ext == keep_ext:
                continue
            stale = os.path.join(audio_dst, f"{stem}{old_ext}")
            if os.path.isfile(stale):
                try:
                    os.remove(stale)
                except OSError:
                    pass

    se_items, bgm_items, _ = _discover_audio_sources(vfs, source_dir)

    for stem, (_, key), ext in se_items:
        _clean_stale_audio(stem, ext)
        bname = f"{stem}{ext}"
        dst = os.path.join(audio_dst, bname)
        with open(dst, "wb") as f:
            f.write(vfs.read_bytes(key))
        ext_map[stem] = bname

    for stem_out, (src_kind, src_ref), ext in bgm_items:
        _clean_stale_audio(stem_out, ext)
        dst_name = f"{stem_out}{ext}"
        dst_path = os.path.join(audio_dst, dst_name)
        if src_kind == "disk":
            shutil.copy2(src_ref, dst_path)
        else:
            with open(dst_path, "wb") as bf:
                bf.write(vfs.read_bytes(src_ref))
        ext_map[stem_out] = dst_name

    se_cnt = len(se_items)
    bgm_cnt = len(bgm_items)
    print(f"[2/6] Audio imported: {se_cnt} SE tracks, {bgm_cnt}/10 BGM tracks.")
    if bgm_cnt < 10:
        print("      [NOTE] Some BGM tracks were not found; game will still run cleanly with available tracks.")
    return ext_map


def _find_realesrgan():
    local = os.path.join(ROOT, "tools", "realesrgan", "realesrgan-ncnn-vulkan.exe")
    if os.path.exists(local):
        return local, os.path.join(ROOT, "tools", "realesrgan", "models")
    in_path = shutil.which("realesrgan-ncnn-vulkan")
    if in_path:
        return in_path, None
    return None, None


def import_images(vfs, target_game, quality="fast", hd_pack=None):
    """Extract and convert all BG / CG / Tachi / Word assets into lowercase WebP."""
    img_root = os.path.join(target_game, "images")
    sub_dirs = {k: os.path.join(img_root, k) for k in ("bg", "cg", "tachi", "word")}
    for d in sub_dirs.values():
        os.makedirs(d, exist_ok=True)

    # Optional pre-upscaled local HD pack fast-copy
    if hd_pack and os.path.isdir(hd_pack):
        copied = 0
        for cat in ("bg", "cg", "tachi", "word"):
            src_c = os.path.join(hd_pack, cat)
            if not os.path.isdir(src_c):
                continue
            for fn in os.listdir(src_c):
                if fn.lower().endswith(".webp"):
                    shutil.copy2(os.path.join(src_c, fn), os.path.join(sub_dirs[cat], fn.lower()))
                    copied += 1
        if copied >= 600:
            print(f"[3/6] Imported {copied} pre-upscaled WebP images from --hd-pack.")
            return copied

    # Collect deduplicated VFS image jobs: (vfs_key, category, stem, is_alpha_split)
    jobs = _collect_vfs_image_jobs(vfs)

    use_hd = False
    esrgan_exe, esrgan_models = None, None
    if quality == "hd":
        esrgan_exe, esrgan_models = _find_realesrgan()
        if esrgan_exe:
            use_hd = True
        else:
            print("      [WARN] realesrgan-ncnn-vulkan not found; falling back cleanly to --quality fast (CPU).")

    if not use_hd:
        print(f"[3/6] Extracting & converting {len(jobs)} images (CPU Fast Mode -> WebP)...")

        def worker(job):
            key, cat, stem, is_alpha = job
            raw = vfs.read_bytes(key)
            im = Image.open(io.BytesIO(raw))
            out_path = os.path.join(sub_dirs[cat], f"{stem}.webp")
            if is_alpha:
                rgba = split_nscripter_alpha_image(im)
                rgba.save(out_path, "WEBP", lossless=True, method=4)
            else:
                im.convert("RGB").save(out_path, "WEBP", quality=92, method=4)
            return out_path

        done = 0
        total_jobs = len(jobs)
        step_mark = max(1, total_jobs // 10)
        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
            futs = [ex.submit(worker, j) for j in jobs]
            for f in as_completed(futs):
                f.result()
                done += 1
                if done == total_jobs or (done % step_mark == 0):
                    pct = int(round(done * 100.0 / max(1, total_jobs)))
                    print(f"      [3/6] Progress: {done}/{total_jobs} ({pct}%)")
        print(f"      [OK] Converted {done} images cleanly into {img_root}.")
        return done

    # Optional Vulkan Real-ESRGAN 4x HD Pipeline (RGB via Vulkan; grayscale alpha mask via LANCZOS!)
    total_jobs = max(1, len(jobs))
    print(f"[3/6] Running Vulkan Real-ESRGAN 4x HD Upscale on {len(jobs)} images...")
    tmp_dir = tempfile.mkdtemp(prefix="_tmp_esrgan_", dir=target_game)
    try:
        in_rgb = os.path.join(tmp_dir, "in_rgb")
        out_rgb = os.path.join(tmp_dir, "out_rgb")
        in_mask = os.path.join(tmp_dir, "in_mask")
        for d in (in_rgb, out_rgb, in_mask):
            os.makedirs(d, exist_ok=True)

        meta = []
        ext_mark = max(1, total_jobs // 5)
        for idx, (key, cat, stem, is_alpha) in enumerate(jobs):
            raw = vfs.read_bytes(key)
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            tag = f"{idx:04d}_{cat}_{stem}"
            if is_alpha:
                w, h = im.size
                im.crop((0, 0, w // 2, h)).save(os.path.join(in_rgb, f"{tag}.png"))
                im.crop((w // 2, 0, (w // 2) * 2, h)).convert("L").save(os.path.join(in_mask, f"{tag}.png"))
            else:
                im.save(os.path.join(in_rgb, f"{tag}.png"))
            meta.append((tag, cat, stem, is_alpha))
            if (idx + 1) == total_jobs or ((idx + 1) % ext_mark == 0):
                pct = int(round((idx + 1) * 15.0 / total_jobs))
                print(f"      [3/6] Progress: {idx + 1}/{total_jobs} ({pct}%)")

        def run_esrgan_with_progress(src_d, dst_d):
            cmd = [esrgan_exe, "-i", src_d, "-o", dst_d, "-n", "realesrgan-x4plus-anime", "-f", "png"]
            if esrgan_models and os.path.isdir(esrgan_models):
                cmd.extend(["-m", esrgan_models])
            log_path = os.path.join(tmp_dir, "esrgan.log")
            cflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            last_pct = 15
            with open(log_path, "wb") as log_f:
                proc = subprocess.Popen(cmd, stdout=log_f, stderr=subprocess.STDOUT, creationflags=cflags)
                while proc.poll() is None:
                    done_now = len(os.listdir(dst_d))
                    pct = 15 + int(round(min(done_now, total_jobs) * 65.0 / total_jobs))
                    if pct >= last_pct + 3 or (done_now >= total_jobs and pct > last_pct):
                        last_pct = pct
                        print(f"      [3/6] Progress: {min(done_now, total_jobs)}/{total_jobs} ({pct}%)")
                    time.sleep(0.5)
                rc = proc.wait()
            if rc != 0:
                err_tail = ""
                try:
                    with open(log_path, "r", encoding="utf-8", errors="replace") as lf:
                        err_tail = lf.read()[-400:]
                except OSError:
                    pass
                raise RuntimeError(f"Real-ESRGAN failed (exit {rc}): {err_tail}")
            print(f"      [3/6] Progress: {total_jobs}/{total_jobs} (80%)")

        run_esrgan_with_progress(in_rgb, out_rgb)

        def pack_hd(rec):
            tag, cat, stem, is_alpha = rec
            with Image.open(os.path.join(out_rgb, f"{tag}.png")) as _rgb_src:
                rgb_im = _rgb_src.convert("RGB")
            out_path = os.path.join(sub_dirs[cat], f"{stem}.webp")
            if is_alpha:
                with Image.open(os.path.join(in_mask, f"{tag}.png")) as _m_src:
                    m_im = _m_src.convert("L")
                if m_im.size != rgb_im.size:
                    m_im = m_im.resize(rgb_im.size, Image.Resampling.LANCZOS)
                a = np.clip(255.0 - np.array(m_im, dtype=np.float32), 0.0, 255.0)
                a = np.where(a < 14.0, 0.0, np.where(a > 242.0, 255.0, a)).astype(np.uint8)
                rgba = Image.fromarray(np.dstack([np.array(rgb_im), a]), mode="RGBA")
                rgba.save(out_path, "WEBP", lossless=True, method=4)
            else:
                rgb_im.save(out_path, "WEBP", quality=92, method=4)

        pack_done = 0
        pack_mark = max(1, total_jobs // 4)
        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
            futs = [ex.submit(pack_hd, rec) for rec in meta]
            for f in as_completed(futs):
                f.result()
                pack_done += 1
                if pack_done == total_jobs or (pack_done % pack_mark == 0):
                    pct = 80 + int(round(pack_done * 20.0 / total_jobs))
                    print(f"      [3/6] Progress: {pack_done}/{total_jobs} ({pct}%)")
        print(f"      [OK] 4x AI-upscaled {len(meta)} images into {img_root}.")
        return len(meta)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def generate_image_definitions(target_game):
    """Write core/image_definitions.rpy dynamically matching extracted WebP inventory."""
    _, (bg_c, cg_c, tachi_c, word_c) = _generate_image_definitions_core(target_game)
    print(f"[4/6] Generated image registry: bg={bg_c}, cg={cg_c}, tachi={tachi_c}, word={word_c}.")


def synthesize_user_derived_gui(vfs, target_game, script_text=None):
    """Build user-derived title moon/kanji & 10 heroine portraits locally from imported assets."""
    gui_dir = os.path.join(target_game, "gui")
    os.makedirs(gui_dir, exist_ok=True)

    # 1. Extract original title1.jpg from VFS and synthesize both Default & Eclipse moon/kanji
    title_key = _find_title_vfs_key(vfs)
    if title_key:
        title1_pil = Image.open(io.BytesIO(vfs.read_bytes(title_key)))
        ui_theme.build_user_derived_title_art(title1_pil, out_gui_dir=gui_dir)
    else:
        print("      [WARN] image/title/title1.jpg not found in archive; keeping fallback title art if present.")

    # 2. Synthesize 10 feathered heroine portraits from extracted tachi sprites
    ui_theme.build_heroine_portrait_assets(game_dir=target_game)

    # 3. Ensure pure-Python synthesized open-source UI chimes & astronomical title particle sprites exist
    ui_theme.build_original_ui_audio(audio_dir=os.path.join(target_game, "audio"))
    _p_dir = os.path.join(gui_dir, "particles")
    _req_particles = (
        "star_glint.png",
        "moon_dust.png",
        "moon_dust_violet.png",
        "meteor_silver.png",
        "meteor_cyan.png",
    )
    _stale_particles = (
        "glass_shard_cyan.png",
        "glass_shard_silver.png",
        "glass_shard_violet.png",
        "bokeh_soft.png",
    )
    if (
        not all(os.path.isfile(os.path.join(_p_dir, fn)) for fn in _req_particles)
        or any(os.path.isfile(os.path.join(_p_dir, fn)) for fn in _stale_particles)
    ):
        ui_theme.build_title_particle_sprites(out_gui_dir=gui_dir)

    # 4. Write gitignored local BYOA splash epigraph dynamically extracted from user's script
    _write_byoa_meta(target_game, script_text)
    print("[5/6] Built locally derived title art, heroine portraits & splash metadata.")


# ==============================================================================
# Android Mobile Pack Exporter (Contract A: .bghd.zip + RPA-3.0 + OGG + Thumbs)
# ==============================================================================


def _find_ffmpeg():
    env_bin = os.environ.get("FFMPEG_BIN", "").strip()
    if env_bin and os.path.isfile(env_bin):
        return env_bin
    for rel in (
        os.path.join(ROOT, "tools", "ffmpeg", "bin", "ffmpeg.exe"),
        os.path.join(ROOT, "tools", "ffmpeg", "ffmpeg.exe"),
    ):
        if os.path.isfile(rel):
            return rel
    in_path = shutil.which("ffmpeg")
    if in_path:
        return in_path
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        if ff and os.path.isfile(ff):
            return ff
    except Exception:
        pass
    return None


def _detect_ogg_encoder():
    """Return ('soundfile', module) or ('ffmpeg', exe_path) or (None, None)."""
    try:
        import soundfile as sf
        if "VORBIS" in sf.available_subtypes("OGG"):
            return "soundfile", sf
    except Exception:
        pass
    ff = _find_ffmpeg()
    if ff:
        return "ffmpeg", ff
    return None, None


def _transcode_to_ogg_file(src_kind, src_ref, vfs, dst_path, encoder_kind, encoder_obj, tmp_dir):
    """
    Transcode a WAV/FLAC source to OGG Vorbis (~160 kbps) safely.
    Uses 16,384-frame chunked streaming for soundfile/libsndfile to avoid
    Windows C-stack overflow on large PCM files.
    """
    if encoder_kind == "soundfile":
        sf = encoder_obj
        src_obj = src_ref if src_kind == "disk" else io.BytesIO(vfs.read_bytes(src_ref))
        with sf.SoundFile(src_obj, "r") as fin:
            with sf.SoundFile(
                dst_path,
                "w",
                samplerate=fin.samplerate,
                channels=fin.channels,
                format="OGG",
                subtype="VORBIS",
                compression_level=0.5,  # ~156-160 kbps Vorbis
            ) as fout:
                for block in fin.blocks(blocksize=16384, dtype="float32"):
                    fout.write(block)
        return

    if encoder_kind == "ffmpeg":
        tmp_in = None
        try:
            if src_kind == "disk":
                in_path = src_ref
            else:
                ext = os.path.splitext(src_ref)[1].lower() or ".wav"
                fd, tmp_in = tempfile.mkstemp(prefix="_au_", suffix=ext, dir=tmp_dir)
                os.close(fd)
                with open(tmp_in, "wb") as tf:
                    tf.write(vfs.read_bytes(src_ref))
                in_path = tmp_in
            cmd = [
                encoder_obj, "-y", "-hide_banner", "-loglevel", "error",
                "-i", in_path, "-vn", "-c:a", "libvorbis", "-q:a", "5",
                "-f", "ogg", dst_path,
            ]
            cflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", creationflags=cflags)
            if res.returncode != 0:
                raise RuntimeError(f"ffmpeg OGG transcode failed ({res.returncode}): {res.stderr.strip()}")
        finally:
            if tmp_in and os.path.isfile(tmp_in):
                try:
                    os.remove(tmp_in)
                except OSError:
                    pass
        return

    raise RuntimeError(
        "No OGG Vorbis audio encoder found for Android mobile pack export. "
        "Install Python package `soundfile` (recommended) or place `ffmpeg` on PATH."
    )


def import_audio_mobile(vfs, source_dir, stage_game, tmp_dir):
    """
    Import & transcode SE + BGM into stage_game/audio/ for mobile packs:
      - WAV / FLAC -> OGG Vorbis (~160 kbps)
      - Existing OGG / MP3 -> copied verbatim (zero generational loss)
    Returns (ext_map, audio_format, se_cnt, bgm_cnt).
    """
    audio_dst = os.path.join(stage_game, "audio")
    os.makedirs(audio_dst, exist_ok=True)
    se_items, bgm_items, _ = _discover_audio_sources(vfs, source_dir)

    all_jobs = []  # (stem, src_kind, src_ref, src_ext)
    for stem, (src_kind, src_ref), ext in se_items:
        all_jobs.append((stem, src_kind, src_ref, ext))
    for stem_out, (src_kind, src_ref), ext in bgm_items:
        all_jobs.append((stem_out, src_kind, src_ref, ext))

    need_encode = any(ext in (".wav", ".flac") for _, _, _, ext in all_jobs)
    encoder_kind, encoder_obj = _detect_ogg_encoder() if need_encode else (None, None)
    if need_encode and not encoder_kind:
        raise RuntimeError(
            "WAV/FLAC audio detected, but no OGG Vorbis encoder (`soundfile` or `ffmpeg`) is available."
        )
    if need_encode:
        print(f"      [INFO] Audio encoder: {encoder_kind} -> OGG Vorbis (~160 kbps)")

    def _process_one(job):
        stem, src_kind, src_ref, ext = job
        if ext in (".ogg", ".mp3"):
            out_ext = ext
            out_name = f"{stem}{out_ext}"
            dst_path = os.path.join(audio_dst, out_name)
            if src_kind == "disk":
                shutil.copy2(src_ref, dst_path)
            else:
                with open(dst_path, "wb") as bf:
                    bf.write(vfs.read_bytes(src_ref))
            return stem, out_name, out_ext
        out_ext = ".ogg"
        out_name = f"{stem}{out_ext}"
        dst_path = os.path.join(audio_dst, out_name)
        _transcode_to_ogg_file(src_kind, src_ref, vfs, dst_path, encoder_kind, encoder_obj, tmp_dir)
        return stem, out_name, out_ext

    ext_map = {}
    out_exts = set()
    max_w = max(2, min(6, os.cpu_count() or 4))
    with ThreadPoolExecutor(max_workers=max_w) as ex:
        futs = [ex.submit(_process_one, j) for j in all_jobs]
        for f in as_completed(futs):
            stem, out_name, out_ext = f.result()
            ext_map[stem] = out_name
            out_exts.add(out_ext)

    audio_format = "ogg" if (not out_exts or out_exts == {".ogg"}) else "mixed"
    se_cnt = len(se_items)
    bgm_cnt = len(bgm_items)
    print(f"[2/6] Mobile audio ready ({audio_format}): {se_cnt} SE tracks, {bgm_cnt}/10 BGM tracks.")
    if bgm_cnt < 10:
        print("      [NOTE] Some BGM tracks were not found; game will still run cleanly with available tracks.")
    return ext_map, audio_format, se_cnt, bgm_cnt


def _cap_mobile_2x_size(w, h, max_w=1280, max_h=960):
    """Ensure 2x mobile images strictly never exceed 1280x960 (<= 2x native)."""
    if w <= max_w and h <= max_h:
        return w, h
    scale = min(max_w / float(w), max_h / float(h))
    return max(1, int(round(w * scale))), max(1, int(round(h * scale)))


def _save_mobile_thumb(rgb_im, thumb_path):
    """Save a 320x240 lossy WebP thumbnail for Flowchart & Gallery."""
    th = rgb_im.resize((320, 240), Image.Resampling.LANCZOS)
    th.save(thumb_path, "WEBP", quality=80, method=4)


def import_images_mobile(vfs, stage_game, scale_tier="1x", hd_pack=None, use_ai=True):
    """
    Extract & convert all 695 BG/CG/Tachi/Word images for Android mobile packs:
      - scale_tier == '1x': native 640x480, lossy WebP (q=92 RGB, q=90 RGBA)
      - scale_tier == '2x': strictly capped <= 2x (1280x960), using Real-ESRGAN 4x -> LANCZOS 2x
                            when available (or --hd-pack downsampled <=2x, or LANCZOS 2x fallback)
      - Always pre-generates 320x240 lossy WebP thumbnails under images/thumbs/{bg,cg}/*.webp.
    Returns (image_count, thumb_count).
    """
    if scale_tier not in ("1x", "2x"):
        raise ValueError(f"Unsupported mobile scale_tier: {scale_tier!r} (expected '1x' or '2x')")

    img_root = os.path.join(stage_game, "images")
    sub_dirs = {k: os.path.join(img_root, k) for k in ("bg", "cg", "tachi", "word")}
    thumb_dirs = {k: os.path.join(img_root, "thumbs", k) for k in ("bg", "cg")}
    for d in list(sub_dirs.values()) + list(thumb_dirs.values()):
        os.makedirs(d, exist_ok=True)

    # Optional pre-upscaled local HD pack fast-path (re-encoded & strictly capped <=2x for mobile!)
    if scale_tier == "2x" and hd_pack and os.path.isdir(hd_pack):
        hd_ext_prio = {".png": 4, ".webp": 3, ".jpg": 2, ".jpeg": 1}
        hd_by_key = {}
        for cat in ("bg", "cg", "tachi", "word"):
            src_c = os.path.join(hd_pack, cat)
            if not os.path.isdir(src_c):
                continue
            for fn in sorted(os.listdir(src_c)):
                ext = os.path.splitext(fn)[1].lower()
                if ext in hd_ext_prio:
                    stem = os.path.splitext(fn)[0].lower()
                    prio = hd_ext_prio[ext]
                    prev = hd_by_key.get((cat, stem))
                    if prev is None or prio > prev[0]:
                        hd_by_key[(cat, stem)] = (prio, os.path.join(src_c, fn))
        hd_jobs = [
            (cat, stem, spath)
            for (cat, stem), (_, spath) in sorted(hd_by_key.items())
        ]
        if len(hd_jobs) >= 600:
            print(f"[3/6] Repacking {len(hd_jobs)} images from --hd-pack (strictly capped <=2x WebP + 320x240 thumbs)...")

            def _hd_worker(rec):
                cat, stem, spath = rec
                with Image.open(spath) as src_im:
                    is_alpha = (cat == "tachi") or (cat == "word" and stem not in FULL_RGB_WORDS)
                    im = src_im.convert("RGBA" if is_alpha else "RGB")
                    tw, th = _cap_mobile_2x_size(im.width, im.height)
                    if (tw, th) != im.size:
                        im = im.resize((tw, th), Image.Resampling.LANCZOS)
                    out_p = os.path.join(sub_dirs[cat], f"{stem}.webp")
                    im.save(out_p, "WEBP", quality=(90 if is_alpha else 92), method=4)
                    made_thumb = False
                    if cat in thumb_dirs:
                        _save_mobile_thumb(im.convert("RGB"), os.path.join(thumb_dirs[cat], f"{stem}.webp"))
                        made_thumb = True
                    return made_thumb

            done = 0
            thumb_cnt = 0
            total = len(hd_jobs)
            step = max(1, total // 10)
            with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
                for f in as_completed([ex.submit(_hd_worker, j) for j in hd_jobs]):
                    if f.result():
                        thumb_cnt += 1
                    done += 1
                    if done == total or (done % step == 0):
                        print(f"      [3/6] Progress: {done}/{total} ({int(round(done * 100.0 / total))}%)")
            print(f"      [OK] Packed {done} <=2x images + {thumb_cnt} thumbnails.")
            return done, thumb_cnt

    # Collect deduplicated VFS image jobs: (vfs_key, category, stem, is_alpha_split)
    jobs = _collect_vfs_image_jobs(vfs)

    total_jobs = max(1, len(jobs))
    esrgan_exe, esrgan_models = (None, None)
    run_ai_2x = False
    if scale_tier == "2x" and use_ai:
        esrgan_exe, esrgan_models = _find_realesrgan()
        if esrgan_exe:
            run_ai_2x = True
        else:
            print("      [WARN] realesrgan-ncnn-vulkan not found; using high-quality LANCZOS 2x upscale.")

    if not run_ai_2x:
        mode_lbl = "1x Mobile WebP" if scale_tier == "1x" else "2x LANCZOS Mobile WebP"
        print(f"[3/6] Extracting & converting {len(jobs)} images ({mode_lbl} + 320x240 thumbs)...")

        def _cpu_worker(job):
            key, cat, stem, is_alpha = job
            raw = vfs.read_bytes(key)
            with Image.open(io.BytesIO(raw)) as src_im:
                out_path = os.path.join(sub_dirs[cat], f"{stem}.webp")
                if is_alpha:
                    im = split_nscripter_alpha_image(src_im)
                    if scale_tier == "2x":
                        tw, th = _cap_mobile_2x_size(im.width * 2, im.height * 2)
                        im = im.resize((tw, th), Image.Resampling.LANCZOS)
                    im.save(out_path, "WEBP", quality=90, method=4)
                    return False
                else:
                    im = src_im.convert("RGB")
                    if scale_tier == "2x":
                        tw, th = _cap_mobile_2x_size(im.width * 2, im.height * 2)
                        im = im.resize((tw, th), Image.Resampling.LANCZOS)
                    im.save(out_path, "WEBP", quality=92, method=4)
                    if cat in thumb_dirs:
                        _save_mobile_thumb(im, os.path.join(thumb_dirs[cat], f"{stem}.webp"))
                        return True
                    return False

        done = 0
        thumb_cnt = 0
        step_mark = max(1, total_jobs // 10)
        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
            futs = [ex.submit(_cpu_worker, j) for j in jobs]
            for f in as_completed(futs):
                if f.result():
                    thumb_cnt += 1
                done += 1
                if done == total_jobs or (done % step_mark == 0):
                    pct = int(round(done * 100.0 / total_jobs))
                    print(f"      [3/6] Progress: {done}/{total_jobs} ({pct}%)")
        print(f"      [OK] Converted {done} mobile images + {thumb_cnt} 320x240 thumbnails.")
        return done, thumb_cnt

    # 2x AI HD Pipeline: Real-ESRGAN 4x on RGB -> LANCZOS downsample to exact <=2x + clean alpha mask!
    print(f"[3/6] Running Vulkan Real-ESRGAN 4x -> 2x Mobile HD on {len(jobs)} images...")
    tmp_dir = tempfile.mkdtemp(prefix="_tmp_esrgan_mob_", dir=stage_game)
    try:
        in_rgb = os.path.join(tmp_dir, "in_rgb")
        out_rgb = os.path.join(tmp_dir, "out_rgb")
        in_mask = os.path.join(tmp_dir, "in_mask")
        for d in (in_rgb, out_rgb, in_mask):
            os.makedirs(d, exist_ok=True)

        meta = []
        ext_mark = max(1, total_jobs // 5)
        for idx, (key, cat, stem, is_alpha) in enumerate(jobs):
            raw = vfs.read_bytes(key)
            with Image.open(io.BytesIO(raw)) as _im:
                im = _im.convert("RGB")
                tag = f"{idx:04d}_{cat}_{stem}"
                if is_alpha:
                    w, h = im.size
                    half = w // 2
                    im.crop((0, 0, half, h)).save(os.path.join(in_rgb, f"{tag}.png"))
                    im.crop((half, 0, half * 2, h)).convert("L").save(os.path.join(in_mask, f"{tag}.png"))
                    nat_w, nat_h = half, h
                else:
                    im.save(os.path.join(in_rgb, f"{tag}.png"))
                    nat_w, nat_h = im.size
            meta.append((tag, cat, stem, is_alpha, nat_w, nat_h))
            if (idx + 1) == total_jobs or ((idx + 1) % ext_mark == 0):
                pct = int(round((idx + 1) * 15.0 / total_jobs))
                print(f"      [3/6] Progress: {idx + 1}/{total_jobs} ({pct}%)")

        cmd = [esrgan_exe, "-i", in_rgb, "-o", out_rgb, "-n", "realesrgan-x4plus-anime", "-f", "png"]
        if esrgan_models and os.path.isdir(esrgan_models):
            cmd.extend(["-m", esrgan_models])
        log_path = os.path.join(tmp_dir, "esrgan.log")
        cflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        last_pct = 15
        with open(log_path, "wb") as log_f:
            proc = subprocess.Popen(cmd, stdout=log_f, stderr=subprocess.STDOUT, creationflags=cflags)
            while proc.poll() is None:
                done_now = len(os.listdir(out_rgb))
                pct = 15 + int(round(min(done_now, total_jobs) * 65.0 / total_jobs))
                if pct >= last_pct + 3 or (done_now >= total_jobs and pct > last_pct):
                    last_pct = pct
                    print(f"      [3/6] Progress: {min(done_now, total_jobs)}/{total_jobs} ({pct}%)")
                time.sleep(0.5)
            rc = proc.wait()
        if rc != 0:
            err_tail = ""
            try:
                with open(log_path, "r", encoding="utf-8", errors="replace") as lf:
                    err_tail = lf.read()[-400:]
            except OSError:
                pass
            raise RuntimeError(f"Real-ESRGAN failed (exit {rc}): {err_tail}")
        print(f"      [3/6] Progress: {total_jobs}/{total_jobs} (80%)")

        lut_hd = [0 if (255 - i) < 14 else (255 if (255 - i) > 242 else (255 - i)) for i in range(256)]

        def _pack_2x(rec):
            tag, cat, stem, is_alpha, nat_w, nat_h = rec
            tw, th = _cap_mobile_2x_size(nat_w * 2, nat_h * 2)
            with Image.open(os.path.join(out_rgb, f"{tag}.png")) as _rgb_src:
                rgb_im = _rgb_src.convert("RGB")
                if rgb_im.size != (tw, th):
                    rgb_im = rgb_im.resize((tw, th), Image.Resampling.LANCZOS)
            out_path = os.path.join(sub_dirs[cat], f"{stem}.webp")
            if is_alpha:
                with Image.open(os.path.join(in_mask, f"{tag}.png")) as _m_src:
                    m_im = _m_src.convert("L")
                    if m_im.size != (tw, th):
                        m_im = m_im.resize((tw, th), Image.Resampling.LANCZOS)
                    alpha = m_im.point(lut_hd)
                rgba = rgb_im.copy()
                rgba.putalpha(alpha)
                rgba.save(out_path, "WEBP", quality=90, method=4)
                return False
            else:
                rgb_im.save(out_path, "WEBP", quality=92, method=4)
                if cat in thumb_dirs:
                    _save_mobile_thumb(rgb_im, os.path.join(thumb_dirs[cat], f"{stem}.webp"))
                    return True
                return False

        pack_done = 0
        thumb_cnt = 0
        pack_mark = max(1, total_jobs // 4)
        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
            futs = [ex.submit(_pack_2x, rec) for rec in meta]
            for f in as_completed(futs):
                if f.result():
                    thumb_cnt += 1
                pack_done += 1
                if pack_done == total_jobs or (pack_done % pack_mark == 0):
                    pct = 80 + int(round(pack_done * 20.0 / total_jobs))
                    print(f"      [3/6] Progress: {pack_done}/{total_jobs} ({pct}%)")
        print(f"      [OK] 2x AI-downsampled {len(meta)} mobile images + {thumb_cnt} 320x240 thumbnails.")
        return len(meta), thumb_cnt
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def detect_optional_fonts_dir(fonts_dir=None):
    """Locate a game/fonts directory containing optional mobile fonts."""
    candidates = []
    if fonts_dir:
        candidates.append(os.path.abspath(fonts_dir))
        candidates.append(os.path.join(os.path.abspath(fonts_dir), "game", "fonts"))
    candidates.extend([
        os.path.join(ROOT, "game", "fonts"),
        os.path.join(ROOT, "Tsukihime_HD", "game", "fonts"),
        os.path.join(os.path.dirname(ROOT), "game", "fonts"),
        os.path.join(os.path.dirname(ROOT), "Tsukihime_HD", "game", "fonts"),
    ])
    for cand in candidates:
        if cand and os.path.isdir(cand):
            if any(os.path.isfile(os.path.join(cand, fn)) for fn in OPTIONAL_MOBILE_FONTS):
                return os.path.abspath(cand)
    return ""


def list_available_optional_fonts(fonts_dir=None):
    """Return list of optional mobile font filenames found on disk."""
    fdir = detect_optional_fonts_dir(fonts_dir)
    if not fdir:
        return []
    return [fn for fn in OPTIONAL_MOBILE_FONTS if os.path.isfile(os.path.join(fdir, fn))]


def export_mobile_pack(
    source_dir,
    out_zip_path,
    scale_tier="1x",
    include_extra_fonts=False,
    fonts_dir=None,
    hd_pack=None,
    use_ai=True,
):
    """
    Build a portable single-file Android mobile pack (.bghd.zip) strictly conforming to Contract A:
      - Outer ZIP_STORED archive (instant flash extraction on Android)
      - byoa_assets.rpa (RPA-3.0 single-chunk zero-copy RWopsIO) containing:
          images/{bg,cg,tachi,word}/*.webp (1x or <=2x lossy WebP)
          images/thumbs/{bg,cg}/*.webp (320x240 lossy WebP)
          audio/*.ogg (or existing .ogg/.mp3)
          gui/main_menu.webp, gui/title_eclipse_moon.png, gui/title_eclipse_kanji.png
          gui/portraits/{arc,ciel,akiha,hisui,kohaku}_{norm,warm}.png
          fonts/{lxgw_wenkai.ttf,notosans_med.otf} (only if include_extra_fonts=True)
      - Loose sharded story/*.rpy (<= 3,500 lines/shard) & core/{story_variables,image_definitions,byoa_meta}.rpy
      - byoa_manifest.json with exact file sizes, SHA-256 digests, and metadata.
    """
    t_start = time.perf_counter()
    src_dir = os.path.abspath(source_dir)
    out_zip = os.path.abspath(out_zip_path)
    if not os.path.isdir(src_dir):
        raise FileNotFoundError(f"Source directory does not exist: {src_dir}")
    if scale_tier not in ("1x", "2x"):
        raise ValueError(f"Invalid mobile scale tier: {scale_tier!r}")
    out_parent = os.path.dirname(out_zip)
    if out_parent:
        os.makedirs(out_parent, exist_ok=True)

    print("============================================================")
    print("Blue Glass Engine - Android Mobile Pack Exporter (.bghd.zip)")
    print(f"  Source      : {src_dir}")
    print(f"  Output Pack : {out_zip}")
    print(f"  Scale Tier  : {scale_tier} (strictly capped <=2x)")
    print(f"  Extra Fonts : {'Yes' if include_extra_fonts else 'No'}")
    print("============================================================")

    stage_root = tempfile.mkdtemp(prefix="_bghd_mobile_pack_")
    try:
        stage_game = os.path.join(stage_root, "game")
        stage_tmp = os.path.join(stage_root, "tmp")
        os.makedirs(stage_game, exist_ok=True)
        os.makedirs(stage_tmp, exist_ok=True)

        # [1/6] Mount VFS & decode script
        vfs = NScripterVFS(src_dir)
        if not vfs.entries:
            raise RuntimeError(f"No NScripter archives (arc.nsa/arc.sar) or image/ directories found in {src_dir}")
        print(f"[1/6] Mounted VFS ({len(vfs.entries)} files): {', '.join(vfs.mounted_sources)}")

        script_text, enc, lang, script_src = discover_and_decode_script(src_dir)
        print(f"      Script detected: {script_src} | encoding={enc} | language={lang}")

        # [2/6] Audio -> OGG Vorbis (~160 kbps) / preserve compressed OGG/MP3
        audio_ext_map, audio_format, se_cnt, bgm_cnt = import_audio_mobile(vfs, src_dir, stage_game, stage_tmp)

        # [3/6] Images (1x or <=2x lossy WebP) + 320x240 BG/CG thumbnails
        img_cnt, thumb_cnt = import_images_mobile(
            vfs, stage_game, scale_tier=scale_tier, hd_pack=hd_pack or None, use_ai=use_ai
        )

        # [4/6] Image registry + Sharded story scripts (<=3,500 lines/shard)
        generate_image_definitions(stage_game)
        t_ast = transpiler.TsukihimeASTTranspiler(
            out_game_dir=stage_game,
            script_text=script_text,
            edition_lang=lang,
            audio_ext_map=audio_ext_map,
        )
        tr_info = t_ast.transpile_all(max_shard_lines=3200)
        story_files = tr_info["story_files"]

        # [5/6] Derived title art + 10 heroine portraits + core/byoa_meta.rpy + assemble byoa_assets.rpa
        stage_gui = os.path.join(stage_game, "gui")
        os.makedirs(stage_gui, exist_ok=True)
        title_key = _find_title_vfs_key(vfs)
        if title_key:
            with Image.open(io.BytesIO(vfs.read_bytes(title_key))) as title1_pil:
                ui_theme.build_user_derived_title_art(title1_pil, out_gui_dir=stage_gui)
        else:
            print("      [WARN] image/title/title1.jpg not found in archive; title art missing.")

        ui_theme.build_heroine_portrait_assets(game_dir=stage_game)
        _write_byoa_meta(stage_game, script_text)

        # Collect strictly allowed RPA-3.0 asset entries
        rpa_entries = []
        for cat in ("bg", "cg", "tachi", "word"):
            cdir = os.path.join(stage_game, "images", cat)
            if os.path.isdir(cdir):
                for fn in sorted(os.listdir(cdir)):
                    if fn.endswith(".webp"):
                        rpa_entries.append((f"images/{cat}/{fn}", os.path.join(cdir, fn)))
        for cat in ("bg", "cg"):
            tdir = os.path.join(stage_game, "images", "thumbs", cat)
            if os.path.isdir(tdir):
                for fn in sorted(os.listdir(tdir)):
                    if fn.endswith(".webp"):
                        rpa_entries.append((f"images/thumbs/{cat}/{fn}", os.path.join(tdir, fn)))
        audio_dir = os.path.join(stage_game, "audio")
        if os.path.isdir(audio_dir):
            for fn in sorted(os.listdir(audio_dir)):
                if not fn.startswith("ui_") and fn.endswith((".ogg", ".mp3", ".wav", ".flac")):
                    rpa_entries.append((f"audio/{fn}", os.path.join(audio_dir, fn)))
        for rel_gui in ("gui/main_menu.webp", "gui/title_eclipse_moon.png", "gui/title_eclipse_kanji.png"):
            gp = os.path.join(stage_game, rel_gui.replace("/", os.sep))
            if os.path.isfile(gp):
                rpa_entries.append((rel_gui, gp))
        p_dir = os.path.join(stage_gui, "portraits")
        if os.path.isdir(p_dir):
            for fn in sorted(os.listdir(p_dir)):
                if fn.endswith(".png"):
                    rpa_entries.append((f"gui/portraits/{fn}", os.path.join(p_dir, fn)))

        included_fonts = []
        if include_extra_fonts:
            fdir = detect_optional_fonts_dir(fonts_dir)
            if not fdir:
                print("      [WARN] Optional extra fonts requested, but game/fonts/ was not found; skipping fonts.")
            else:
                for fn in OPTIONAL_MOBILE_FONTS:
                    fp = os.path.join(fdir, fn)
                    if os.path.isfile(fp):
                        rpa_entries.append((f"fonts/{fn}", fp))
                        included_fonts.append(fn)
                print(f"      [INFO] Including optional fonts in RPA: {included_fonts}")

        rpa_path = os.path.join(stage_root, "byoa_assets.rpa")
        rpa_cnt = write_rpa3_archive(rpa_path, rpa_entries)
        rpa_mb = os.path.getsize(rpa_path) / (1024 * 1024)
        print(f"[5/6] Built derived title/portraits & packed byoa_assets.rpa ({rpa_cnt} files, {rpa_mb:.2f} MB).")

        # [6/6] Build manifest with exact SHA-256 digests and write atomic ZIP_STORED .bghd.zip
        zip_payload = [("byoa_assets.rpa", rpa_path)]
        for core_fn in ("core/byoa_meta.rpy", "core/image_definitions.rpy", "core/story_variables.rpy"):
            cp = os.path.join(stage_game, core_fn.replace("/", os.sep))
            if not os.path.isfile(cp):
                raise RuntimeError(f"Expected generated script missing: {core_fn}")
            zip_payload.append((core_fn, cp))
        for sfn in sorted(story_files):
            rel_s = f"story/{sfn}"
            sp = os.path.join(stage_game, "story", sfn)
            zip_payload.append((rel_s, sp))

        zip_payload.sort(key=lambda x: x[0])
        files_manifest = {}
        total_uncomp = 0
        for arc_name, disk_path in zip_payload:
            if not _is_valid_mobile_zip_entry(arc_name):
                raise RuntimeError(f"Contract A whitelist violation: {arc_name!r}")
            sz = os.path.getsize(disk_path)
            files_manifest[arc_name] = {
                "size": sz,
                "sha256": _sha256_file(disk_path),
            }
            total_uncomp += sz

        manifest = {
            "format": MOBILE_PACK_FORMAT,
            "schema_version": MOBILE_PACK_SCHEMA_VERSION,
            "min_engine_version": MOBILE_PACK_MIN_ENGINE_VERSION,
            "source_mode": "pc_pack",
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "scale_tier": scale_tier,
            "audio_format": audio_format,
            "source_lang": _normalize_manifest_lang(lang),
            "optional_fonts": included_fonts,
            "has_thumbnails": bool(thumb_cnt > 0),
            "counts": {
                "images": img_cnt,
                "thumbs": thumb_cnt,
                "audio": se_cnt + bgm_cnt,
                "story_shards": len(story_files),
            },
            "total_uncompressed_bytes": total_uncomp,
            "files": files_manifest,
        }
        manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

        tmp_zip = out_zip + ".tmp"
        try:
            with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.writestr("byoa_manifest.json", manifest_bytes)
                for arc_name, disk_path in zip_payload:
                    zf.write(disk_path, arc_name)
            os.replace(tmp_zip, out_zip)
        finally:
            if os.path.exists(tmp_zip):
                try:
                    os.remove(tmp_zip)
                except OSError:
                    pass

        elapsed = time.perf_counter() - t_start
        zip_mb = os.path.getsize(out_zip) / (1024 * 1024)
        print(f"[6/6] Exported Android mobile pack: {out_zip} ({zip_mb:.2f} MB) in {elapsed:.1f}s.")
        print("\n============================================================")
        print("ANDROID MOBILE PACK EXPORT COMPLETE!")
        print(f"  Pack File : {out_zip} ({zip_mb:.2f} MB)")
        print(f"  Tier/Audio: {scale_tier} / {audio_format} | Thumbs: {thumb_cnt} | Shards: {len(story_files)}")
        print("============================================================")
        return {
            "pack_path": out_zip,
            "size_bytes": os.path.getsize(out_zip),
            "manifest": manifest,
            "elapsed_sec": elapsed,
            "rpa_entries": rpa_cnt,
        }
    finally:
        shutil.rmtree(stage_root, ignore_errors=True)


def clean_stale_desktop_bytecode(target_game):
    """Clear stale compiled Ren'Py bytecode for regenerated BYOA scripts & caches."""
    for base in ("story_variables", "image_definitions", "byoa_meta"):
        for ext in (".rpyc", ".rpymc"):
            stale_p = os.path.join(target_game, "core", base + ext)
            if os.path.isfile(stale_p):
                try:
                    os.remove(stale_p)
                except OSError:
                    pass
    cache_dir = os.path.join(target_game, "cache")
    if os.path.isdir(cache_dir):
        for fn in os.listdir(cache_dir):
            if fn.lower().endswith(".rpyb"):
                try:
                    os.remove(os.path.join(cache_dir, fn))
                except OSError:
                    pass


def main():
    ap = argparse.ArgumentParser(
        description="Blue Glass Engine - Local BYOA Importer & Android Mobile Pack Exporter."
    )
    ap.add_argument("--source", required=True, help="Path to user's original Tsukihime (2000) directory")
    ap.add_argument("--target", default=os.path.join(ROOT, "Tsukihime_HD"), help="Target Ren'Py project directory (desktop mode)")
    ap.add_argument("--quality", choices=("fast", "hd"), default="fast", help="Desktop mode: fast = CPU WebP (~10s), hd = Vulkan Real-ESRGAN 4x")
    ap.add_argument("--hd-pack", default="", help="Optional path to an existing local upscaled images/ folder")
    ap.add_argument("--export-mobile", default="", help="Export Android single-file mobile pack (.bghd.zip) to this path instead of desktop import")
    ap.add_argument("--scale", choices=("1x", "2x"), default="1x", help="Mobile pack image scale tier (1x=640x480, 2x=1280x960 max)")
    ap.add_argument("--include-extra-fonts", action="store_true", help="Include optional Kai & Sans CJK fonts in Android mobile pack")
    ap.add_argument("--fonts-dir", default="", help="Optional directory containing game/fonts for --include-extra-fonts")
    ap.add_argument("--no-ai", action="store_true", help="In --export-mobile --scale 2x, skip Real-ESRGAN and use LANCZOS 2x")
    args = ap.parse_args()

    src_dir = os.path.abspath(args.source)
    if not os.path.isdir(src_dir):
        print(f"[ERROR] Source directory does not exist: {src_dir}")
        sys.exit(1)

    if args.export_mobile:
        export_mobile_pack(
            source_dir=src_dir,
            out_zip_path=args.export_mobile,
            scale_tier=args.scale,
            include_extra_fonts=bool(args.include_extra_fonts),
            fonts_dir=args.fonts_dir or args.target or None,
            hd_pack=args.hd_pack or None,
            use_ai=not bool(args.no_ai),
        )
        return

    target_proj = os.path.abspath(args.target)
    target_game = os.path.join(target_proj, "game")

    if not (
        os.path.isdir(os.path.join(target_game, "ui"))
        and os.path.isdir(os.path.join(target_game, "core"))
    ):
        print(
            f"[ERROR] Target directory does not contain the open-source engine core "
            f"(expected game/ui and game/core under: {target_proj})"
        )
        sys.exit(2)

    print("============================================================")
    print("Blue Glass Engine - BYOA Local Asset Importer")
    print(f"  Source : {src_dir}")
    print(f"  Target : {target_proj}")
    print(f"  Quality: {args.quality}")
    print("============================================================")

    # 1. Mount NScripter VFS & decode multi-edition script
    vfs = NScripterVFS(src_dir)
    if not vfs.entries:
        print(f"[ERROR] No NScripter archives (arc.nsa/arc.sar) or image/ directories found in {src_dir}")
        sys.exit(1)
    print(f"[1/6] Mounted VFS ({len(vfs.entries)} files): {', '.join(vfs.mounted_sources)}")

    script_text, enc, lang, script_src = discover_and_decode_script(src_dir)
    print(f"      Script detected: {script_src} | encoding={enc} | language={lang}")

    # 2. Import Audio (SE + multi-format BGM)
    audio_ext_map = import_audio(vfs, src_dir, target_game)

    # 3. Extract & convert images (Fast CPU or HD Vulkan)
    import_images(vfs, target_game, quality=args.quality, hd_pack=args.hd_pack or None)

    # 4. Generate dynamic image registry
    generate_image_definitions(target_game)

    # 5. Synthesize user-derived title moon/kanji & heroine portraits
    synthesize_user_derived_gui(vfs, target_game, script_text=script_text)

    # 6. Transpile NScripter script -> Ren'Py NVL story modules & clear stale bytecode caches
    print("[6/6] Transpiling script to Ren'Py 8 NVL modules...")
    t = transpiler.TsukihimeASTTranspiler(
        out_game_dir=target_game,
        script_text=script_text,
        edition_lang=lang,
        audio_ext_map=audio_ext_map,
    )
    t.transpile_all()

    # Clear stale compiled bytecode for regenerated core scripts & Ren'Py cache so re-imports never clash
    clean_stale_desktop_bytecode(target_game)

    print("\n============================================================")
    print("BYOA IMPORT COMPLETE! Launch the game to start playing.")
    print("============================================================")


if __name__ == "__main__":
    main()
