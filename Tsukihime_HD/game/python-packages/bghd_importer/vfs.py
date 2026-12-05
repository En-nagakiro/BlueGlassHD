# -*- coding: utf-8 -*-
"""
Pure-stdlib NScripter Virtual File System (disk + raw ZIP) & decompressors.
===========================================================================
Supports:
  - arc.sar, arc.nsa, arc1..9.nsa (raw + SPB + LZSS), and loose image/wave/se/sound
  - Direct raw Tsukihime .zip scanning with nested folder detection (depth 0..4),
    non-UTF-8 Windows GBK/Shift-JIS/Big5 filename rescue (retaining original ZipInfo),
    ZIP_STORED zero-copy NSA/SAR reading, and streaming temp extraction for ZIP_DEFLATED
    archives with immediate cleanup before BGM streaming.
  - Zero __file__ filesystem assumptions (safe under Android RenpyImporter).
"""

import os
import re
import shutil
import stat
import struct
import zipfile

_STREAM_CHUNK = 256 * 1024
_NUMBERED_SCRIPT_RE = re.compile(r"^\d+\.txt$")
_ARC_NSA_NUM_RE = re.compile(r"^arc(\d+)\.nsa$")
_AUDIO_EXTS = frozenset((".wav", ".flac", ".ogg", ".mp3"))
_IMAGE_EXTS = frozenset((".jpg", ".jpeg", ".png", ".bmp"))
_GAME_IMAGE_PREFIXES = ("image/bg/", "image/event/", "image/tachi/", "image/word/")
_LOOSE_VFS_SUBDIRS = ("image/", "wave/", "se/", "sound/")
_LOOSE_AUDIO_SUBDIRS = ("bgm/", "cd/", "music/", "audio/", "sound/")


def decompress_lzss(data, ulen):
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


def decompress_spb(data):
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


def norm_vfs_path(path_str):
    p = path_str.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/").lower()


def decode_zip_entry_name(info):
    """
    Decode a ZipInfo filename resiliently when Windows Explorer / legacy zip tools
    omit UTF-8 flag bit 11 (reversing Python's cp437 decode back to utf-8/gb18030/cp932/big5).
    NOTE: Always retain the original ZipInfo object for zf.open(info)!
    """
    name = info.filename
    if not (info.flag_bits & 0x800):
        try:
            raw = name.encode("cp437")
        except UnicodeEncodeError:
            raw = None
        if raw is not None:
            for enc in ("utf-8", "gb18030", "cp932", "big5"):
                try:
                    name = raw.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
    return name.replace("\\", "/")


def is_zip_symlink_or_special(info):
    """Return True if a ZipInfo carries a POSIX symlink or special device mode."""
    mode = (info.external_attr >> 16) & 0o170000
    if mode == 0:
        return False
    if stat.S_ISLNK(mode):
        return True
    if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
        return True
    return False


def _parse_sar_from_fileobj(fp, base_offset):
    """Parse SAR directory table from a seekable binary stream starting at base_offset."""
    fp.seek(base_offset)
    hdr = fp.read(6)
    if len(hdr) < 6:
        raise ValueError("Truncated SAR header")
    cnt, data_off = struct.unpack(">HI", hdr)
    items = []
    for _ in range(cnt):
        nb = bytearray()
        while True:
            b = fp.read(1)
            if not b or b == b"\x00":
                break
            nb.extend(b)
        name = norm_vfs_path(nb.decode("cp932", errors="replace"))
        meta = fp.read(8)
        if len(meta) < 8:
            raise ValueError("Truncated SAR index entry")
        off, length = struct.unpack(">II", meta)
        items.append((name, base_offset + data_off + off, length, length, 0))
    return cnt, items


def _parse_nsa_from_fileobj(fp, base_offset):
    """Parse NSA directory table from a seekable binary stream starting at base_offset."""
    fp.seek(base_offset)
    hdr = fp.read(6)
    if len(hdr) < 6:
        raise ValueError("Truncated NSA header")
    cnt, data_off = struct.unpack(">HI", hdr)
    items = []
    for _ in range(cnt):
        nb = bytearray()
        while True:
            b = fp.read(1)
            if not b or b == b"\x00":
                break
            nb.extend(b)
        name = norm_vfs_path(nb.decode("cp932", errors="replace"))
        meta = fp.read(13)
        if len(meta) < 13:
            raise ValueError("Truncated NSA index entry")
        ctype, off, clen, ulen = struct.unpack(">BIII", meta)
        items.append((name, base_offset + data_off + off, clen, ulen, ctype))
    return cnt, items


class NScripterVFS:
    """Case-insensitive Virtual File System mounting arc.sar, arc*.nsa, and loose folders on disk."""

    def __init__(self, source_dir, spb_decoder=None):
        self.source_dir = os.path.abspath(source_dir)
        self.spb_decoder = spb_decoder
        # norm_path -> ("disk", full_path) | ("nsa", archive_path, abs_off, clen, ulen, ctype)
        self.entries = {}
        self.mounted_sources = []
        self._mount_all()

    @staticmethod
    def _norm(p):
        return norm_vfs_path(p)

    def _mount_sar(self, path):
        with open(path, "rb") as f:
            cnt, items = _parse_sar_from_fileobj(f, 0)
        for name, abs_off, clen, ulen, ctype in items:
            self.entries[name] = ("nsa", path, abs_off, clen, ulen, ctype)
        self.mounted_sources.append(f"{os.path.basename(path)} ({cnt} files)")

    def _mount_nsa(self, path):
        with open(path, "rb") as f:
            cnt, items = _parse_nsa_from_fileobj(f, 0)
        for name, abs_off, clen, ulen, ctype in items:
            self.entries[name] = ("nsa", path, abs_off, clen, ulen, ctype)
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
                m = _ARC_NSA_NUM_RE.match(low)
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

    def read_raw_entry(self, rel_path):
        """Return (raw_bytes, comp_type, uncompressed_len)."""
        rec = self.entries[self._norm(rel_path)]
        if rec[0] == "disk":
            with open(rec[1], "rb") as f:
                raw = f.read()
            return raw, 0, len(raw)
        _, apath, abs_off, clen, ulen, ctype = rec
        with open(apath, "rb") as f:
            f.seek(abs_off)
            raw = f.read(clen)
        return raw, ctype, ulen

    def read_bytes(self, rel_path):
        raw, ctype, ulen = self.read_raw_entry(rel_path)
        if ctype == 0:
            return raw
        if ctype == 1:
            if self.spb_decoder is not None:
                return self.spb_decoder(raw)
            return decompress_spb(raw)
        if ctype == 2:
            return decompress_lzss(raw, ulen)
        raise ValueError(f"Unsupported NSA compression type {ctype} for {rel_path}")


def _is_ignored_zip_path(norm_path):
    if not norm_path:
        return True
    parts = norm_path.split("/")
    if any(p in ("..", "") for p in parts):
        return True
    if parts[0].lower() == "__macosx":
        return True
    base = parts[-1].lower()
    if base in (".ds_store", "thumbs.db", "desktop.ini") or base.startswith("._"):
        return True
    return False


def detect_raw_zip_layout(zf, max_depth=4):
    """
    Scan an open ZipFile to locate a raw Tsukihime copy at depth 0..max_depth.
    Handles Windows GBK/Shift-JIS/Big5 filenames lacking UTF-8 flag bit 11,
    ignores macOS __MACOSX/ metadata, rejects symlinks/special files and encrypted ZIPs.
    """
    entries = []  # [(decoded_path, lower_path, ZipInfo)]
    encrypted = False
    nested_zips = []

    for info in zf.infolist():
        if info.is_dir() or info.filename.endswith("/") or info.filename.endswith("\\"):
            continue
        if is_zip_symlink_or_special(info):
            continue
        if info.flag_bits & 0x1:
            encrypted = True
        dec = decode_zip_entry_name(info).lstrip("/")
        while dec.startswith("./"):
            dec = dec[2:]
        if _is_ignored_zip_path(dec):
            continue
        low = dec.lower()
        entries.append((dec, low, info))
        if low.endswith(".zip") and low.count("/") <= 3:
            nested_zips.append(dec)

    if encrypted:
        return {
            "encrypted": True,
            "nested_zips": nested_zips,
            "has_script": False,
            "has_assets": False,
            "root_prefix": "",
            "root_display": "",
            "numbered_scripts": [],
            "nscript_info": None,
            "sar_info": None,
            "nsa_infos": [],
            "loose_vfs_infos": {},
            "loose_audio_infos": [],
            "loose_image_game_count": 0,
            "total_entries": len(entries),
        }

    # Collect candidate root prefixes (depth 0..max_depth)
    candidate_prefixes = {""}
    for _, low, _ in entries:
        parts = low.split("/")
        fname = parts[-1]
        depth = len(parts) - 1
        if depth <= max_depth:
            if (
                fname == "nscript.dat"
                or _NUMBERED_SCRIPT_RE.match(fname)
                or fname in ("arc.sar", "arc.nsa")
                or _ARC_NSA_NUM_RE.match(fname)
            ):
                pref = "/".join(parts[:-1]) + "/" if depth > 0 else ""
                candidate_prefixes.add(pref)
        # Also detect loose image/{bg,event,tachi,word}/ roots
        for idx in range(min(max_depth + 1, len(parts) - 1)):
            if parts[idx] == "image" and (idx + 1) < len(parts):
                if parts[idx + 1] in ("bg", "event", "tachi", "word"):
                    pref = "/".join(parts[:idx]) + "/" if idx > 0 else ""
                    candidate_prefixes.add(pref)
                    break

    best = None
    best_score = None

    for pref in sorted(candidate_prefixes):
        depth = pref.count("/")
        numbered_scripts = []
        nscript_info = None
        sar_info = None
        nsa_infos = []
        loose_vfs_infos = {}
        loose_audio_infos = []
        loose_image_game_cnt = 0
        display_pref = pref

        for dec, low, info in entries:
            if pref and not low.startswith(pref):
                continue
            rel_low = low[len(pref):] if pref else low
            if not rel_low:
                continue
            if pref and display_pref == pref:
                display_pref = dec[:len(pref)]

            if "/" not in rel_low:
                # Direct child of candidate root
                if _NUMBERED_SCRIPT_RE.match(rel_low):
                    numbered_scripts.append((int(rel_low[:-4]), rel_low, info))
                elif rel_low == "nscript.dat":
                    nscript_info = info
                elif rel_low == "arc.sar":
                    sar_info = info
                elif rel_low == "arc.nsa":
                    nsa_infos.append((0, rel_low, info))
                else:
                    m_nsa = _ARC_NSA_NUM_RE.match(rel_low)
                    if m_nsa:
                        nsa_infos.append((int(m_nsa.group(1)), rel_low, info))
                    elif os.path.splitext(rel_low)[1] in _AUDIO_EXTS:
                        loose_audio_infos.append((rel_low, info))
            else:
                if rel_low.startswith(_LOOSE_VFS_SUBDIRS):
                    loose_vfs_infos[rel_low] = info
                    if (
                        rel_low.startswith(_GAME_IMAGE_PREFIXES)
                        and os.path.splitext(rel_low)[1] in _IMAGE_EXTS
                    ):
                        loose_image_game_cnt += 1
                if rel_low.startswith(_LOOSE_AUDIO_SUBDIRS):
                    if os.path.splitext(rel_low)[1] in _AUDIO_EXTS:
                        loose_audio_infos.append((rel_low, info))

        has_script = bool(numbered_scripts or nscript_info is not None)
        has_assets = bool(sar_info is not None or nsa_infos or loose_image_game_cnt > 0)
        score = (
            (100 if has_script else 0)
            + (100 if has_assets else 0)
            + (10 if loose_audio_infos else 0)
            - depth
        )
        rank = (score, -depth)
        if best_score is None or rank > best_score:
            best_score = rank
            best = {
                "encrypted": False,
                "nested_zips": nested_zips,
                "has_script": has_script,
                "has_assets": has_assets,
                "root_prefix": pref,
                "root_display": display_pref,
                "numbered_scripts": sorted(numbered_scripts, key=lambda x: x[0]),
                "nscript_info": nscript_info,
                "sar_info": sar_info,
                "nsa_infos": sorted(nsa_infos, key=lambda x: x[0]),
                "loose_vfs_infos": loose_vfs_infos,
                "loose_audio_infos": loose_audio_infos,
                "loose_image_game_count": loose_image_game_cnt,
                "total_entries": len(entries),
            }

    return best


class ZipNScripterVFS:
    """
    NScripter VFS backed by an open raw Tsukihime ZipFile.
      - ZIP_STORED arc.sar / arc*.nsa: direct zero-copy seek on outer zf.fp (0 B temp disk!)
      - ZIP_DEFLATED arc.sar / arc*.nsa: streamed into tmp_arc_dir (256 KB chunks),
        then immediately deleted via cleanup_temp_archives() before BGM streaming!
      - Loose image/, wave/, se/, sound/ entries: read straight from zf.open(info).
    """

    def __init__(self, zf, layout, tmp_arc_dir, spb_decoder=None,
                 cancel_cb=None, progress_cb=None):
        self.zf = zf
        self.layout = layout
        self.tmp_arc_dir = tmp_arc_dir
        self.spb_decoder = spb_decoder
        self._cancel_cb = cancel_cb
        self._progress_cb = progress_cb
        # norm_path ->
        #   ("zip", ZipInfo)
        #   ("zip_slice", abs_offset, clen, ulen, ctype)
        #   ("tmp_nsa", disk_path, abs_offset, clen, ulen, ctype)
        self.entries = {}
        self.mounted_sources = []
        self._tmp_files = []
        self._mount_all()

    @staticmethod
    def _norm(p):
        return norm_vfs_path(p)

    def _try_direct_zip_data_offset(self, info):
        """Return exact byte offset of payload inside zf.fp if ZIP_STORED & seekable, else None."""
        if info.compress_type != zipfile.ZIP_STORED:
            return None
        fp = getattr(self.zf, "fp", None)
        if fp is None or not hasattr(fp, "seek"):
            return None
        try:
            fp.seek(info.header_offset)
            lhdr = fp.read(30)
            if len(lhdr) < 30 or lhdr[:4] != b"PK\x03\x04":
                return None
            fname_len, extra_len = struct.unpack("<HH", lhdr[26:30])
            return info.header_offset + 30 + fname_len + extra_len
        except (OSError, ValueError):
            return None

    def _extract_archive_to_tmp(self, label_name, info):
        os.makedirs(self.tmp_arc_dir, exist_ok=True)
        safe_name = re.sub(r"[^a-z0-9_.-]", "_", label_name.lower())
        dst_path = os.path.join(self.tmp_arc_dir, safe_name)
        with self.zf.open(info, "r") as src_f, open(dst_path, "wb") as out_f:
            while True:
                if self._cancel_cb is not None:
                    self._cancel_cb()
                chunk = src_f.read(_STREAM_CHUNK)
                if not chunk:
                    break
                out_f.write(chunk)
                if self._progress_cb is not None:
                    self._progress_cb(len(chunk), label_name)
        self._tmp_files.append(dst_path)
        return dst_path

    def _mount_archive_info(self, label_name, info, is_sar):
        direct_off = self._try_direct_zip_data_offset(info)
        if direct_off is not None:
            fp = self.zf.fp
            if is_sar:
                cnt, items = _parse_sar_from_fileobj(fp, direct_off)
            else:
                cnt, items = _parse_nsa_from_fileobj(fp, direct_off)
            for name, abs_off, clen, ulen, ctype in items:
                self.entries[name] = ("zip_slice", abs_off, clen, ulen, ctype)
            self.mounted_sources.append(f"{label_name} ({cnt} files, stored)")
        else:
            tmp_path = self._extract_archive_to_tmp(label_name, info)
            with open(tmp_path, "rb") as f:
                if is_sar:
                    cnt, items = _parse_sar_from_fileobj(f, 0)
                else:
                    cnt, items = _parse_nsa_from_fileobj(f, 0)
            for name, abs_off, clen, ulen, ctype in items:
                self.entries[name] = ("tmp_nsa", tmp_path, abs_off, clen, ulen, ctype)
            self.mounted_sources.append(f"{label_name} ({cnt} files, deflated)")

    def _mount_all(self):
        # 1. arc.sar (lowest priority)
        sar_info = self.layout.get("sar_info")
        if sar_info is not None:
            self._mount_archive_info("arc.sar", sar_info, is_sar=True)

        # 2. arc.nsa, then arc1..9.nsa
        for _, low_name, info in self.layout.get("nsa_infos", ()):
            self._mount_archive_info(low_name, info, is_sar=False)

        # 3. Loose files under image/, wave/, se/, sound/ (highest priority)
        loose = self.layout.get("loose_vfs_infos", {})
        for rel_low, info in loose.items():
            self.entries[self._norm(rel_low)] = ("zip", info)
        if loose:
            self.mounted_sources.append(f"loose directories ({len(loose)} files)")

    def list_prefix(self, prefix):
        p = self._norm(prefix)
        return sorted(k for k in self.entries.keys() if k.startswith(p))

    def exists(self, rel_path):
        return self._norm(rel_path) in self.entries

    def get_entry_kind(self, rel_path):
        return self.entries[self._norm(rel_path)][0]

    def read_raw_entry(self, rel_path):
        """Return (raw_bytes, comp_type, uncompressed_len)."""
        rec = self.entries[self._norm(rel_path)]
        kind = rec[0]
        if kind == "zip":
            with self.zf.open(rec[1], "r") as f:
                raw = f.read()
            return raw, 0, len(raw)
        if kind == "zip_slice":
            _, abs_off, clen, ulen, ctype = rec
            fp = self.zf.fp
            fp.seek(abs_off)
            return fp.read(clen), ctype, ulen
        _, tmp_path, abs_off, clen, ulen, ctype = rec
        with open(tmp_path, "rb") as f:
            f.seek(abs_off)
            return f.read(clen), ctype, ulen

    def read_bytes(self, rel_path):
        raw, ctype, ulen = self.read_raw_entry(rel_path)
        if ctype == 0:
            return raw
        if ctype == 1:
            if self.spb_decoder is not None:
                return self.spb_decoder(raw)
            return decompress_spb(raw)
        if ctype == 2:
            return decompress_lzss(raw, ulen)
        raise ValueError(f"Unsupported NSA compression type {ctype} for {rel_path}")

    def stream_to_rpa(self, rel_path, rpa_writer, arc_path, cancel_cb=None, progress_cb=None):
        """
        Stream an entry directly into StreamingRPA3Writer with 256 KB peak RAM.
        Falls back to read_bytes() only for compressed (SPB/LZSS) archive entries.
        """
        rec = self.entries[self._norm(rel_path)]
        kind = rec[0]
        if kind == "zip":
            with self.zf.open(rec[1], "r") as sf:
                return rpa_writer.add_stream(
                    arc_path, sf, chunk_size=_STREAM_CHUNK,
                    cancel_cb=cancel_cb, progress_cb=progress_cb,
                )
        if kind == "zip_slice":
            _, abs_off, clen, ulen, ctype = rec
            if ctype == 0:
                fp = self.zf.fp
                fp.seek(abs_off)
                return rpa_writer.add_stream(
                    arc_path, fp, max_bytes=clen, chunk_size=_STREAM_CHUNK,
                    cancel_cb=cancel_cb, progress_cb=progress_cb,
                )
            data = self.read_bytes(rel_path)
            if progress_cb is not None:
                progress_cb(len(data))
            return rpa_writer.add_bytes(arc_path, data)

        _, tmp_path, abs_off, clen, ulen, ctype = rec
        if ctype == 0:
            with open(tmp_path, "rb") as sf:
                sf.seek(abs_off)
                return rpa_writer.add_stream(
                    arc_path, sf, max_bytes=clen, chunk_size=_STREAM_CHUNK,
                    cancel_cb=cancel_cb, progress_cb=progress_cb,
                )
        data = self.read_bytes(rel_path)
        if progress_cb is not None:
            progress_cb(len(data))
        return rpa_writer.add_bytes(arc_path, data)

    def cleanup_temp_archives(self):
        """Immediately delete any extracted temporary arc*.nsa / arc.sar files."""
        self._tmp_files.clear()
        if self.tmp_arc_dir and os.path.isdir(self.tmp_arc_dir):
            shutil.rmtree(self.tmp_arc_dir, ignore_errors=True)
