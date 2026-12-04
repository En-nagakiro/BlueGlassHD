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
import time
import struct
import shutil
import tempfile
import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from PIL import Image

if getattr(sys, "frozen", False):
    ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(ROOT, "scripts"))

import build_ui_theme as ui_theme
import transpile_tsukihime as transpiler

FULL_RGB_WORDS = {
    "ed_01", "ed_02", "ed_03", "ed_04", "ed_05", "ed_06", "ed_07", "ed_08",
    "ed_09", "ed_10", "ed_11", "ed_12", "ed_13", "ed_14", "ed_15", "ed_16",
    "ed_17", "end", "fin", "sinomoon", "type_moon",
}


def _decompress_lzss(data, ulen):
    """Standard NScripter LZSS decompression (comp_type == 2)."""
    ring = bytearray(256)
    rpos = 239
    out = bytearray()
    bit_idx = 0
    total_bits = len(data) * 8

    def get_bits(n):
        nonlocal bit_idx
        val = 0
        for _ in range(n):
            if bit_idx >= total_bits:
                return val
            byte = data[bit_idx >> 3]
            bit = (byte >> (7 - (bit_idx & 7))) & 1
            val = (val << 1) | bit
            bit_idx += 1
        return val

    while len(out) < ulen and bit_idx < total_bits:
        flag = get_bits(1)
        if flag:
            c = get_bits(8)
            out.append(c)
            ring[rpos] = c
            rpos = (rpos + 1) & 0xFF
        else:
            pos = get_bits(8)
            length = get_bits(4) + 2
            for k in range(length):
                if len(out) >= ulen:
                    break
                c = ring[(pos + k) & 0xFF]
                out.append(c)
                ring[rpos] = c
                rpos = (rpos + 1) & 0xFF
    return bytes(out)


def _decompress_spb(data):
    """Standard NScripter SPB 24-bit BMP decompression (comp_type == 1)."""
    if len(data) < 4:
        raise ValueError("Invalid SPB stream: header shorter than 4 bytes")
    width, height = struct.unpack(">HH", data[:4])
    if width == 0 or height == 0:
        raise ValueError(f"Invalid SPB image dimensions: {width}x{height}")

    width_pad = (4 - (width * 3) % 4) % 4
    row_stride = width * 3 + width_pad
    img_size = row_stride * height
    total_size = 54 + img_size

    out = bytearray(total_size)
    out[0:14] = struct.pack("<2sIHHI", b"BM", total_size, 0, 0, 54)
    out[14:54] = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0, img_size, 0, 0, 0, 0)

    pos = 4
    data_len = len(data)
    bit_buf = 0
    bit_cnt = 0

    def get_bits(n):
        nonlocal pos, bit_buf, bit_cnt
        while bit_cnt < n:
            bit_buf = (bit_buf << 8) | (data[pos] if pos < data_len else 0)
            pos += 1
            bit_cnt += 8
        bit_cnt -= n
        val = bit_buf >> bit_cnt
        bit_buf &= (1 << bit_cnt) - 1
        return val

    npix = width * height
    for plane in range(3):
        c = get_bits(8)
        decomp = bytearray(npix + 4)
        decomp[0] = c
        count = 1
        # Original NScripter SPB encoder emits at least one 4-sample block per plane (do...while)
        while True:
            n = get_bits(3)
            if n == 0:
                decomp[count] = c
                decomp[count + 1] = c
                decomp[count + 2] = c
                decomp[count + 3] = c
                count += 4
            else:
                m = (get_bits(1) + 1) if n == 7 else (n + 2)
                for _ in range(4):
                    if m == 8:
                        c = get_bits(8)
                    else:
                        k = get_bits(m)
                        if k & 1:
                            c = (c + (k >> 1) + 1) & 0xFF
                        else:
                            c = (c - (k >> 1)) & 0xFF
                    decomp[count] = c
                    count += 1
            if count >= npix:
                break

        p_idx = 0
        for y in range(height):
            bmp_row_off = 54 + (height - 1 - y) * row_stride + plane
            if (y & 1) == 0:
                for x in range(width):
                    out[bmp_row_off + x * 3] = decomp[p_idx]
                    p_idx += 1
            else:
                for x in range(width - 1, -1, -1):
                    out[bmp_row_off + x * 3] = decomp[p_idx]
                    p_idx += 1

    return bytes(out)


class NScripterVFS:
    """Case-insensitive Virtual File System mounting arc.sar, arc*.nsa, and loose folders."""

    def __init__(self, source_dir):
        self.source_dir = os.path.abspath(source_dir)
        # norm_path -> ("disk", full_path) | ("nsa", archive_path, abs_off, clen, ulen, ctype)
        self.entries = {}
        self.mounted_sources = []
        self._mount_all()

    @staticmethod
    def _norm(p):
        return p.replace("\\", "/").lstrip("./").lower()

    def _mount_sar(self, path):
        with open(path, "rb") as f:
            cnt, data_off = struct.unpack(">HI", f.read(6))
            for _ in range(cnt):
                nb = bytearray()
                while True:
                    b = f.read(1)
                    if not b or b == b"\x00":
                        break
                    nb.extend(b)
                name = self._norm(nb.decode("cp932", errors="replace"))
                off, length = struct.unpack(">II", f.read(8))
                self.entries[name] = ("nsa", path, data_off + off, length, length, 0)
        self.mounted_sources.append(f"{os.path.basename(path)} ({cnt} files)")

    def _mount_nsa(self, path):
        with open(path, "rb") as f:
            cnt, data_off = struct.unpack(">HI", f.read(6))
            for _ in range(cnt):
                nb = bytearray()
                while True:
                    b = f.read(1)
                    if not b or b == b"\x00":
                        break
                    nb.extend(b)
                name = self._norm(nb.decode("cp932", errors="replace"))
                ctype = struct.unpack(">B", f.read(1))[0]
                off, clen, ulen = struct.unpack(">III", f.read(12))
                self.entries[name] = ("nsa", path, data_off + off, clen, ulen, ctype)
        self.mounted_sources.append(f"{os.path.basename(path)} ({cnt} files)")

    def _mount_all(self):
        # 1. SAR archive (lowest priority)
        for fn in os.listdir(self.source_dir):
            if fn.lower() == "arc.sar":
                self._mount_sar(os.path.join(self.source_dir, fn))

        # 2. arc.nsa, then arc1.nsa .. arc9.nsa (ascending override order)
        nsa_files = []
        for fn in os.listdir(self.source_dir):
            low = fn.lower()
            if low == "arc.nsa":
                nsa_files.append((0, os.path.join(self.source_dir, fn)))
            else:
                m = re.match(r"^arc(\d+)\.nsa$", low)
                if m:
                    nsa_files.append((int(m.group(1)), os.path.join(self.source_dir, fn)))
        for _, apath in sorted(nsa_files):
            self._mount_nsa(apath)

        # 3. Loose files under image/, wave/, se/, sound/ (highest priority)
        loose_cnt = 0
        for sub in ("image", "wave", "se", "sound"):
            sub_dir = None
            for d in os.listdir(self.source_dir):
                if d.lower() == sub and os.path.isdir(os.path.join(self.source_dir, d)):
                    sub_dir = os.path.join(self.source_dir, d)
                    break
            if not sub_dir:
                continue
            for root_d, _, fnames in os.walk(sub_dir):
                for fn in fnames:
                    full = os.path.join(root_d, fn)
                    rel = os.path.relpath(full, self.source_dir)
                    self.entries[self._norm(rel)] = ("disk", full)
                    loose_cnt += 1
        if loose_cnt:
            self.mounted_sources.append(f"loose directories ({loose_cnt} files)")

    def list_prefix(self, prefix):
        p = self._norm(prefix)
        return sorted(k for k in self.entries.keys() if k.startswith(p))

    def exists(self, rel_path):
        return self._norm(rel_path) in self.entries

    def read_bytes(self, rel_path):
        rec = self.entries[self._norm(rel_path)]
        if rec[0] == "disk":
            with open(rec[1], "rb") as f:
                return f.read()
        _, apath, abs_off, clen, ulen, ctype = rec
        with open(apath, "rb") as f:
            f.seek(abs_off)
            raw = f.read(clen)
        if ctype == 0:
            return raw
        if ctype == 1:
            return _decompress_spb(raw)
        if ctype == 2:
            return _decompress_lzss(raw, ulen)
        raise ValueError(f"Unsupported NSA compression type {ctype} for {rel_path}")


def discover_and_decode_script(source_dir):
    """Locate 0.txt / 00..99.txt / nscript.dat and decode automatically."""
    files = {fn.lower(): os.path.join(source_dir, fn) for fn in os.listdir(source_dir) if os.path.isfile(os.path.join(source_dir, fn))}

    # 1. Plain single 0.txt or split 00.txt..99.txt
    numbered = []
    for low, full in files.items():
        if re.match(r"^\d+\.txt$", low):
            numbered.append((int(low[:-4]), low, full))
    if numbered:
        numbered.sort()
        raw_buf = bytearray()
        names = []
        for _, low, full in numbered:
            raw_buf.extend(open(full, "rb").read())
            raw_buf.extend(b"\n")
            names.append(low)
        txt, enc, lang = transpiler.decode_nscripter_bytes(bytes(raw_buf), is_encrypted=False)
        return txt, enc, lang, "+".join(names)

    # 2. Encrypted nscript.dat (^ 0x84)
    if "nscript.dat" in files:
        raw = open(files["nscript.dat"], "rb").read()
        txt, enc, lang = transpiler.decode_nscripter_bytes(raw, is_encrypted=True)
        return txt, enc, lang, "nscript.dat (^0x84)"

    raise FileNotFoundError(
        f"No NScripter script (0.txt / 00.txt / nscript.dat) found in: {source_dir}"
    )


def split_nscripter_alpha_image(im_rgb):
    """
    Split an NScripter ':a;' double-width side-by-side image (left=RGB, right=inverted alpha mask)
    into a clean RGBA PIL Image with JPEG edge cleanup.
    """
    arr = np.array(im_rgb.convert("RGB"), dtype=np.uint8)
    h, w, _ = arr.shape
    half = w // 2
    rgb = arr[:, :half, :]
    mask_rgb = arr[:, half : half * 2, :]
    # Inverted grayscale alpha: white (255) = transparent, black (0) = opaque
    gray = (0.299 * mask_rgb[:, :, 0] + 0.587 * mask_rgb[:, :, 1] + 0.114 * mask_rgb[:, :, 2])
    alpha = np.clip(255.0 - gray, 0.0, 255.0)
    # Snap JPEG mosquito noise near pure 0 / pure 255
    alpha = np.where(alpha < 12.0, 0.0, np.where(alpha > 243.0, 255.0, alpha)).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    return Image.fromarray(rgba, mode="RGBA")


def import_audio(vfs, source_dir, target_game):
    """
    Import original SE (from VFS wave/*, se/*, sound/*) and multi-format BGM (WAV/FLAC/OGG/MP3)
    with automatic CD-DA track02..11 offset detection and stale-extension cleanup.
    Returns audio_ext_map: {"01": "01.wav", "se_01": "se_01.wav", ...}
    """
    audio_dst = os.path.join(target_game, "audio")
    os.makedirs(audio_dst, exist_ok=True)
    ext_map = {}
    ext_prio = {".wav": 4, ".flac": 3, ".ogg": 2, ".mp3": 1}
    bgm_stem_re = re.compile(r"^(?:track|bgm|cd|m)?[_-]?0*(\d{1,2})$")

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

    # 1. Extract SE from VFS (wave/*, se/*, and non-BGM files under sound/*)
    se_candidates = {}  # stem -> (prio, key, bname, ext)
    for key in vfs.list_prefix("wave/") + vfs.list_prefix("se/") + vfs.list_prefix("sound/"):
        ext = os.path.splitext(key)[1].lower()
        if ext not in ext_prio:
            continue
        bname = os.path.basename(key).lower()
        stem = os.path.splitext(bname)[0]
        if key.startswith("sound/"):
            mb = bgm_stem_re.match(stem)
            if mb and 1 <= int(mb.group(1)) <= 12:
                continue
        prio = ext_prio[ext]
        if stem not in se_candidates or prio >= se_candidates[stem][0]:
            se_candidates[stem] = (prio, key, bname, ext)

    se_cnt = 0
    for stem, (_, key, bname, ext) in sorted(se_candidates.items()):
        _clean_stale_audio(stem, ext)
        dst = os.path.join(audio_dst, bname)
        with open(dst, "wb") as f:
            f.write(vfs.read_bytes(key))
        ext_map[stem] = bname
        se_cnt += 1

    # 2. Discover BGM tracks across VFS (bgm/, cd/, music/, audio/, sound/) and loose folders (incl. subdirs)
    bgm_candidates = {}  # track_int -> (priority, is_disk, source_ref, ext)
    for v_pref in ("bgm/", "cd/", "music/", "audio/", "sound/"):
        for key in vfs.list_prefix(v_pref):
            ext = os.path.splitext(key)[1].lower()
            if ext not in ext_prio:
                continue
            stem = os.path.splitext(os.path.basename(key))[0].lower()
            m = bgm_stem_re.match(stem)
            if not m:
                continue
            num = int(m.group(1))
            if 1 <= num <= 12:
                rank = (ext_prio[ext], 0)
                if num not in bgm_candidates or rank > bgm_candidates[num][:2]:
                    bgm_candidates[num] = (rank[0], rank[1], ("vfs", key), ext)

    # Loose files in root and bgm/cd/music/audio/sound (including nested subdirectories) outrank archives
    loose_bgm_files = []
    for fn in os.listdir(source_dir):
        full = os.path.join(source_dir, fn)
        if os.path.isfile(full):
            loose_bgm_files.append(full)
        elif fn.lower() in ("bgm", "cd", "music", "audio", "sound") and os.path.isdir(full):
            for r_dir, _, fnames in os.walk(full):
                for sub_fn in fnames:
                    loose_bgm_files.append(os.path.join(r_dir, sub_fn))

    for full in loose_bgm_files:
        fn = os.path.basename(full)
        ext = os.path.splitext(fn)[1].lower()
        if ext not in ext_prio:
            continue
        stem = os.path.splitext(fn)[0].lower()
        m = bgm_stem_re.match(stem)
        if not m:
            continue
        num = int(m.group(1))
        if 1 <= num <= 12:
            rank = (ext_prio[ext], 1)
            if num not in bgm_candidates or rank > bgm_candidates[num][:2]:
                bgm_candidates[num] = (rank[0], rank[1], ("disk", full), ext)

    # Detect CD-DA Track 1 data-track offset (track02..11 without track01!)
    cd_offset = 0
    if 1 not in bgm_candidates and 2 in bgm_candidates and 11 in bgm_candidates:
        cd_offset = -1
        print("      [INFO] Detected CD-DA track02..11 offset; remapping to 01..10.")

    bgm_cnt = 0
    for raw_num, (_, _, (src_kind, src_ref), ext) in sorted(bgm_candidates.items()):
        mapped = raw_num + cd_offset
        if 1 <= mapped <= 10:
            stem_out = f"{mapped:02d}"
            _clean_stale_audio(stem_out, ext)
            dst_name = f"{stem_out}{ext}"
            dst_path = os.path.join(audio_dst, dst_name)
            if src_kind == "disk":
                shutil.copy2(src_ref, dst_path)
            else:
                with open(dst_path, "wb") as bf:
                    bf.write(vfs.read_bytes(src_ref))
            ext_map[stem_out] = dst_name
            bgm_cnt += 1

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

    # Collect VFS image jobs: (vfs_key, category, stem, is_alpha_split)
    jobs = []
    cat_map = [
        ("image/bg/",    "bg",    False),
        ("image/event/", "cg",    False),
        ("image/tachi/", "tachi", True),
        ("image/word/",  "word",  None),  # Determined per-file via FULL_RGB_WORDS
    ]
    for prefix, cat, alpha_mode in cat_map:
        for key in vfs.list_prefix(prefix):
            ext = os.path.splitext(key)[1].lower()
            if ext not in (".jpg", ".jpeg", ".png", ".bmp"):
                continue
            stem = os.path.splitext(os.path.basename(key))[0].lower()
            if cat == "word":
                is_alpha = stem not in FULL_RGB_WORDS
            else:
                is_alpha = bool(alpha_mode)
            jobs.append((key, cat, stem, is_alpha))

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
    core_dir = os.path.join(target_game, "core")
    os.makedirs(core_dir, exist_ok=True)
    out_path = os.path.join(core_dir, "image_definitions.rpy")

    def list_stems(sub):
        d = os.path.join(target_game, "images", sub)
        if not os.path.isdir(d):
            return []
        return sorted(os.path.splitext(f)[0] for f in os.listdir(d) if f.endswith(".webp"))

    bgs = list_stems("bg")
    cgs = list_stems("cg")
    words = list_stems("word")
    tachis = list_stems("tachi")

    lines = [
        "## ==============================================================================",
        "## Auto-generated BYOA Image Registry (core/image_definitions.rpy)",
        "## ==============================================================================",
        "",
        'image black = Solid("#000000")',
        'image white = Solid("#ffffff")',
        'image red = Solid("#880000")',
        'image blue_flash = Solid("#0000ff")',
        "",
        "## Backgrounds",
    ]
    lines.extend(f'image bg {b} = "images/bg/{b}.webp"' for b in bgs)
    lines.append("\n## Event CGs")
    lines.extend(f'image cg {c} = "images/cg/{c}.webp"' for c in cgs)
    lines.append("\n## Word Cards & Ending Credits")
    lines.extend(f'image word {w} = "images/word/{w}.webp"' for w in words)

    lines.append("\ninit -5 python:")
    lines.append("    TACHI_FILES = {")
    lines.extend(f'        "{t}": "images/tachi/{t}.webp",' for t in tachis)
    lines.append("    }")
    lines.append("    BG_FILES = {")
    lines.extend(f'        "{b}": "images/bg/{b}.webp",' for b in bgs)
    lines.append("    }")
    lines.append("    CG_FILES = {")
    lines.extend(f'        "{c}": "images/cg/{c}.webp",' for c in cgs)
    lines.append("    }")
    lines.append("    WORD_FILES = {")
    lines.extend(f'        "{w}": "images/word/{w}.webp",' for w in words)
    lines.append("    }")
    lines.append("    FULL_RGB_WORDS = " + repr(sorted(FULL_RGB_WORDS)))

    with open(out_path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(lines) + "\n")
    print(f"[4/6] Generated image registry: bg={len(bgs)}, cg={len(cgs)}, tachi={len(tachis)}, word={len(words)}.")


def _extract_splash_quote(script_text):
    """Dynamically extract the closing moon epigraph from the user's own *openning block."""
    if not script_text:
        return ""
    in_opening = False
    lines = []
    cmd_re = re.compile(
        r"^(?:bg|bgm|mp3|mp3loop|play|playstop|stop|wait|delay|br|cl|ld|lsp|csp|msp|"
        r"mov|add|sub|inc|dec|goto|gosub|return|wave|waveloop|wavestop|resettimer|"
        r"setwindow|setcursor|windoweffect|autoclick|click|textoff|texton|print|"
        r"monocro|quakex|quakey|quake|caption|setkinsoku|kinsoku|effect|!)",
        re.IGNORECASE,
    )
    for raw in script_text.splitlines():
        s = raw.strip()
        if s.startswith("*"):
            lbl = s[1:].split(";")[0].strip().split()[0].replace("*", "").lower() if s[1:].strip() else ""
            if in_opening:
                break
            if lbl in ("openning", "opening"):
                in_opening = True
            continue
        if not in_opening or not s or s.startswith(";"):
            continue
        if cmd_re.match(s):
            continue
        t = re.sub(r"![wd]\d+|!s(?:\d+|d)", "", s, flags=re.IGNORECASE)
        t = re.sub(r"#[0-9a-fA-F]{6}", "", t)
        t = t.replace("`", "").rstrip("\\@").strip()
        t = re.sub(r"[ \t]+", " ", t).strip()
        if t:
            lines.append(t)
    if not lines:
        return ""
    quote = lines[-1]
    if len(lines) >= 2:
        prev = lines[-2]
        is_latin = all(ord(c) < 128 for c in (prev + quote))
        max_len = 76 if is_latin else 44
        if prev and prev[-1] not in ("。", ".", "！", "!", "？", "?") and len(prev) + len(quote) <= max_len:
            sep = " " if is_latin else ("，" if prev[-1] not in ("，", ",", "、", "—", "―", "…") else "")
            quote = prev + sep + quote
    if not any("\u3040" <= c <= "\u30ff" for c in quote if c != "ー"):
        quote = re.sub(r"ー{2,}", "——", quote)
    # Escape Ren'Py text tags so ui/splash.rpy Text() interpolation is always safe
    return quote.replace("{", "{{").replace("}", "}}").replace("[", "[[")


def synthesize_user_derived_gui(vfs, target_game, script_text=None):
    """Build user-derived title moon/kanji & 10 heroine portraits locally from imported assets."""
    gui_dir = os.path.join(target_game, "gui")
    os.makedirs(gui_dir, exist_ok=True)

    # 1. Extract original title1.jpg from VFS and synthesize both Default & Eclipse moon/kanji
    title_key = None
    for cand in ("image/title/title1.jpg", "image/title/title1.png", "image/title/title1.bmp"):
        if vfs.exists(cand):
            title_key = cand
            break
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
    splash_quote = _extract_splash_quote(script_text)
    splash_sub = "Blue Blue Glass Moon, Under The Crimson Air." if splash_quote else ""
    meta_path = os.path.join(target_game, "core", "byoa_meta.rpy")
    os.makedirs(os.path.dirname(meta_path), exist_ok=True)
    with open(meta_path, "w", encoding="utf-8", newline="\n") as mf:
        mf.write(
            "## Locally generated BYOA splash metadata (excluded from Git via .gitignore)\n"
            "init 1 python:\n"
            f"    BYOA_SPLASH_QUOTE = {splash_quote!r}\n"
            f"    BYOA_SPLASH_SUB = {splash_sub!r}\n"
        )
    print("[5/6] Built locally derived title art, heroine portraits & splash metadata.")


def main():
    ap = argparse.ArgumentParser(
        description="Blue Glass Engine - Local BYOA Importer for legally owned Tsukihime (2000) copies."
    )
    ap.add_argument("--source", required=True, help="Path to user's original Tsukihime (2000) directory")
    ap.add_argument("--target", default=os.path.join(ROOT, "Tsukihime_HD"), help="Target Ren'Py project directory")
    ap.add_argument("--quality", choices=("fast", "hd"), default="fast", help="fast = CPU WebP (~10s), hd = Vulkan Real-ESRGAN 4x")
    ap.add_argument("--hd-pack", default="", help="Optional path to an existing local upscaled images/ folder")
    args = ap.parse_args()

    src_dir = os.path.abspath(args.source)
    target_proj = os.path.abspath(args.target)
    target_game = os.path.join(target_proj, "game")

    if not os.path.isdir(src_dir):
        print(f"[ERROR] Source directory does not exist: {src_dir}")
        sys.exit(1)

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

    # 6. Transpile NScripter script -> Ren'Py NVL story modules
    print("[6/6] Transpiling script to Ren'Py 8 NVL modules...")
    t = transpiler.TsukihimeASTTranspiler(
        out_game_dir=target_game,
        script_text=script_text,
        edition_lang=lang,
        audio_ext_map=audio_ext_map,
    )
    t.transpile_all()

    print("\n============================================================")
    print("BYOA IMPORT COMPLETE! Launch the game to start playing.")
    print("============================================================")


if __name__ == "__main__":
    main()
