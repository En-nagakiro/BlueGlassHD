# -*- coding: utf-8 -*-
"""
Pure-stdlib BYOA metadata, audio/script discovery, and Ren'Py registry generators.
==================================================================================
Single source of truth shared between PC BYOA_Importer and Android on-device
raw-ZIP importer. Zero third-party dependencies and zero __file__ path lookups.
"""

import hashlib
import os
import re

from . import transpiler

MOBILE_PACK_FORMAT = "blueglass-mobile-pack"
MOBILE_PACK_SCHEMA_VERSION = 1
MOBILE_PACK_MIN_ENGINE_VERSION = "2.2.0"
OPTIONAL_MOBILE_FONTS = ("lxgw_wenkai.ttf", "notosans_med.otf")

FULL_RGB_WORDS = frozenset((
    "ed_01", "ed_02", "ed_03", "ed_04", "ed_05", "ed_06", "ed_07", "ed_08",
    "ed_09", "ed_10", "ed_11", "ed_12", "ed_13", "ed_14", "ed_15", "ed_16",
    "ed_17", "end", "fin", "sinomoon", "type_moon",
))

# Single source of truth for heroine portraits (matching scripts/build_ui_theme.py:452-459)
# (key, norm_tachi_stem, warm_tachi_stem, tw, th, height_zoom, rgb)
PORTRAIT_SPECS = (
    ("arc",    "ark_t01a",  "ark_t08",  236, 288, 1.64, (222, 200, 148)),
    ("ciel",   "cel_t01a",  "cel_t03",  236, 288, 1.64, (152, 194, 226)),
    ("akiha",  "aki_t01a",  "aki_t04a", 176, 304, 1.34, (214, 152, 163)),
    ("hisui",  "his_t01",   "his_t02",  176, 304, 1.34, (154, 201, 207)),
    ("kohaku", "koha_t01a", "koha_t03", 176, 304, 1.34, (221, 182, 146)),
)

IMAGE_CATEGORIES = (
    ("image/bg/",    "bg",    False),
    ("image/event/", "cg",    False),
    ("image/tachi/", "tachi", True),
    ("image/word/",  "word",  None),  # Determined per-file via FULL_RGB_WORDS
)

_IMAGE_EXTS = frozenset((".jpg", ".jpeg", ".png", ".bmp"))
_BGM_STEM_RE = re.compile(r"^(?:track|bgm|cd|m)?[_-]?0*(\d{1,2})$")
_NUMBERED_SCRIPT_RE = re.compile(r"^\d+\.txt$")
_MOBILE_ZIP_ALLOWED_EXACT = frozenset((
    "byoa_manifest.json",
    "byoa_assets.rpa",
    "core/story_variables.rpy",
    "core/image_definitions.rpy",
    "core/byoa_meta.rpy",
))
_MOBILE_STORY_RE = re.compile(r"^story/story_[a-z0-9_]+\.rpy$")


def is_valid_mobile_zip_entry(arc_name):
    if not arc_name or arc_name.startswith("/") or "\\" in arc_name or ".." in arc_name.split("/"):
        return False
    if arc_name in _MOBILE_ZIP_ALLOWED_EXACT:
        return True
    return bool(_MOBILE_STORY_RE.match(arc_name))


def sha256_file(path, chunk_size=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


_IMAGE_EXT_PRIO = {".png": 4, ".bmp": 3, ".jpg": 2, ".jpeg": 1}


def collect_vfs_image_jobs(vfs):
    """
    Collect deduplicated, sorted (vfs_key, category, stem, is_alpha_split) jobs from any VFS.
    When both an archive entry and a loose override share the same (category, stem) with
    different extensions (e.g. arc.nsa jpg + loose png), prefers loose overrides and higher-
    fidelity extensions so PC ThreadPool writes never race and RPA-3.0 never sees duplicates.
    """
    entries_map = getattr(vfs, "entries", None)
    jobs = []
    for prefix, cat, alpha_mode in IMAGE_CATEGORIES:
        best_by_stem = {}  # stem -> (rank, vfs_key, is_alpha)
        for key in vfs.list_prefix(prefix):
            ext = os.path.splitext(key)[1].lower()
            if ext not in _IMAGE_EXTS:
                continue
            stem = os.path.splitext(os.path.basename(key))[0].lower()
            is_alpha = (stem not in FULL_RGB_WORDS) if cat == "word" else bool(alpha_mode)
            is_loose = 0
            if isinstance(entries_map, dict):
                rec = entries_map.get(key)
                if rec and rec[0] in ("disk", "zip"):
                    is_loose = 1
            rank = (is_loose, _IMAGE_EXT_PRIO.get(ext, 0), -key.count("/"), key)
            prev = best_by_stem.get(stem)
            if prev is None or rank > prev[0]:
                best_by_stem[stem] = (rank, key, is_alpha)
        for stem in sorted(best_by_stem.keys()):
            _, key, is_alpha = best_by_stem[stem]
            jobs.append((key, cat, stem, is_alpha))
    return jobs


def find_title_vfs_key(vfs):
    """Return the highest-priority VFS key for original title1 image if present, else None."""
    entries_map = getattr(vfs, "entries", None)
    best = None
    for cand in (
        "image/title/title1.png",
        "image/title/title1.bmp",
        "image/title/title1.jpg",
        "image/title/title1.jpeg",
    ):
        if not vfs.exists(cand):
            continue
        is_loose = 0
        if isinstance(entries_map, dict):
            rec = entries_map.get(cand)
            if rec and rec[0] in ("disk", "zip"):
                is_loose = 1
        ext = os.path.splitext(cand)[1].lower()
        rank = (is_loose, _IMAGE_EXT_PRIO.get(ext, 0))
        if best is None or rank > best[0]:
            best = (rank, cand)
    return best[1] if best is not None else None


def discover_and_decode_script_from_dir(source_dir):
    """Locate 0.txt / 00..99.txt / nscript.dat on disk and decode automatically."""
    files = {
        fn.lower(): os.path.join(source_dir, fn)
        for fn in os.listdir(source_dir)
        if os.path.isfile(os.path.join(source_dir, fn))
    }

    numbered = []
    for low, full in files.items():
        if _NUMBERED_SCRIPT_RE.match(low):
            numbered.append((int(low[:-4]), low, full))
    if numbered:
        numbered.sort()
        raw_buf = bytearray()
        names = []
        for _, low, full in numbered:
            with open(full, "rb") as sf:
                raw_buf.extend(sf.read())
            raw_buf.extend(b"\n")
            names.append(low)
        txt, enc, lang = transpiler.decode_nscripter_bytes(bytes(raw_buf), is_encrypted=False)
        return txt, enc, lang, "+".join(names)

    if "nscript.dat" in files:
        with open(files["nscript.dat"], "rb") as sf:
            raw = sf.read()
        txt, enc, lang = transpiler.decode_nscripter_bytes(raw, is_encrypted=True)
        return txt, enc, lang, "nscript.dat (^0x84)"

    raise FileNotFoundError(
        f"No NScripter script (0.txt / 00.txt / nscript.dat) found in: {source_dir}"
    )


def discover_and_decode_script_from_zip(zf, layout):
    """Read & decode 0.txt / 00..99.txt / nscript.dat directly from a scanned raw ZipFile."""
    numbered = layout.get("numbered_scripts") or []
    if numbered:
        raw_buf = bytearray()
        names = []
        for _, low, info in sorted(numbered, key=lambda x: x[0]):
            with zf.open(info, "r") as sf:
                raw_buf.extend(sf.read())
            raw_buf.extend(b"\n")
            names.append(low)
        txt, enc, lang = transpiler.decode_nscripter_bytes(bytes(raw_buf), is_encrypted=False)
        return txt, enc, lang, "+".join(names)

    nscript_info = layout.get("nscript_info")
    if nscript_info is not None:
        with zf.open(nscript_info, "r") as sf:
            raw = sf.read()
        txt, enc, lang = transpiler.decode_nscripter_bytes(raw, is_encrypted=True)
        return txt, enc, lang, "nscript.dat (^0x84)"

    raise FileNotFoundError("No NScripter script (0.txt / 00.txt / nscript.dat) found in ZIP")


def discover_audio_sources(vfs, loose_audio_entries, prefer_compressed=False):
    """
    Discover original SE (from VFS wave/*, se/*, sound/*) and multi-format BGM
    (WAV/FLAC/OGG/MP3) with automatic CD-DA track02..11 offset detection.

    loose_audio_entries: iterable of (filename_or_relpath, src_kind, src_ref)
      e.g. ("bgm/01.wav", "disk", "/path/to/01.wav") or ("bgm/01.wav", "zip", ZipInfo)

    Returns (se_items, bgm_items, cd_offset):
      se_items  : [(stem, ("vfs", key), ext)]
      bgm_items : [(stem_out_01_10, (src_kind, src_ref), ext)]
    """
    if prefer_compressed:
        ext_prio = {".ogg": 4, ".mp3": 3, ".flac": 2, ".wav": 1}
    else:
        ext_prio = {".wav": 4, ".flac": 3, ".ogg": 2, ".mp3": 1}

    se_candidates = {}  # stem -> (prio, key, ext)
    if vfs is not None:
        for key in vfs.list_prefix("wave/") + vfs.list_prefix("se/") + vfs.list_prefix("sound/"):
            ext = os.path.splitext(key)[1].lower()
            if ext not in ext_prio:
                continue
            bname = os.path.basename(key).lower()
            stem = os.path.splitext(bname)[0]
            if key.startswith("sound/"):
                mb = _BGM_STEM_RE.match(stem)
                if mb and 1 <= int(mb.group(1)) <= 12:
                    continue
            prio = ext_prio[ext]
            if stem not in se_candidates or prio >= se_candidates[stem][0]:
                se_candidates[stem] = (prio, key, ext)

    se_items = [(stem, ("vfs", key), ext) for stem, (_, key, ext) in sorted(se_candidates.items())]

    bgm_candidates = {}  # track_int -> (priority, is_loose, (src_kind, src_ref), ext)
    if vfs is not None:
        for v_pref in ("bgm/", "cd/", "music/", "audio/", "sound/"):
            for key in vfs.list_prefix(v_pref):
                ext = os.path.splitext(key)[1].lower()
                if ext not in ext_prio:
                    continue
                stem = os.path.splitext(os.path.basename(key))[0].lower()
                m = _BGM_STEM_RE.match(stem)
                if not m:
                    continue
                num = int(m.group(1))
                if 1 <= num <= 12:
                    rank = (ext_prio[ext], 0)
                    if num not in bgm_candidates or rank > bgm_candidates[num][:2]:
                        bgm_candidates[num] = (rank[0], rank[1], ("vfs", key), ext)

    for rel_or_name, src_kind, src_ref in loose_audio_entries:
        fn = os.path.basename(rel_or_name)
        ext = os.path.splitext(fn)[1].lower()
        if ext not in ext_prio:
            continue
        stem = os.path.splitext(fn)[0].lower()
        m = _BGM_STEM_RE.match(stem)
        if not m:
            continue
        num = int(m.group(1))
        if 1 <= num <= 12:
            rank = (ext_prio[ext], 1)
            if num not in bgm_candidates or rank > bgm_candidates[num][:2]:
                bgm_candidates[num] = (rank[0], rank[1], (src_kind, src_ref), ext)

    cd_offset = 0
    if 1 not in bgm_candidates and 2 in bgm_candidates and 11 in bgm_candidates:
        cd_offset = -1

    bgm_items = []
    for raw_num, (_, _, src_tuple, ext) in sorted(bgm_candidates.items()):
        mapped = raw_num + cd_offset
        if 1 <= mapped <= 10:
            bgm_items.append((f"{mapped:02d}", src_tuple, ext))

    # Avoid SE vs BGM filename collisions (e.g. wave/01.wav alongside bgm/01.wav):
    # BGM tracks 01..10 take priority so RPA writers and parallel transcoders never collide.
    bgm_stems = {stem_out for stem_out, _, _ in bgm_items}
    if bgm_stems:
        se_items = [item for item in se_items if item[0] not in bgm_stems]

    return se_items, bgm_items, cd_offset


def discover_audio_sources_from_dir(vfs, source_dir, prefer_compressed=False):
    """Convenience wrapper discovering disk audio entries alongside VFS entries."""
    loose = []
    for fn in os.listdir(source_dir):
        full = os.path.join(source_dir, fn)
        if os.path.isfile(full):
            loose.append((fn, "disk", full))
        elif fn.lower() in ("bgm", "cd", "music", "audio", "sound") and os.path.isdir(full):
            for r_dir, _, fnames in os.walk(full):
                for sub_fn in fnames:
                    loose.append((sub_fn, "disk", os.path.join(r_dir, sub_fn)))
    return discover_audio_sources(vfs, loose, prefer_compressed=prefer_compressed)


def discover_audio_sources_from_zip(vfs, layout, prefer_compressed=True):
    """Convenience wrapper discovering ZIP audio entries alongside VFS entries."""
    loose = [
        (rel_low, "zip", info)
        for rel_low, info in layout.get("loose_audio_infos", ())
    ]
    return discover_audio_sources(vfs, loose, prefer_compressed=prefer_compressed)


def generate_image_definitions(target_game, bg_stems=None, cg_stems=None,
                               tachi_stems=None, word_stems=None):
    """
    Write core/image_definitions.rpy matching extracted WebP inventory.
    If explicit stem collections are passed (e.g. Android streaming RPA mode),
    they are used directly without scanning target_game/images/.
    """
    core_dir = os.path.join(target_game, "core")
    os.makedirs(core_dir, exist_ok=True)
    out_path = os.path.join(core_dir, "image_definitions.rpy")

    def list_stems(sub):
        d = os.path.join(target_game, "images", sub)
        if not os.path.isdir(d):
            return []
        return sorted(os.path.splitext(f)[0] for f in os.listdir(d) if f.endswith(".webp"))

    bgs = sorted(set(bg_stems)) if bg_stems is not None else list_stems("bg")
    cgs = sorted(set(cg_stems)) if cg_stems is not None else list_stems("cg")
    words = sorted(set(word_stems)) if word_stems is not None else list_stems("word")
    tachis = sorted(set(tachi_stems)) if tachi_stems is not None else list_stems("tachi")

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
    return out_path, (len(bgs), len(cgs), len(tachis), len(words))


def extract_splash_quote(script_text):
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
            sep = " " if is_latin else ("，" if prev[-1] not in ("，", ",", "、", "—", "―", "─", "…") else "")
            quote = prev + sep + quote
    if not any("\u3040" <= c <= "\u30ff" for c in quote if c != "ー"):
        quote = re.sub(r"ー{2,}", "——", quote)
    # Normalize 3+ consecutive em-dashes / horizontal bars (e.g. "————", "—————") to standard "——"
    quote = re.sub(r"[—―─]{3,}", "——", quote)
    # Escape Ren'Py text tags so ui/splash.rpy Text() interpolation is always safe
    return quote.replace("{", "{{").replace("}", "}}").replace("[", "[[")


def write_byoa_meta(target_game, script_text):
    """Write core/byoa_meta.rpy dynamically extracted from user's script."""
    splash_quote = extract_splash_quote(script_text)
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
    return meta_path


def normalize_manifest_lang(raw_lang):
    if not raw_lang:
        return "unknown"
    low = str(raw_lang).lower()
    if low.startswith("zh"):
        return "zh"
    if low in ("ja", "en"):
        return low
    return "unknown"


def classify_audio_format(out_exts):
    """Classify a set of output audio extensions ('.ogg', '.wav', '.mp3', '.flac') for manifest."""
    clean = {str(e).lower() for e in out_exts if e}
    if not clean:
        return "none"
    if clean == {".ogg"}:
        return "ogg"
    if clean == {".mp3"}:
        return "mp3"
    if clean == {".wav"}:
        return "wav"
    if clean == {".flac"}:
        return "flac"
    return "mixed"
