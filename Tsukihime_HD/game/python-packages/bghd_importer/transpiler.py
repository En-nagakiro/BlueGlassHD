# -*- coding: utf-8 -*-
r"""
Tsukihime Classic HD - AST NScripter -> Ren'Py 8.6.x NVL Transpiler
===================================================================
Clean-room rewrite targeting Tsukihime_HD/game/:
  - 100% faithful full-screen NVL pacing (\ page clear, @ inline click-wait, br breaks, #color)
  - 100% uncensored original 2000 script (zero broken H-scene guards or fall-through bugs)
  - True cross-playthrough persistent progression (cleared / clear_* / ark_normalcleared)
  - Dynamic 3-slot standing sprite engine (tsuki_ld / tsuki_cl, zero hardcoded hide aki/his)
  - Complete NScripter transitions (crossfade/shutter/cartain/nowaitdisp)
  - Complete 3-layer chapter title cards ($phasebg + $phasetitle_a + $phasetitle_b)
  - Scene-layer monochrome MatrixColor (never obscures NVL text)
  - Fixed waveloop ambient channel, staffrollwait 4s pacing, if %flgE>=1 skip branching,
    and clean endofplay -> return (eliminates title_tochu infinite freeze loop)
"""

import os
import re
import sys

AUDIO_MAP = {
    "m1": "01.wav", "m2": "02.wav", "m3": "03.wav", "m4": "04.wav", "m5": "05.wav",
    "m6": "06.wav", "m7": "07.wav", "m8": "08.wav", "m9": "09.wav", "m10": "10.wav",
    "se0": "se_01.wav", "se1": "se_02.wav", "se2": "se_03.wav", "se3": "se_04.wav",
    "se4": "se_05.wav", "se5": "se_06.wav", "se6": "se_07.wav", "se7": "se_08.wav",
    "se8": "se_09.wav", "se9": "se_10.wav", "se10": "se_11.wav", "se11": "se_12.wav",
    "se12": "se_13.wav", "se13": "se_14.wav", "se14": "se_15.wav",
}

PERSISTENT_VARS = {
    "execution_cnt", "cleared", "ark_normalcleared",
    "clear_ark", "clear_ciel", "clear_akiha", "clear_kohaku", "clear_hisui",
    "clear_ark_true", "clear_ark_good",
    "clear_ciel_true", "clear_ciel_good",
    "clear_akiha_true", "clear_akiha_good",
    "clear_kohaku_true", "clear_kohaku_good",
    "clear_hisui_true", "clear_hisui_good",
}

# Local single-playthrough variables read by engine/UI screens (always kept & declared)
ENGINE_REQUIRED_LOCAL_VARS = {
    "ark_regard", "ciel_regard", "akiha_regard", "hisui_regard", "kohaku_regard",
}
BUILTIN_STAGE_VARS = {
    "phase_bg", "phase_bg_kind", "phase_title_a", "phase_title_b", "staffrollwait",
}
ENGINE_LOCAL_VARS = ENGINE_REQUIRED_LOCAL_VARS | {"staffrollwait"}

# Strict NScripter variable arithmetic & conditional jump patterns (never match English prose)
_IF_SCENESKIP_RE = re.compile(r"^if\s+%sceneskip\b")
_MOV_FLUSHCOUNT_RE = re.compile(r"^mov\s+%flushcount\b")
_IF_GOTO_RE = re.compile(r"^if\s+([^;]+?)\s+goto\s+\*([a-zA-Z0-9_]+)\s*(?:;.*)?$")
_ARITH_BIN_RE = re.compile(r"^(mov|add|sub)\s+%([a-zA-Z0-9_]+)\s*,\s*(-?[0-9]+|%[a-zA-Z0-9_]+)\s*(?:;.*)?$")
_ARITH_UNARY_RE = re.compile(r"^(inc|dec)\s+%([a-zA-Z0-9_]+)\s*(?:;.*)?$")

DEAD_SYSTEM_LABELS = {
    "define", "start", "title", "title_tochu", "title2", "gamestart_menu",
    "option", "gallery", "gallery1", "gallery2", "endinglist", "gameopt",
    "ark_gallery", "ciel_gallery", "akiha_gallery", "hisui_gallery", "kohaku_gallery",
    "ark_gallery_check", "ciel_gallery_check", "akiha_gallery_check",
    "hisui_gallery_check", "kohaku_gallery_check",
    "imagemode", "imagemode_c", "imagemode_k", "imagemode_h", "imagemode_a",
    "checks", "next1", "next2", "next3",
    "regard_update", "regard_check", "normal_effectspeed", "velocity_effectspeed",
    "left_phase", "right_phase", "center_phase",
}

ENGINE_COMMANDS_TO_IGNORE = {
    "!sd", "resettimer", "autoclick", "setwindow", "setcursor", "windoweffect",
    "lsp", "csp", "msp", "btndef", "btnwait", "systemcall",
    "rubyon", "rubyparent", "defsub", "kinsoku", "humanorder", "isskip",
    "versionstr", "numalias", "stralias", "effectblank", "mp3fadeout",
    "clickstr", "menusetwindow", "menuselectcolor", "rmenu", "savenumber",
    "savename", "lookbackbutton", "lookbackcolor", "globalon", "filelog",
    "selectcolor", "csel", "tablegoto", "fchk", "barclear", "prnum",
    "prnumclear", "notif", "selgosub",
}

# Ambiguous English-word NScripter commands checked with strict lowercase & argument syntax
# so un-backticked English dialogue ("Print it", "Game", "Bar the door.") is NEVER dropped!
_STRICT_IGNORED_CMD_RE = re.compile(
    r"^(?:"
    r"(?:game|nsa)\s*(?:;.*)?$"
    r"|print\s+(?:\d+|%[a-zA-Z0-9_]+|waitdisp|nowaitdisp|type_[a-zA-Z0-9_]+)\s*(?:,.*|;.*)?$"
    r"|btn\s+\d+\s*,"
    r"|bar\s+\d+\s*,"
    r"|effect\s+[a-zA-Z0-9_]+\s*,"
    r"|caption\s+\"[^\"]*\"\s*(?:;.*)?$"
    r"|cmp\s+%[a-zA-Z0-9_]+\s*,"
    r")"
)

TERMINOLOGY_REPLACEMENTS = [
    (r"阿鲁奎特", "爱尔奎特"),
    (r"雪儿", "希耶尔"),
    (r"Siel学姐", "希耶尔学姐"),
    (r"Siel", "希耶尔"),
    (r"\bakiha\s*被转入", "秋叶被转入"),
]

COMMENTARY_PATTERNS = [
    r"[（\(][^）\)]*(?:吐槽|我去|那你怎么|因为跟你共享生命|当然，酱料是肉酱|而且是坐车|·＿·|无语|日语里抱有上床|原文为卡欧斯)[^）\)]*[）\)]",
    r"[（\(](?:注|译注|原注|按)：[^）\)]+[）\)]",
    r"[（\(][^）\)]*(?:笑顔|笑い|私服|困惑|照れ|企んで|変な顔|怒り|基本)[^）\)]*[）\)]",
    r"（·＿·）",
]


def map_var(v):
    v = v.strip()
    if not v:
        return "var_empty"
    if v in PERSISTENT_VARS:
        return f"persistent.{v}"
    return f"var_{v}" if v[0].isdigit() else v


def normalize_transition(raw_trans):
    if not raw_trans:
        return "crossfade_mid"
    t = raw_trans.split(";")[0].strip().rstrip("\\").lstrip("%")
    if t.startswith("type_"):
        t = t[5:]
    return t if t else "crossfade_mid"


def resolve_audio_stem(token, bgm_cd_offset=0):
    raw = token.split(";")[0].strip().strip('"').strip("'")
    low = raw.lower()
    if low.startswith("*") and low[1:].isdigit():
        num = int(low[1:])
        mapped = num + bgm_cd_offset
        if 1 <= mapped <= 10:
            return f"{mapped:02d}"
        return f"{num:02d}"
    if low in AUDIO_MAP:
        return os.path.splitext(AUDIO_MAP[low])[0].lower()
    bname = os.path.basename(raw.replace("\\", "/"))
    stem = os.path.splitext(bname)[0].lower()
    if stem in AUDIO_MAP:
        return os.path.splitext(AUDIO_MAP[stem])[0].lower()
    # Normalize direct-path BGM references (e.g. "bgm\track01.ogg", "cd\track02.mp3", "bgm\3.wav") -> "01".."10"
    m = re.match(r"^(?:track|bgm|cd|m)?[_-]?0*(\d{1,2})$", stem)
    if m:
        num = int(m.group(1))
        mapped = num + bgm_cd_offset
        if 1 <= mapped <= 10:
            return f"{mapped:02d}"
        if 1 <= num <= 10:
            return f"{num:02d}"
    return stem


def resolve_audio(token, audio_ext_map=None, bgm_cd_offset=0):
    base_low = resolve_audio_stem(token, bgm_cd_offset=bgm_cd_offset)
    if audio_ext_map and base_low in audio_ext_map:
        return audio_ext_map[base_low]
    return f"{base_low}.wav"


def sanitize_text(text, apply_zh_fixes=True):
    cleaned = text
    if apply_zh_fixes:
        for pat in COMMENTARY_PATTERNS:
            cleaned = re.sub(pat, "", cleaned)
        for src, dst in TERMINOLOGY_REPLACEMENTS:
            cleaned = re.sub(src, dst, cleaned)
        cleaned = re.sub(r"ー{2,}", "——", cleaned)
        cleaned = re.sub(r"([\u4e00-\u9fff])ー", r"\1～", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    return cleaned.strip()


def escape_renpy_text(text):
    # Escape Ren'Py special interpolation / tag / format characters safely
    t = text.replace("\\", "\\\\")
    t = t.replace('"', '\\"')
    t = t.replace("[", "[[")
    t = t.replace("{", "{{")
    t = t.replace("%", "%%")
    return t


def convert_inline_nscripter_tags(escaped_text):
    """Convert NScripter inline wait/delay tags (!w2000, !d500) to Ren'Py {w=sec} and strip stray !s speed tags."""
    def _repl_wait(m):
        try:
            ms = int(m.group(1))
        except ValueError:
            ms = 500
        sec = max(0.05, round(ms / 1000.0, 2))
        return f"{{w={sec}}}"

    t = re.sub(r"![wd](\d+)", _repl_wait, escaped_text, flags=re.IGNORECASE)
    t = re.sub(r"!s(?:\d+|d)", "", t, flags=re.IGNORECASE)
    return t


def estimate_visual_lines(text, chars_per_line=34):
    clean = re.sub(r"![wd]\d+|!s(?:\d+|d)", "", text, flags=re.IGNORECASE)
    total = 0
    for seg in clean.split("\n"):
        if not seg.strip():
            total += 1
        else:
            total += max(1, (len(seg) + chars_per_line - 1) // chars_per_line)
    return total


_NSCRIPT_XOR_TABLE = bytes(i ^ 0x84 for i in range(256))


def decode_nscripter_bytes(raw_bytes, is_encrypted=False):
    """
    Decode NScripter script bytes (supporting encrypted nscript.dat ^ 0x84 and plain 0.txt)
    with automatic multi-edition encoding & language detection (UTF-8 / GB18030 / CP932 / Big5).
    """
    if is_encrypted:
        raw_bytes = raw_bytes.translate(_NSCRIPT_XOR_TABLE)

    # 1. Exact UTF-8 BOM or valid clean UTF-8
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        txt = raw_bytes[3:].decode("utf-8", errors="replace")
        enc = "utf-8-sig"
    else:
        try:
            txt = raw_bytes.decode("utf-8")
            enc = "utf-8"
        except UnicodeDecodeError:
            # Score GB18030 (SC) vs CP932 (JP) vs Big5 (TC) on a representative mid-script sample
            sample = raw_bytes[len(raw_bytes) // 4 : len(raw_bytes) // 4 + 120000]
            scores = {}
            for cand in ("gb18030", "cp932", "big5"):
                dec = sample.decode(cand, errors="replace")
                rep_pen = dec.count("\ufffd") * 8
                # Kana strongly indicates Japanese Shift-JIS; common SC punctuation/chars indicate GB18030
                kana = sum(1 for c in dec if "\u3040" <= c <= "\u30ff")
                cjk = sum(1 for c in dec if "\u4e00" <= c <= "\u9fff")
                sc_hits = sum(dec.count(ch) for ch in ("的", "了", "这", "说", "们", "远", "爱"))
                tc_hits = sum(dec.count(ch) for ch in ("這", "說", "們", "遠", "愛", "為", "嗎"))
                jp_hits = sum(dec.count(ch) for ch in ("の", "た", "て", "に", "は", "を", "が", "だ"))
                if cand == "cp932":
                    scores[cand] = kana * 4 + jp_hits * 8 + cjk * 0.3 - rep_pen
                elif cand == "gb18030":
                    scores[cand] = sc_hits * 10 + cjk * 0.5 - rep_pen
                else:
                    scores[cand] = tc_hits * 10 + cjk * 0.4 - rep_pen
            enc = max(scores, key=scores.get)
            txt = raw_bytes.decode(enc, errors="replace")

    # Classify script language for safe punctuation / terminology handling
    mid = txt[len(txt) // 4 : len(txt) // 4 + 60000]
    kana_cnt = sum(1 for c in mid if "\u3040" <= c <= "\u30ff")
    cjk_cnt = sum(1 for c in mid if "\u4e00" <= c <= "\u9fff")
    latin_cnt = sum(1 for c in mid if "a" <= c.lower() <= "z")
    if kana_cnt > 1500 and kana_cnt > cjk_cnt * 0.35:
        lang = "ja"
    elif cjk_cnt > 1200:
        lang = "zh_hant" if enc == "big5" else "zh_hans"
    elif latin_cnt > cjk_cnt * 3:
        lang = "en"
    else:
        lang = "zh_hans"
    return txt, enc, lang


class TsukihimeASTTranspiler:
    def __init__(self, script_path=None, out_game_dir=None, script_text=None,
                 edition_lang=None, audio_ext_map=None, quiet=False):
        if not out_game_dir:
            raise ValueError("out_game_dir is required")
        self.script_path = script_path
        self.out_game_dir = out_game_dir
        self.script_text = script_text
        self.edition_lang = edition_lang or "zh_hans"
        self.detected_encoding = "utf-8"
        self.audio_ext_map = audio_ext_map or {}
        self.quiet = bool(quiet)
        self.bgm_cd_offset = 0
        self.labels = {}
        self.label_order = []
        self.local_variables = set()
        self.read_local_vars = set()
        self.live_local_vars = set(ENGINE_LOCAL_VARS)
        self.load_and_parse()
        self._scan_read_local_vars()
        self._detect_script_bgm_offset()

    def load_and_parse(self):
        if self.script_text is None:
            if not self.quiet:
                print(f"[1/3] Reading original script: {self.script_path} ...")
            with open(self.script_path, "rb") as _sf:
                raw_bytes = _sf.read()
            is_enc = os.path.basename(self.script_path).lower() == "nscript.dat"
            self.script_text, self.detected_encoding, auto_lang = decode_nscripter_bytes(raw_bytes, is_encrypted=is_enc)
            self.edition_lang = auto_lang
            if not self.quiet:
                print(f"      Detected encoding={self.detected_encoding}, edition_lang={self.edition_lang}, encrypted={is_enc}")
        raw_lines = self.script_text.splitlines()

        current_label = None
        current_block = []

        for line in raw_lines:
            stripped = line.strip()
            if stripped.startswith("*"):
                lbl_token = stripped[1:].split(";")[0].strip()
                if not lbl_token:
                    continue
                lbl_name = lbl_token.split()[0].replace("*", "").lower()
                if lbl_name == "define":
                    current_label = "define"
                    continue
                if lbl_name.startswith("skip"):
                    if current_label and current_label != "define":
                        current_block.append(line)
                    continue
                if current_label and current_label != "define":
                    self.labels[current_label] = current_block
                current_label = lbl_name
                if lbl_name not in self.labels:
                    self.label_order.append(lbl_name)
                current_block = []
            else:
                if current_label and current_label != "define":
                    current_block.append(line)

        if current_label and current_label != "define":
            self.labels[current_label] = current_block

        print(f"      Parsed {len(self.labels)} labels ({len(raw_lines)} lines).")

    def _detect_script_bgm_offset(self):
        """Detect CD-DA 02..11 direct-path BGM numbering inside the script itself."""
        direct_nums = set()
        for lbl, lines in self.labels.items():
            if lbl in DEAD_SYSTEM_LABELS:
                continue
            for raw in lines:
                s = raw.strip()
                m_cd = re.match(r'^play\s+"?\*(\d{1,2})"?(?:\s|$|;)', s, re.IGNORECASE)
                if m_cd:
                    direct_nums.add(int(m_cd.group(1)))
                    continue
                m = re.match(r'^(?:mp3loop|mp3|play)\s+"([^"]+)"', s, re.IGNORECASE)
                if not m:
                    continue
                bname = os.path.basename(m.group(1).replace("\\", "/"))
                stem = os.path.splitext(bname)[0].lower()
                mm = re.match(r"^(?:track|bgm|cd|m)?[_-]?0*(\d{1,2})$", stem)
                if mm:
                    direct_nums.add(int(mm.group(1)))
        if 1 not in direct_nums and 2 in direct_nums and 11 in direct_nums:
            self.bgm_cd_offset = -1
            print("      [INFO] Detected CD-DA 02..11 direct BGM paths in script; normalizing to 01..10.")

    def _scan_read_local_vars(self):
        """Pre-scan active story labels to collect local %vars read in conditions, delays, or live RHS copies."""
        read_vars = set()
        var_deps = {}  # local dst_var -> set(local src_var) from mov/add/sub %dst, %src

        def _record_rhs_dep(dst_raw, rhs_raw):
            if not rhs_raw.startswith("%"):
                return
            src_v = map_var(rhs_raw[1:])
            if src_v.startswith("persistent."):
                return
            dst_v = map_var(dst_raw)
            if dst_v.startswith("persistent."):
                read_vars.add(src_v)
            else:
                var_deps.setdefault(dst_v, set()).add(src_v)

        for lbl in self.label_order:
            if lbl in DEAD_SYSTEM_LABELS or lbl == "endofplay":
                continue
            lines = self.labels.get(lbl, [])
            i = 0
            n_lines = len(lines)
            while i < n_lines:
                sline = lines[i].strip()
                i += 1
                if not sline or sline.startswith(";") or sline.startswith("`"):
                    continue
                if _IF_SCENESKIP_RE.match(sline):
                    while i < n_lines:
                        nxt = lines[i].strip()
                        i += 1
                        m_mov = _ARITH_BIN_RE.match(nxt)
                        if m_mov and m_mov.group(1) == "mov":
                            _record_rhs_dep(m_mov.group(2), m_mov.group(3))
                        elif nxt.startswith("*skip"):
                            while i < n_lines and (lines[i].strip() in ("return", "") or lines[i].strip().startswith(";gosub")):
                                i += 1
                            break
                    continue
                if _MOV_FLUSHCOUNT_RE.match(sline):
                    while i < n_lines:
                        nxt = lines[i].strip()
                        i += 1
                        if "skip -" in nxt:
                            break
                    continue
                if re.match(r"^if\s+%flgE\s*>=\s*1\s+skip\s+\d+", sline):
                    read_vars.add(map_var("flgE"))
                    continue
                m_goto = _IF_GOTO_RE.match(sline)
                if m_goto:
                    for mv in re.finditer(r"%([a-zA-Z0-9_]+)", m_goto.group(1)):
                        v = map_var(mv.group(1))
                        if not v.startswith("persistent."):
                            read_vars.add(v)
                    continue
                m_bin = _ARITH_BIN_RE.match(sline)
                if m_bin:
                    _record_rhs_dep(m_bin.group(2), m_bin.group(3))
                    continue
                m_wait = re.match(r"^(?:!w(\d+)|(?:waittimer|delay)\s+(\d+|%[a-zA-Z0-9_]+))\s*(?:;.*)?$", sline)
                if m_wait and m_wait.group(2) and m_wait.group(2).startswith("%"):
                    v = map_var(m_wait.group(2)[1:])
                    if not v.startswith("persistent."):
                        read_vars.add(v)

        # Propagate transitive reads for register-to-register arithmetic into live targets
        live = set(ENGINE_LOCAL_VARS) | read_vars
        changed = True
        while changed:
            changed = False
            for dst_v in list(live):
                for src_v in var_deps.get(dst_v, ()):
                    if src_v not in live:
                        live.add(src_v)
                        read_vars.add(src_v)
                        changed = True

        self.read_local_vars = read_vars
        self.live_local_vars = live

    def _should_emit_write(self, raw_var):
        """Return True only for persistent flags or local variables read by story/engine."""
        v = map_var(raw_var)
        if v.startswith("persistent."):
            return True
        return v in self.live_local_vars

    def _track_var(self, raw_var):
        v = map_var(raw_var)
        if not v.startswith("persistent."):
            self.local_variables.add(v)
        return v

    def _transpile_condition(self, raw_cond):
        """Translate NScripter boolean condition to Python, respecting unlock_all_routes."""
        c = raw_cond.strip()
        # Canonical progression gate patterns
        if re.fullmatch(r"%clear_ark\s*==\s*0\s*&&\s*%clear_ciel\s*==\s*0", c):
            return "not can_enter_far_side()"
        if re.fullmatch(r"%clear_hisui\s*!=\s*0", c):
            return "can_enter_hisui_unlocked()"
        if re.fullmatch(r"%cleared\s*!=\s*0", c):
            return "can_enter_cleared_branch()"
        if re.fullmatch(r"%ark_normalcleared\s*!=\s*0", c):
            return "can_enter_ark_good()"
        if re.fullmatch(r"%kohaku_regard\s*>\s*%hisui_regard\s*&&\s*%clear_hisui\s*!=\s*0", c):
            self._track_var("kohaku_regard")
            self._track_var("hisui_regard")
            return "(kohaku_regard > hisui_regard and can_enter_kohaku())"

        # General condition conversion
        cond_py = re.sub(r"%([a-zA-Z0-9_]+)", lambda m: self._track_var(m.group(1)), c)
        cond_py = re.sub(r"(?<![<>=!])=(?!=)", "==", cond_py)
        cond_py = re.sub(r"&&", " and ", cond_py)
        cond_py = re.sub(r"\|\|", " or ", cond_py)
        return cond_py

    def transpile_block(self, lbl, lines, next_label=None):
        out = [f"label {lbl}:\n"]

        # Clean endofplay: reset single-run vars and return cleanly to Main Menu (NO infinite loop!)
        if lbl == "endofplay":
            out.append("    $ quick_menu = False\n")
            out.append("    nvl clear\n")
            out.append("    stop music fadeout 1.5\n")
            out.append("    stop ambient fadeout 1.0\n")
            out.append("    $ tsuki_stop_sfx()\n")
            out.append("    $ current_fc_node_id = None\n")
            out.append("    $ tsuki_reset_run_state()\n")
            out.append("    $ tsuki_solid('#000000', 'crossfade_mid')\n")
            out.append("    $ renpy.pause(0.6)\n")
            out.append("    $ renpy.set_return_stack([])\n")
            out.append("    return\n\n")
            return "".join(out)

        chunk_buf = []
        current_text_color = None
        quote_depth = 0
        nvl_lines_on_page = 0
        page_has_text = False
        pending_br_count = 0
        s65_heartbeat_count = 0
        s65_saw_ark_e01 = False

        CLICKSTR_CHARS = ("。", "！", "？", "」", "』")
        apply_zh_hans_fixes = (self.edition_lang == "zh_hans")
        chars_per_line = 70 if self.edition_lang == "en" else 34

        def clear_nvl():
            nonlocal nvl_lines_on_page, page_has_text, pending_br_count, quote_depth
            if page_has_text:
                out.append("    nvl clear\n")
                page_has_text = False
            nvl_lines_on_page = 0
            pending_br_count = 0
            quote_depth = 0

        def format_styled_lines(cleaned_lines):
            nonlocal quote_depth
            styled = []
            for ln_txt in cleaned_lines:
                if ln_txt == "":
                    styled.append("")
                    continue
                esc = convert_inline_nscripter_tags(escape_renpy_text(ln_txt))
                starts_q = ln_txt.startswith(("「", "『"))
                is_q = starts_q or (quote_depth > 0)
                opens = ln_txt.count("「") + ln_txt.count("『")
                closes = ln_txt.count("」") + ln_txt.count("』")
                quote_depth = max(0, quote_depth + opens - closes)
                if current_text_color == "#ff0000":
                    styled.append(f"{{color=#ff5c6c}}{esc}{{/color}}")
                elif current_text_color == "#0000ff":
                    styled.append(f"{{color=#5cc8ff}}{esc}{{/color}}")
                elif is_q:
                    styled.append(f"{{color=#ffffff}}{esc}{{/color}}")
                else:
                    styled.append(esc)
            return "\\n".join(styled)

        def flush_chunk(clear_after=False):
            nonlocal chunk_buf, nvl_lines_on_page, page_has_text, pending_br_count
            if chunk_buf:
                cleaned_lines = []
                for subl in chunk_buf:
                    if subl == "":
                        cleaned_lines.append("")
                    else:
                        has_indent = subl.startswith("\u3000")
                        csub = sanitize_text(subl, apply_zh_fixes=apply_zh_hans_fixes)
                        if csub:
                            if has_indent and not csub.startswith(("「", "『", "—", "…")):
                                cleaned_lines.append("\u3000" + csub)
                            else:
                                cleaned_lines.append(csub)
                chunk_buf = []

                while cleaned_lines and cleaned_lines[0] == "":
                    cleaned_lines.pop(0)
                    pending_br_count += 1
                while cleaned_lines and cleaned_lines[-1] == "":
                    cleaned_lines.pop()

                if cleaned_lines:
                    raw_plain = "\n".join(cleaned_lines)
                    vis_lines = estimate_visual_lines(raw_plain, chars_per_line=chars_per_line)
                    extra_lines = min(pending_br_count, 6)
                    if page_has_text and (nvl_lines_on_page + vis_lines + extra_lines > 13):
                        out.append("    nvl clear\n")
                        nvl_lines_on_page = 0
                        page_has_text = False
                        extra_lines = min(pending_br_count, 6)

                    # Preserve dramatic vertical isolation (e.g. multiple `br` centering a line)
                    prefix = ""
                    if extra_lines > 0:
                        if page_has_text:
                            prefix = f"{{vspace={extra_lines * 28}}}"
                        elif extra_lines >= 3:
                            prefix = f"{{vspace={extra_lines * 42}}}"
                    pending_br_count = 0

                    formatted = format_styled_lines(cleaned_lines)
                    out.append(f'    n "{prefix}{formatted}"\n')

                    nvl_lines_on_page += vis_lines + extra_lines + 0.35
                    page_has_text = True

            if clear_after:
                clear_nvl()

        i = 0
        n_lines = len(lines)

        while i < n_lines:
            line = lines[i]
            sline = line.strip()
            i += 1

            if not sline or sline.startswith(";"):
                continue

            # Standalone page-clear `\` or click-wait `@` (preserves visual-only click pauses like ed_17 & cel_f01b!)
            if sline == "\\":
                if chunk_buf or page_has_text:
                    flush_chunk(clear_after=True)
                else:
                    out.append("    pause\n")
                continue

            if sline == "@":
                if chunk_buf or page_has_text:
                    flush_chunk(clear_after=False)
                else:
                    out.append("    pause\n")
                continue

            # Explicitly backtick-quoted lines in ONScripter EN scripts are ALWAYS dialogue text!
            if not sline.startswith("`"):
                first_token = sline.split()[0].split(",")[0].lower()

                # Ignore pure legacy engine commands (never match lines ending with dialogue click markers \ / @)
                if not sline.endswith(("\\", "@")):
                    if first_token in ENGINE_COMMANDS_TO_IGNORE or _STRICT_IGNORED_CMD_RE.match(sline):
                        continue

                # Text color toggles
                if sline.lower() in ("#ffffff", "#ff0000", "#0000ff"):
                    flush_chunk(clear_after=False)
                    current_text_color = None if sline.lower() == "#ffffff" else sline.lower()
                    continue

                # Handle special `if %flgE>=1 skip N` Day-6 Arcueid/Ciel phase card branch
                if re.match(r"^if\s+%flgE\s*>=\s*1\s+skip\s+\d+", sline):
                    flush_chunk(clear_after=True)
                    self._track_var("flgE")
                    # Consume both branches cleanly up through the second `gosub *left_phase`
                    branch_a = []
                    branch_b = []
                    in_b = False
                    while i < n_lines:
                        nxt = lines[i].strip()
                        i += 1
                        if not nxt or nxt.startswith(";"):
                            continue
                        if nxt.startswith("skip "):
                            in_b = True
                            continue
                        if not in_b:
                            branch_a.append(nxt)
                        else:
                            branch_b.append(nxt)
                            if nxt.startswith("gosub *left_phase") or nxt.startswith("gosub *right_phase"):
                                break

                    def emit_phase_branch(blist, ind):
                        for bl in blist:
                            if bl.startswith("mov $phasebg"):
                                m = re.search(r'image[\\/](bg|event)[\\/]([^"]+)', bl, re.IGNORECASE)
                                if m:
                                    bkind = "cg" if m.group(1).lower() == "event" else "bg"
                                    out.append(f'{ind}$ phase_bg = "{os.path.splitext(m.group(2))[0].lower()}"\n')
                                    out.append(f'{ind}$ phase_bg_kind = "{bkind}"\n')
                            elif bl.startswith("mov $phasetitle_a"):
                                m = re.search(r'image[\\/]word[\\/]([^"]+)', bl, re.IGNORECASE)
                                if m:
                                    out.append(f'{ind}$ phase_title_a = "{os.path.splitext(m.group(1))[0].lower()}"\n')
                            elif bl.startswith("mov $phasetitle_b"):
                                m = re.search(r'image[\\/]word[\\/]([^"]+)', bl, re.IGNORECASE)
                                if m:
                                    out.append(f'{ind}$ phase_title_b = "{os.path.splitext(m.group(1))[0].lower()}"\n')
                            elif bl.startswith("gosub *left_phase"):
                                out.append(f"{ind}call tsuki_left_phase\n")
                            elif bl.startswith("gosub *right_phase"):
                                out.append(f"{ind}call tsuki_right_phase\n")

                    out.append("    if flgE >= 1:\n")
                    emit_phase_branch(branch_b, "        ")
                    out.append("    else:\n")
                    emit_phase_branch(branch_a, "        ")
                    continue

                # Handle `mov %flushcount, 0` flash loop (s180 & s289a)
                if _MOV_FLUSHCOUNT_RE.match(sline):
                    flush_chunk(clear_after=False)
                    flash_col = "#ffffff"
                    restore_bg = None
                    while i < n_lines:
                        nxt = lines[i].strip()
                        i += 1
                        if nxt.startswith("bg #"):
                            flash_col = nxt.split()[1].split(",")[0].lower()
                        elif re.match(r'^bg\s+"image[\\/]bg[\\/]', nxt, re.IGNORECASE):
                            m = re.search(r'image[\\/]bg[\\/]([^"]+)', nxt, re.IGNORECASE)
                            if m:
                                restore_bg = os.path.splitext(m.group(1))[0].lower()
                        elif "skip -" in nxt:
                            break
                    out.append(f'    $ tsuki_flash("{flash_col}")\n')
                    if restore_bg:
                        out.append(f'    $ tsuki_bg("{restore_bg}", "nowaitdisp")\n')
                    out.append("    with vpunch\n")
                    continue

                # Ignore stray `skip N` (strict numeric syntax so English "Skip this..." is never dropped!)
                if re.match(r"^skip\s+-?\d+\s*(?:;.*)?$", sline, re.IGNORECASE):
                    continue

                # Phase title variables (3-layer authentic chapter title cards!)
                if sline.startswith("mov $phasebg"):
                    m = re.search(r'image[\\/](bg|event)[\\/]([^"]+)', sline, re.IGNORECASE)
                    if m:
                        flush_chunk(clear_after=True)
                        folder, fn = m.groups()
                        bname = os.path.splitext(fn)[0].lower()
                        out.append(f'    $ phase_bg = "{bname}"\n')
                        out.append(f'    $ phase_bg_kind = "{"cg" if folder.lower() == "event" else "bg"}"\n')
                    continue

                if sline.startswith("mov $phasetitle_a"):
                    m = re.search(r'image[\\/]word[\\/]([^"]+)', sline, re.IGNORECASE)
                    if m:
                        flush_chunk(clear_after=True)
                        out.append(f'    $ phase_title_a = "{os.path.splitext(m.group(1))[0].lower()}"\n')
                    else:
                        out.append('    $ phase_title_a = ""\n')
                    continue

                if sline.startswith("mov $phasetitle_b"):
                    m = re.search(r'image[\\/]word[\\/]([^"]+)', sline, re.IGNORECASE)
                    if m:
                        flush_chunk(clear_after=True)
                        out.append(f'    $ phase_title_b = "{os.path.splitext(m.group(1))[0].lower()}"\n')
                    else:
                        out.append('    $ phase_title_b = ""\n')
                    continue

                # Background / CG / Full-RGB Word / Solid Fill (strict syntax!)
                if sline.startswith("bg "):
                    m = re.match(r'^bg\s+(?:(?:"image[\\/](bg|event|word)[\\/]([^"]+)")|(#\w+))(?:\s*,\s*(.+))?', sline, re.IGNORECASE)
                    if m:
                        flush_chunk(clear_after=True)
                        folder, fname, color, raw_tr = m.groups()
                        folder = folder.lower() if folder else folder
                        tr = normalize_transition(raw_tr)
                        if color:
                            out.append(f'    $ tsuki_solid("{color.lower()}", "{tr}")\n')
                        elif folder == "bg":
                            bname = os.path.splitext(fname)[0].lower()
                            # Optional subtle cinematic beats (strictly gated by persistent.enable_cinematic_motion!)
                            if lbl == "s20" and bname == "cmo_03":
                                out.append("    if persistent.enable_cinematic_motion:\n")
                                out.append("        with hpunch\n")
                                out.append('        $ tsuki_bg("ima_11", "flash_white")\n')
                                out.append(f'    $ tsuki_bg("{bname}", "{tr}")\n')
                            elif lbl == "s65" and bname in ("ima_11b", "ima_13"):
                                out.append("    if persistent.enable_cinematic_motion:\n")
                                out.append(f'        $ tsuki_bg("{bname}", "flash_red")\n')
                                out.append("        with vpunch\n")
                                out.append("    else:\n")
                                out.append(f'        $ tsuki_bg("{bname}", "{tr}")\n')
                            else:
                                out.append(f'    $ tsuki_bg("{bname}", "{tr}")\n')
                        elif folder == "event":
                            cname = os.path.splitext(fname)[0].lower()
                            out.append(f'    $ tsuki_cg("{cname}", "{tr}")\n')
                            if cname == "ark_e01" and lbl == "s65":
                                s65_saw_ark_e01 = True
                                out.append("    if persistent.enable_cinematic_motion:\n")
                                out.append("        with vpunch\n")
                        elif folder == "word":
                            wname = os.path.splitext(fname)[0].lower()
                            out.append(f'    $ tsuki_word_bg("{wname}", "{tr}")\n')
                        continue

                # Monochrome mode (true scene-layer MatrixColor)
                if re.match(r"^monocro\s+(?:off|#[0-9a-fA-F]{6})\b", sline, re.IGNORECASE):
                    flush_chunk(clear_after=False)
                    parts = sline.split()
                    if len(parts) > 1 and parts[1].lower() != "off":
                        out.append(f'    $ tsuki_monocro("{parts[1].lower()}")\n')
                    else:
                        out.append("    $ tsuki_monocro(None)\n")
                    continue

                # Character Standing Sprite (3-slot dynamic engine!)
                if sline.startswith("ld "):
                    m = re.match(r'^ld\s+([lcr]),\s*":[^;]*;image[\\/]tachi[\\/]([^"]+)"(?:\s*,\s*(.+))?', sline, re.IGNORECASE)
                    if m:
                        flush_chunk(clear_after=False)
                        slot, fname, raw_tr = m.groups()
                        tname = os.path.splitext(fname)[0].lower()
                        tr = normalize_transition(raw_tr)
                        out.append(f'    $ tsuki_ld("{slot.lower()}", "{tname}", "{tr}")\n')
                        continue

                # Clear Standing Sprite (3-slot dynamic engine!)
                if sline.startswith("cl "):
                    m = re.match(r"^cl\s+([lcra])(?:\s*,\s*([^;\\@]+))?\s*(?:;.*)?$", sline)
                    if m:
                        flush_chunk(clear_after=False)
                        slot, raw_tr = m.groups()
                        tr = normalize_transition(raw_tr)
                        out.append(f'    $ tsuki_cl("{slot}", "{tr}")\n')
                        continue

                # Scene-skip wrapper in *f labels (keep inner gosub *sXX; drop dead NScripter %1xxx seen flags,
                # since Ren'Py tracks seen scenes natively via renpy.seen_label())
                if _IF_SCENESKIP_RE.match(sline):
                    flush_chunk(clear_after=True)
                    while i < n_lines:
                        nxt = lines[i].strip()
                        i += 1
                        m_gs = re.match(r"^gosub\s+\*([sS][a-zA-Z0-9_]*)\b", nxt)
                        if m_gs:
                            out.append(f"    call {m_gs.group(1).lower()}\n")
                            continue
                        m_mov = _ARITH_BIN_RE.match(nxt)
                        if m_mov and m_mov.group(1) == "mov":
                            dst_raw, rhs_raw = m_mov.group(2), m_mov.group(3)
                            if self._should_emit_write(dst_raw):
                                dst_v = self._track_var(dst_raw)
                                rhs_py = self._track_var(rhs_raw[1:]) if rhs_raw.startswith("%") else rhs_raw
                                out.append(f"    $ {dst_v} = {rhs_py}\n")
                        elif nxt.startswith("*skip"):
                            while i < n_lines and (lines[i].strip() in ("return", "") or lines[i].strip().startswith(";gosub")):
                                i += 1
                            break
                    continue

                if sline.startswith("*skip"):
                    while i < n_lines and (lines[i].strip() in ("return", "") or lines[i].strip().startswith(";gosub")):
                        i += 1
                    continue

                # User Selection Menus (only consume if valid `"choice", *label` pairs exist!)
                if sline.startswith("select ") or sline.startswith("select\t"):
                    saved_i = i
                    sel_lines = [sline]
                    while i < n_lines:
                        prev_code = sel_lines[-1].split(";")[0].strip()
                        nxt_raw = lines[i].strip()
                        if prev_code.endswith(",") or nxt_raw.startswith(('"', "`")):
                            sel_lines.append(nxt_raw)
                            i += 1
                            if not nxt_raw.split(";")[0].strip().endswith(","):
                                break
                        else:
                            break
                    full_select_str = " ".join(sel_lines)
                    choices = [
                        (c1 or c2, cl)
                        for c1, c2, cl in re.findall(r'(?:"([^"]+)"|`([^`]+)`)\s*,\s*\*([a-zA-Z0-9_]+)', full_select_str)
                    ]
                    if choices:
                        flush_chunk(clear_after=True)
                        out.append("    menu:\n")
                        for ctext, clbl in choices:
                            cleaned_ctext = escape_renpy_text(sanitize_text(ctext, apply_zh_fixes=apply_zh_hans_fixes))
                            target_lbl = clbl.strip().lower()
                            out.append(f'        "{cleaned_ctext}":\n')
                            out.append(f"            jump {target_lbl}\n")
                        continue
                    i = saved_i

                # Conditional Jumps (strict NScripter `if <cond> goto *label` so English "If ..." stays dialogue!)
                m_goto = _IF_GOTO_RE.match(sline)
                if m_goto:
                    flush_chunk(clear_after=False)
                    cond_py = self._transpile_condition(m_goto.group(1))
                    tgt = m_goto.group(2).strip().lower()
                    out.append(f"    if {cond_py}:\n")
                    out.append(f"        jump {tgt}\n")
                    continue

                # Unconditional Jumps
                if re.match(r"^goto\s+\*[a-zA-Z0-9_]+", sline):
                    flush_chunk(clear_after=True)
                    tgt = sline.split("*")[-1].strip().split()[0].lower()
                    if tgt in ("title", "title2", "title_tochu"):
                        out.append("    return\n")
                    else:
                        out.append(f"    jump {tgt}\n")
                    continue

                # Subroutine Calls
                if re.match(r"^gosub\s+\*[a-zA-Z0-9_]+", sline):
                    flush_chunk(clear_after=True)
                    tgt = sline.split("*")[-1].strip().split()[0].lower()
                    if tgt == "regard_update":
                        continue
                    if tgt in ("left_phase", "right_phase", "center_phase"):
                        out.append(f"    call tsuki_{tgt}\n")
                    else:
                        out.append(f"    call {tgt}\n")
                    continue

                # Returns (exact lowercase statement only)
                if sline == "return":
                    flush_chunk(clear_after=True)
                    out.append("    return\n")
                    continue

                # Variable Arithmetic Operations (strict `%var` syntax; prune write-only dead local vars!)
                m_bin = _ARITH_BIN_RE.match(sline)
                if m_bin:
                    op_kw, dst_raw, rhs_raw = m_bin.groups()
                    if self._should_emit_write(dst_raw):
                        dst_v = self._track_var(dst_raw)
                        rhs_py = self._track_var(rhs_raw[1:]) if rhs_raw.startswith("%") else rhs_raw
                        op_py = {"mov": "=", "add": "+=", "sub": "-="}[op_kw]
                        out.append(f"    $ {dst_v} {op_py} {rhs_py}\n")
                    continue
                if re.match(r"^mov\s+[$%]", sline):
                    continue

                m_un = _ARITH_UNARY_RE.match(sline)
                if m_un:
                    op_kw, dst_raw = m_un.groups()
                    if self._should_emit_write(dst_raw):
                        dst_v = self._track_var(dst_raw)
                        op_py = "+=" if op_kw == "inc" else "-="
                        out.append(f"    $ {dst_v} {op_py} 1\n")
                    continue

                # Audio - Music & CD Play (strict argument syntax so English "Play with me." never drops!)
                m_bgm = re.match(r'^(mp3loop|mp3|play)\s+("[^"]+"|\S+)\s*(?:;.*)?$', sline)
                if m_bgm:
                    cmd_kw, track_arg = m_bgm.group(1), m_bgm.group(2)
                    t_clean = track_arg.strip('"').strip("'").lower()
                    is_valid_bgm = (
                        cmd_kw in ("mp3loop", "mp3")
                        or track_arg.startswith('"')
                        or t_clean.startswith("*")
                        or t_clean in AUDIO_MAP
                        or re.match(r"^(?:track|bgm|cd|m)?[_-]?0*\d{1,2}$", t_clean)
                    )
                    if is_valid_bgm:
                        flush_chunk(clear_after=False)
                        audio_stem = resolve_audio_stem(track_arg, bgm_cd_offset=self.bgm_cd_offset)
                        out.append(f'    $ tsuki_play_bgm("{audio_stem}")\n')
                        continue

                if sline in ("stop", "playstop"):
                    flush_chunk(clear_after=False)
                    out.append("    stop music fadeout 1.2\n")
                    continue

                # Audio - One-shot & Looping Sound Effects (strict syntax so English "Wave goodbye." never drops!)
                if sline.startswith("waveloop "):
                    m = re.match(r'^waveloop\s+(?:(?:"([^"]+)")|(\w+))\s*(?:;.*)?$', sline)
                    if m:
                        flush_chunk(clear_after=False)
                        audio_stem = resolve_audio_stem(m.group(1) or m.group(2), bgm_cd_offset=self.bgm_cd_offset)
                        out.append(f'    $ tsuki_play_ambient("{audio_stem}")\n')
                        continue

                if sline.startswith("wave "):
                    m = re.match(r'^wave\s+(?:(?:"([^"]+)")|(\w+))\s*(?:;.*)?$', sline)
                    if m:
                        target = m.group(1) or m.group(2)
                        if m.group(1) is not None or target.lower() in AUDIO_MAP or re.match(r"^se_?\d+", target, re.IGNORECASE):
                            flush_chunk(clear_after=False)
                            audio_stem = resolve_audio_stem(target, bgm_cd_offset=self.bgm_cd_offset)
                            out.append(f'    $ tsuki_play_se("{audio_stem}")\n')
                            if lbl == "s65" and s65_saw_ark_e01 and target.lower() in ("se0", "se_01.wav", "se_01"):
                                s65_heartbeat_count += 1
                                if s65_heartbeat_count <= 4:
                                    out.append('    $ tsuki_cinematic_pulse("red")\n')
                            continue

                if sline == "wavestop":
                    flush_chunk(clear_after=False)
                    out.append("    $ tsuki_stop_wave()\n")
                    continue

                # Pauses & Delays (strict numeric/%var syntax so English "Delay ..." never drops!)
                m_wait = re.match(r"^(?:!w(\d+)|(?:waittimer|delay)\s+(\d+|%[a-zA-Z0-9_]+))\s*(?:;.*)?$", sline)
                if m_wait:
                    flush_chunk(clear_after=False)
                    if m_wait.group(1) is not None:
                        ms = int(m_wait.group(1))
                        out.append(f"    $ renpy.pause({round(ms / 1000.0, 2)})\n")
                    else:
                        arg = m_wait.group(2)
                        if arg.startswith("%"):
                            v = self._track_var(arg[1:])
                            out.append(f"    $ renpy.pause(max(0.1, {v} / 1000.0))\n")
                        else:
                            ms = int(arg)
                            out.append(f"    $ renpy.pause({round(ms / 1000.0, 2)})\n")
                    continue

                # Screen Shakes
                if re.match(r"^quakey\s+\d+", sline):
                    flush_chunk(clear_after=False)
                    out.append("    with vpunch\n")
                    continue

                if re.match(r"^quakex\s+\d+", sline):
                    flush_chunk(clear_after=False)
                    out.append("    with hpunch\n")
                    continue

                # Line Break (`br`)
                if sline == "br":
                    if chunk_buf:
                        chunk_buf.append("")
                    else:
                        pending_br_count += 1
                    continue

            # Regular NVL Story Text (respects NScripter `clickstr "」。！？", 2` + `\` + `@` + ONScripter EN backticks)
            ends_page = sline.endswith("\\")
            ends_wait = sline.endswith("@")
            body_raw = line.lstrip(" \t").rstrip()
            if ends_page or ends_wait:
                body_raw = body_raw[:-1]
            while body_raw.endswith("\\") or body_raw.endswith("@"):
                if body_raw.endswith("\\"):
                    ends_page = True
                else:
                    ends_wait = True
                body_raw = body_raw[:-1]

            if self.edition_lang == "en":
                # ONScripter English scripts wrap half-width text in backticks (`...`)
                body_raw = body_raw.replace("`", "")

            stripped_body = body_raw.strip()
            if stripped_body:
                chunk_buf.append(body_raw)
                # NScripter clickstr rule: check sentence-end punctuation AFTER stripping trailing inline `!w`/`!d`/`!s`
                click_check = re.sub(r"(?:![wd]\d+|!s(?:\d+|d))+$", "", stripped_body, flags=re.IGNORECASE).rstrip()
                if not ends_page and not ends_wait and self.edition_lang != "en" and click_check and click_check[-1] in CLICKSTR_CHARS:
                    ends_wait = True

            if ends_page:
                flush_chunk(clear_after=True)
            elif ends_wait:
                flush_chunk(clear_after=False)

        flush_chunk(clear_after=False)
        body_tail = [ln.strip() for ln in out[1:] if ln.strip() and not ln.strip().startswith("#")]
        if not body_tail or not (
            body_tail[-1] == "return"
            or body_tail[-1].startswith("jump ")
        ):
            if next_label and lbl.startswith("f"):
                out.append(f"    jump {next_label}\n")
            elif lbl.startswith("s"):
                out.append("    return\n")
            elif not body_tail:
                out.append("    pass\n")
        out.append("\n")
        return "".join(out)

    def transpile_all(self, max_shard_lines=3200, cancel_event=None, progress_cb=None):
        def _check_cancel():
            if cancel_event is not None and cancel_event.is_set():
                raise InterruptedError("Transpilation cancelled")

        story_dir = os.path.join(self.out_game_dir, "story")
        core_dir = os.path.join(self.out_game_dir, "core")
        os.makedirs(story_dir, exist_ok=True)
        os.makedirs(core_dir, exist_ok=True)

        # Clean stale story shards / compiled bytecode before writing fresh shards
        # so switching between unsharded and sharded layouts never creates duplicate labels.
        for old_fn in os.listdir(story_dir):
            if old_fn.startswith("story_") and old_fn.endswith((".rpy", ".rpyc", ".rpymc")):
                try:
                    os.remove(os.path.join(story_dir, old_fn))
                except OSError:
                    pass

        bucket_order = [
            "story_prologue",
            "story_day01_day03",
            "story_near_routes",
            "story_far_routes",
            "story_branches",
            "story_badends_and_dojos",
        ]
        buckets = {k: [] for k in bucket_order}

        active_labels = [l for l in self.label_order if l not in DEAD_SYSTEM_LABELS]
        next_active_map = {
            active_labels[idx]: (active_labels[idx + 1] if idx + 1 < len(active_labels) else None)
            for idx in range(len(active_labels))
        }

        emitted = 0
        for lbl in active_labels:
            emitted += 1
            if lbl in ("openning", "ending", "s20", "eclipse"):
                buckets["story_prologue"].append(lbl)
            elif lbl.startswith("f"):
                buckets["story_branches"].append(lbl)
            elif lbl.startswith("s5") or lbl == "endofplay":
                buckets["story_badends_and_dojos"].append(lbl)
            else:
                m = re.search(r"\d+", lbl)
                num = int(m.group(0)) if m else 0
                if num <= 60:
                    buckets["story_day01_day03"].append(lbl)
                elif num <= 200:
                    buckets["story_near_routes"].append(lbl)
                else:
                    buckets["story_far_routes"].append(lbl)

        shard_limit = max(500, int(max_shard_lines))
        header_lines = 5
        written_shards = []  # [(fname, label_count, total_lines)]
        labels_done = 0
        total_active = max(1, emitted)
        report_step = max(1, total_active // 20)

        for base_name in bucket_order:
            lbl_list = buckets[base_name]
            if not lbl_list:
                continue
            rendered = []
            for lbl in lbl_list:
                _check_cancel()
                code = self.transpile_block(lbl, self.labels[lbl], next_label=next_active_map.get(lbl))
                rendered.append((lbl, code, code.count("\n")))
                labels_done += 1
                if progress_cb is not None and (labels_done == total_active or labels_done % report_step == 0):
                    progress_cb(labels_done, total_active)

            shards = []
            cur_shard = []
            cur_lines = header_lines
            for item in rendered:
                item_lines = item[2]
                if cur_shard and (cur_lines + item_lines > shard_limit):
                    shards.append(cur_shard)
                    cur_shard = [item]
                    cur_lines = header_lines + item_lines
                else:
                    cur_shard.append(item)
                    cur_lines += item_lines
            if cur_shard:
                shards.append(cur_shard)

            multi = len(shards) > 1
            for s_idx, shard_items in enumerate(shards, 1):
                _check_cancel()
                fname = f"{base_name}_{s_idx:02d}.rpy" if multi else f"{base_name}.rpy"
                fpath = os.path.join(story_dir, fname)
                body = "".join(it[1] for it in shard_items)
                header = (
                    "## ==========================================================================\n"
                    f"## Tsukihime Classic HD NVL Story Module: {fname}\n"
                    f"## Active labels: {len(shard_items)}\n"
                    "## ==========================================================================\n\n"
                )
                content = header + body
                with open(fpath, "w", encoding="utf-8", newline="\n") as out_f:
                    out_f.write(content)
                written_shards.append((fname, len(shard_items), content.count("\n")))

        max_lines_written = max((x[2] for x in written_shards), default=0)
        if not self.quiet:
            print(f"[2/3] Transpiling {emitted} active story labels into {len(written_shards)} NVL shards (max {max_lines_written} lines)...")
            for fname, lcnt, line_cnt in written_shards:
                print(f"      [OK] {fname:32s}: {lcnt:4d} labels ({line_cnt:4d} lines)")

        # Write active local story variables into core/story_variables.rpy
        declared_local_vars = sorted((self.local_variables | ENGINE_REQUIRED_LOCAL_VARS) - BUILTIN_STAGE_VARS)
        vars_path = os.path.join(core_dir, "story_variables.rpy")
        with open(vars_path, "w", encoding="utf-8", newline="\n") as vf:
            vf.write("## ==========================================================================\n")
            vf.write("## Single-Playthrough Story Variables\n")
            vf.write("## (Cross-playthrough progression flags live in core/engine_state.rpy)\n")
            vf.write("## ==========================================================================\n\n")
            vf.write('default phase_bg = ""\n')
            vf.write('default phase_bg_kind = "bg"\n')
            vf.write('default phase_title_a = ""\n')
            vf.write('default phase_title_b = ""\n')
            vf.write("default staffrollwait = 4000\n\n")
            for var in declared_local_vars:
                vf.write(f"default {var} = 0\n")

            vf.write("\ninit -2 python:\n")
            vf.write("    TSUKI_LOCAL_STORY_VARS = (\n")
            for idx in range(0, len(declared_local_vars), 6):
                row = ", ".join(repr(v) for v in declared_local_vars[idx : idx + 6])
                vf.write(f"        {row},\n")
            vf.write("    )\n\n")
            vf.write("    def tsuki_reset_run_state():\n")
            vf.write('        """Reset all single-playthrough affection, route flags, and stage phase vars without touching persistent clears."""\n')
            vf.write("        for k in TSUKI_LOCAL_STORY_VARS:\n")
            vf.write("            setattr(store, k, 0)\n")
            vf.write('        store.phase_bg = ""\n')
            vf.write('        store.phase_bg_kind = "bg"\n')
            vf.write('        store.phase_title_a = ""\n')
            vf.write('        store.phase_title_b = ""\n')
            vf.write("        store.staffrollwait = 4000\n")

        if not self.quiet:
            print(f"[3/3] Wrote {vars_path} ({len(declared_local_vars)} local vars).")
            print("=== Transpilation completed cleanly! ===")
        return {
            "story_files": [x[0] for x in written_shards],
            "shard_stats": written_shards,
            "local_vars_count": len(declared_local_vars),
        }
