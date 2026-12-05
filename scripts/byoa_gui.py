# -*- coding: utf-8 -*-
"""
Blue Glass Engine - Standalone Bilingual BYOA GUI/CLI Importer (BYOA_Importer.exe)
==================================================================================
Zero-Python-dependency graphical importer for legally owned Tsukihime (2000) copies.
Features:
  - Single-folder UX with automatic sibling game/ detection & hard engine-core guard
  - High-DPI safe layout (footer action bar packed bottom-first; never clipped!)
  - Live Chinese / English bilingual toggle (auto-detects OS locale)
  - Embedded Blue Glass Moon window icon
"""

import os
import re
import sys
import io
import glob
import queue
import ctypes
import locale
import threading
import subprocess
import traceback
import webbrowser
import urllib.request
import urllib.error
import json

APP_VERSION = "2.2.0"
OFFICIAL_GITHUB_URL = "https://github.com/En-nagakiro/BlueGlassHD"
OFFICIAL_RELEASES_URL = "https://github.com/En-nagakiro/BlueGlassHD/releases"
OFFICIAL_BILIBILI_URL = "https://space.bilibili.com/1601243445"

if getattr(sys, "frozen", False):
    APP_ROOT = os.path.dirname(os.path.abspath(sys.executable))
    BUNDLE_DIR = getattr(sys, "_MEIPASS", APP_ROOT)
else:
    APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    BUNDLE_DIR = os.path.join(APP_ROOT, "Tsukihime_HD")
    sys.path.insert(0, os.path.join(APP_ROOT, "scripts"))

import byoa_import as imp


def detect_default_lang():
    try:
        if sys.platform == "win32":
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "zh" if (lid & 0xFF) == 0x04 else "en"
    except Exception:
        pass
    try:
        loc = (locale.getlocale()[0] or "").lower()
        if loc.startswith("zh") or "chinese" in loc:
            return "zh"
    except Exception:
        pass
    return "en"


I18N = {
    "zh": {
        "win_title": "月姬 Classic HD · BYOA 资源导入工具",
        "eyebrow": "BLUE GLASS ENGINE  ·  BYOA IMPORTER",
        "heading": "月姬 Classic HD 资源导入工具",
        "subtitle": "选择本地原版《月姬 (2000)》目录，自动完成解包、剧本转译与高清标题合成。",
        "subtitle_android": "选择本地原版《月姬 (2000)》目录，一键导出单文件 .bghd.zip 供安卓壳直接导入。",
        "mode_desktop": "桌面端导入",
        "mode_android": "导出安卓数据包 (.bghd.zip)",
        "src_lbl": "原版《月姬》目录",
        "mob_out_lbl": "导出数据包",
        "browse": "浏览...",
        "save_as": "另存为...",
        "browse_src_title": "选择原版《月姬 (2000)》目录",
        "browse_eng_title": "选择游戏根目录（需包含 game/ui 文件夹）",
        "save_pack_title": "保存安卓数据包 (.bghd.zip)",
        "change_eng": "更改引擎目录",
        "eng_ok_sibling": "●  目标引擎已就绪：同级 game/",
        "eng_ok_path": "●  目标引擎已就绪：{path}",
        "eng_missing": "○  未检测到同级引擎核心（game/ui），请放回解压后的游戏根目录或点击右侧指定",
        "chk_wait_arc": "○  封包：等待选择原版目录",
        "chk_wait_scr": "○  剧本：等待选择原版目录",
        "chk_wait_bgm": "○  原声：等待选择原版目录",
        "arc_missing": "未检测到 arc.nsa / arc.sar 或散装 image 目录",
        "arc_ok": "已识别 {sources}",
        "arc_err": "封包读取失败：{err}",
        "scr_missing": "未检测到 0.txt 或 nscript.dat",
        "scr_ok": "{src}（{lang} / {enc}）",
        "bgm_missing": "未检测到原声音乐（可正常运行但无 BGM）",
        "bgm_ok": "已检测到 {n} / 10 首原声曲目",
        "qual_title": "画质模式",
        "qual_fast": "极速模式（纯 CPU，约 10 秒完成，兼容所有电脑，推荐）",
        "qual_hd": "AI 4× 超分模式（需 Vulkan 独显，耗时数分钟 · {hint}）",
        "hd_ready": "已检测到 Vulkan 超分工具",
        "hd_fallback": "未检测到工具（放入 tools/realesrgan/ 后可用）",
        "mob_qual_title": "安卓数据包配置（自动转码 OGG 原声与 320×240 缩略图）",
        "mob_1x": "1× 标准版（640×480 WebP + OGG，约 60 MB，流畅低显存，推荐）",
        "mob_2x": "2× 高清版（1280×960 上限，约 90–110 MB · {hint}）",
        "mob_2x_ai": "Vulkan AI 4×→2× 下采样",
        "mob_2x_cpu": "CPU LANCZOS 2×，放 tools/realesrgan/ 可启用 AI",
        "mob_fonts": "附带可选中文字库（霞鹜文楷 + 思源黑体，约 +21 MB）",
        "mob_fonts_miss": "附带可选中文字库（未检测到同级 game/fonts/，将仅使用安卓壳内置字体）",
        "status_init": "请选择包含 arc.nsa 与 0.txt / nscript.dat 的原版目录。",
        "status_no_eng": "未检测到引擎核心目录（game/ui），请先确认本工具位于游戏根目录。",
        "status_no_out": "请指定有效的 .bghd.zip 导出文件路径。",
        "status_ready": "检测通过，点击右下角「开始导入」即可自动完成配置。",
        "status_ready_android": "检测通过，点击右下角「导出安卓包」即可生成单文件 .bghd.zip。",
        "status_running": "正在导入并构建本地运行资产，请稍候...",
        "status_running_android": "正在转码 OGG、生成缩略图并打包 RPA-3.0，请稍候...",
        "status_done": "导入完成，点击右下角「启动游戏」即可开始游玩。",
        "status_done_android": "导出完成！将该 .bghd.zip 传至手机并在安卓壳内选择导入即可。",
        "status_fail": "操作失败，请查看上方日志定位原因。",
        "btn_start": "开始导入",
        "btn_export": "导出安卓包",
        "btn_play": "启动游戏",
        "btn_open_dir": "打开所在文件夹",
        "footer_note": f"v{APP_VERSION} · 永久免费开源，谨防付费倒卖",
        "link_github": "GitHub",
        "link_bili": "B站主页",
        "link_update": "检查更新",
        "upd_checking": "检查中...",
        "upd_latest": "已是最新 ({v})",
        "upd_avail": "有新版 {v}",
        "upd_none": "暂无公开发布",
        "upd_err": "检查失败",
        "dlg_no_eng_t": "缺少引擎目录",
        "dlg_no_eng_m": "未检测到引擎核心（game/ui），请将本工具放回解压后的游戏根目录再运行。",
        "dlg_bad_src_t": "目录无效",
        "dlg_bad_src_m": "请选择有效的原版《月姬 (2000)》目录。",
        "dlg_bad_out_t": "导出路径无效",
        "dlg_bad_out_m": "请先指定有效的 .bghd.zip 保存路径。",
        "dlg_launch_t": "提示",
        "dlg_launch_m": "导入已完成，直接双击同目录下的 BlueGlassHD.exe 即可启动。",
        "dlg_android_done_t": "安卓数据包导出完成",
        "dlg_android_done_m": (
            "已生成单文件便携数据包：\n{name}（{mb:.1f} MB）\n\n"
            "接下来在手机端导入：\n"
            "1. 将此 .bghd.zip 复制到安卓手机（如 Download 目录）。\n"
            "2. 打开安卓端《月姬 Classic HD》壳应用，点击「选择数据包」选中该文件即可。\n\n"
            "提示：可点击右下角「打开所在文件夹」快速定位文件。"
        ),
        "lang_names": {"zh_hans": "简体中文", "zh_hant": "繁体中文", "ja": "日文原版", "en": "英文版"},
    },
    "en": {
        "win_title": "Tsukihime Classic HD · BYOA Asset Importer",
        "eyebrow": "BLUE GLASS ENGINE  ·  BYOA IMPORTER",
        "heading": "Tsukihime Classic HD Asset Importer",
        "subtitle": "Select your local Tsukihime (2000) folder to extract art, transpile script, and build HD title assets.",
        "subtitle_android": "Select your Tsukihime (2000) folder to export one portable .bghd.zip pack for the Android shell APK.",
        "mode_desktop": "Desktop Import",
        "mode_android": "Export Android Pack (.bghd.zip)",
        "src_lbl": "Tsukihime Folder",
        "mob_out_lbl": "Output Pack",
        "browse": "Browse...",
        "save_as": "Save As...",
        "browse_src_title": "Select Your Tsukihime (2000) Directory",
        "browse_eng_title": "Select Game Root Folder (containing game/ui)",
        "save_pack_title": "Save Android Mobile Pack (.bghd.zip)",
        "change_eng": "Change Target",
        "eng_ok_sibling": "●  Engine target ready: sibling game/",
        "eng_ok_path": "●  Engine target ready: {path}",
        "eng_missing": "○  Engine core (game/ui) not found beside importer. Place it in the game root or pick target.",
        "chk_wait_arc": "○  Archive: waiting for source folder",
        "chk_wait_scr": "○  Script: waiting for source folder",
        "chk_wait_bgm": "○  Audio: waiting for source folder",
        "arc_missing": "No arc.nsa / arc.sar archive or image/ folder found",
        "arc_ok": "Detected {sources}",
        "arc_err": "Archive read error: {err}",
        "scr_missing": "No 0.txt or nscript.dat script found",
        "scr_ok": "{src} ({lang} / {enc})",
        "bgm_missing": "No BGM tracks found (game still runs without music)",
        "bgm_ok": "Detected {n} / 10 soundtrack tracks",
        "qual_title": "Visual Mode",
        "qual_fast": "Fast Mode (CPU WebP, ~10 sec, works on all PCs, Recommended)",
        "qual_hd": "AI 4x Upscale (Vulkan GPU, several minutes · {hint})",
        "hd_ready": "Vulkan upscaler detected",
        "hd_fallback": "Not installed (place under tools/realesrgan/ to enable)",
        "mob_qual_title": "Android Pack Options (Auto OGG Vorbis + 320x240 Thumbnails)",
        "mob_1x": "1x Standard (640x480 WebP + OGG, ~60 MB, low VRAM, Recommended)",
        "mob_2x": "2x Mobile HD (1280x960 cap, ~90-110 MB · {hint})",
        "mob_2x_ai": "Vulkan AI 4x->2x downsample",
        "mob_2x_cpu": "CPU LANCZOS 2x; add tools/realesrgan/ for AI",
        "mob_fonts": "Include optional CJK fonts (LXGW WenKai + Noto Sans SC, ~+21 MB)",
        "mob_fonts_miss": "Include optional CJK fonts (sibling game/fonts/ not found; shell base fonts only)",
        "status_init": "Select a Tsukihime (2000) folder containing arc.nsa and 0.txt / nscript.dat.",
        "status_no_eng": "Engine core (game/ui) not detected. Keep this tool inside the unzipped game root.",
        "status_no_out": "Please specify a valid .bghd.zip output file path.",
        "status_ready": "Verification passed. Click 'Start Import' below to begin.",
        "status_ready_android": "Verification passed. Click 'Export Android Pack' to build one .bghd.zip file.",
        "status_running": "Importing and building local runtime assets, please wait...",
        "status_running_android": "Encoding OGG audio, generating thumbnails & packing RPA-3.0...",
        "status_done": "Import complete! Click 'Launch Game' below to play.",
        "status_done_android": "Export complete! Transfer the .bghd.zip to your phone and select it inside the Android app.",
        "status_fail": "Operation failed. Check the log above for details.",
        "btn_start": "Start Import",
        "btn_export": "Export Android Pack",
        "btn_play": "Launch Game",
        "btn_open_dir": "Open Output Folder",
        "footer_note": f"v{APP_VERSION} · Free & open-source · Beware of paid resellers",
        "link_github": "GitHub",
        "link_bili": "Bilibili",
        "link_update": "Check Updates",
        "upd_checking": "Checking...",
        "upd_latest": "Up to date ({v})",
        "upd_avail": "New: {v}",
        "upd_none": "No public release",
        "upd_err": "Check failed",
        "dlg_no_eng_t": "Missing Engine Directory",
        "dlg_no_eng_m": "Engine core (game/ui) not found. Move BYOA_Importer.exe back into the unzipped game root.",
        "dlg_bad_src_t": "Invalid Folder",
        "dlg_bad_src_m": "Please select a valid Tsukihime (2000) installation folder.",
        "dlg_bad_out_t": "Invalid Output Path",
        "dlg_bad_out_m": "Please specify a valid output path ending in .bghd.zip.",
        "dlg_launch_t": "Ready",
        "dlg_launch_m": "Import complete. Double-click BlueGlassHD.exe in this folder to start.",
        "dlg_android_done_t": "Android Pack Exported",
        "dlg_android_done_m": (
            "Portable mobile pack created:\n{name} ({mb:.1f} MB)\n\n"
            "Next steps on your Android device:\n"
            "1. Copy this single .bghd.zip file to your phone (e.g., Download folder).\n"
            "2. Open Blue Glass Engine on Android and tap 'Select Pack (.bghd.zip)' to import.\n\n"
            "Tip: Click 'Open Output Folder' below to locate the file."
        ),
        "lang_names": {"zh_hans": "Simplified Chinese", "zh_hant": "Traditional Chinese", "ja": "Japanese", "en": "English"},
    },
}


def clean_user_path(raw):
    """Strip surrounding whitespace and paired quotes (e.g. from Windows 'Copy as path')."""
    s = (raw or "").strip()
    while len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1].strip()
    return s


def is_valid_engine_dir(path):
    """Verify target directory contains the real open-source engine core (game/ui + game/core)."""
    if not path or not os.path.isdir(path):
        return False
    return (
        os.path.isdir(os.path.join(path, "game", "ui"))
        and os.path.isdir(os.path.join(path, "game", "core"))
    )


def detect_engine_dir():
    """Auto-locate engine root: flat release folder first (game/ beside exe), then dev Tsukihime_HD/."""
    for cand in (
        APP_ROOT,
        os.path.join(APP_ROOT, "Tsukihime_HD"),
        os.path.dirname(APP_ROOT),
    ):
        if is_valid_engine_dir(cand):
            return os.path.abspath(cand)
    return ""


def detect_game_launcher(engine_dir):
    """Locate runnable player executable (flat BlueGlassHD.exe first, then dev SDK renpy.exe)."""
    if not engine_dir:
        return None
    for exe_name in ("BlueGlassHD.exe", "Tsukihime_HD.exe"):
        for base in (engine_dir, APP_ROOT):
            cand = os.path.join(base, exe_name)
            if os.path.isfile(cand):
                return [cand]

    # Dev SDK fallback: RENPY_SDK env var -> 8.6.x -> 8.x (sorted highest version first)
    env_sdk = os.environ.get("RENPY_SDK", "").strip()
    if env_sdk:
        env_exe = os.path.join(env_sdk, "renpy.exe")
        if os.path.isfile(env_exe):
            return [os.path.abspath(env_exe), engine_dir]

    def _ver_key(path):
        m = re.search(r"renpy-(\d+)\.(\d+)\.(\d+)-sdk", os.path.basename(path))
        return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)

    search_roots = [
        os.path.join("A:\\", "tools"),
        os.path.join(APP_ROOT, "tools", "renpy_sdk"),
        os.path.join(os.path.dirname(engine_dir), "tools", "renpy_sdk"),
    ]
    for pat in ("renpy-8.6.*-sdk", "renpy-8.*-sdk"):
        matches = []
        for sr in search_roots:
            if not os.path.isdir(sr):
                continue
            for cand in glob.glob(os.path.join(sr, pat)):
                exe = os.path.join(cand, "renpy.exe")
                if os.path.isfile(exe):
                    matches.append((cand, os.path.abspath(exe)))
        if matches:
            matches.sort(key=lambda item: _ver_key(item[0]), reverse=True)
            return [matches[0][1], engine_dir]
    return None


def inspect_source_dir(src_dir, lang="zh"):
    """Read-only quick pre-check of a candidate Tsukihime (2000) directory."""
    src_dir = clean_user_path(src_dir)
    tr = I18N[lang]
    result = {
        "valid": False,
        "archive_ok": False,
        "archive_msg": tr["arc_missing"],
        "script_ok": False,
        "script_msg": tr["scr_missing"],
        "bgm_count": 0,
        "bgm_msg": tr["bgm_missing"],
    }
    if not src_dir or not os.path.isdir(src_dir):
        return result

    vfs = None
    try:
        vfs = imp.NScripterVFS(src_dir)
        if vfs.entries:
            result["archive_ok"] = True
            result["archive_msg"] = tr["arc_ok"].format(sources=", ".join(vfs.mounted_sources))
    except Exception as e:
        result["archive_msg"] = tr["arc_err"].format(err=e)

    try:
        _, enc, slang, s_src = imp.discover_and_decode_script(src_dir)
        result["script_ok"] = True
        result["script_msg"] = tr["scr_ok"].format(
            src=s_src, lang=tr["lang_names"].get(slang, slang), enc=enc
        )
    except Exception:
        pass

    found = set()
    bgm_re = re.compile(r"^(?:track|bgm|cd|m)?[_-]?0*(\d{1,2})$")
    if vfs is not None:
        for v_pref in ("bgm/", "cd/", "music/", "audio/", "sound/"):
            for key in vfs.list_prefix(v_pref):
                ext = os.path.splitext(key)[1].lower()
                if ext not in (".wav", ".flac", ".ogg", ".mp3"):
                    continue
                m = bgm_re.match(os.path.splitext(os.path.basename(key))[0].lower())
                if m and 1 <= int(m.group(1)) <= 12:
                    found.add(int(m.group(1)))

    for fn in os.listdir(src_dir):
        full = os.path.join(src_dir, fn)
        if os.path.isfile(full):
            ext = os.path.splitext(fn)[1].lower()
            if ext in (".wav", ".flac", ".ogg", ".mp3"):
                m = bgm_re.match(os.path.splitext(fn)[0].lower())
                if m and 1 <= int(m.group(1)) <= 12:
                    found.add(int(m.group(1)))
        elif fn.lower() in ("bgm", "cd", "music", "audio", "sound") and os.path.isdir(full):
            for r_dir, _, fnames in os.walk(full):
                for sub_fn in fnames:
                    ext = os.path.splitext(sub_fn)[1].lower()
                    if ext in (".wav", ".flac", ".ogg", ".mp3"):
                        m = bgm_re.match(os.path.splitext(sub_fn)[0].lower())
                        if m and 1 <= int(m.group(1)) <= 12:
                            found.add(int(m.group(1)))
    bgm_n = min(10, len(found))
    result["bgm_count"] = bgm_n
    if bgm_n > 0:
        result["bgm_msg"] = tr["bgm_ok"].format(n=bgm_n)

    result["valid"] = bool(result["archive_ok"] and result["script_ok"])
    return result


class _StreamQueueWriter(io.TextIOBase):
    def __init__(self, q):
        self.q = q
        self._buf = ""

    def write(self, s):
        if not s:
            return 0
        self._buf += s
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            self.q.put(("log", line))
        return len(s)

    def flush(self):
        if self._buf:
            self.q.put(("log", self._buf))
            self._buf = ""


def launch_gui():
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    BG_MAIN = "#121822"
    BG_CARD = "#1b2433"
    BG_INPUT = "#0f151e"
    BORDER = "#2d3b50"
    FG_PRI = "#eef4fa"
    FG_SEC = "#93a5bb"
    ACCENT = "#8ab8e6"
    MINT = "#7ce0be"
    ROSE = "#e89ca8"
    GOLD = "#dec894"

    state = {
        "lang": detect_default_lang(),
        "mode": "desktop",  # "desktop" | "android"
        "active": False,
        "imported": False,
        "failed": False,
        "last_pack_path": "",
    }

    def T(key):
        return I18N[state["lang"]][key]

    root = tk.Tk()
    root.title(T("win_title"))
    root.configure(bg=BG_MAIN)

    engine_dir_init = detect_engine_dir()
    for ico_cand in (
        os.path.join(BUNDLE_DIR, "icon.ico"),
        os.path.join(engine_dir_init, "icon.ico") if engine_dir_init else "",
        os.path.join(APP_ROOT, "icon.ico"),
    ):
        if ico_cand and os.path.isfile(ico_cand):
            try:
                root.iconbitmap(ico_cand)
                break
            except Exception:
                pass

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(
        "Mist.Horizontal.TProgressbar",
        troughcolor=BG_INPUT,
        background=ACCENT,
        bordercolor=BORDER,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        thickness=9,
    )

    ui_font = ("Microsoft YaHei UI", 10)
    ui_bold = ("Microsoft YaHei UI", 10, "bold")
    ui_title = ("Microsoft YaHei UI", 14, "bold")
    ui_small = ("Microsoft YaHei UI", 9)
    mono_font = ("Consolas", 9)

    src_var = tk.StringVar(value="")
    tgt_var = tk.StringVar(value=engine_dir_init)
    mob_out_var = tk.StringVar(value=os.path.join(APP_ROOT, "BlueGlassHD_Mobile_Pack.bghd.zip"))
    qual_var = tk.StringVar(value="fast")
    mob_scale_var = tk.StringVar(value="1x")
    extra_fonts_var = tk.BooleanVar(value=False)
    status_var = tk.StringVar(value=T("status_init"))

    msg_q = queue.Queue()
    esrgan_exe, _ = imp._find_realesrgan()
    avail_opt_fonts = imp.list_available_optional_fonts(engine_dir_init)

    # --- Header + Top-Right Bilingual Switcher (中文 | EN) ---
    hdr = tk.Frame(root, bg=BG_MAIN, padx=24, pady=12)
    hdr.pack(side="top", fill="x")

    hdr_top = tk.Frame(hdr, bg=BG_MAIN)
    hdr_top.pack(fill="x")
    lbl_eye = tk.Label(hdr_top, text=T("eyebrow"), font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_MAIN)
    lbl_eye.pack(side="left", anchor="w")

    lang_box = tk.Frame(hdr_top, bg=BG_INPUT, highlightbackground=BORDER, highlightthickness=1, padx=2, pady=2)
    lang_box.pack(side="right")

    lbl_heading = tk.Label(hdr, text=T("heading"), font=ui_title, fg=FG_PRI, bg=BG_MAIN)
    lbl_heading.pack(anchor="w", pady=(2, 1))
    lbl_sub = tk.Label(hdr, text=T("subtitle"), font=ui_small, fg=FG_SEC, bg=BG_MAIN)
    lbl_sub.pack(anchor="w")

    # --- Segmented Mode Switcher: Desktop Import | Export Android Pack (.bghd.zip) ---
    mode_wrap = tk.Frame(root, bg=BG_MAIN, padx=24)
    mode_wrap.pack(side="top", fill="x", pady=(0, 8))
    mode_bar = tk.Frame(mode_wrap, bg=BG_INPUT, highlightbackground=BORDER, highlightthickness=1, padx=3, pady=3)
    mode_bar.pack(side="left")

    btn_mode_desk = tk.Button(
        mode_bar, text=T("mode_desktop"), font=ui_bold, relief="flat", padx=16, pady=4, cursor="hand2",
        activebackground="#3a71a8", activeforeground="#ffffff",
    )
    btn_mode_desk.pack(side="left", padx=(0, 3))
    btn_mode_and = tk.Button(
        mode_bar, text=T("mode_android"), font=ui_bold, relief="flat", padx=16, pady=4, cursor="hand2",
        activebackground="#3a71a8", activeforeground="#ffffff",
    )
    btn_mode_and.pack(side="left")

    # --- FOOTER PACKED BOTTOM-FIRST (GUARANTEED ALWAYS VISIBLE AT ANY DPI!) ---
    ftr_wrap = tk.Frame(root, bg="#161f2d")
    ftr_wrap.pack(side="bottom", fill="x")
    tk.Frame(ftr_wrap, bg=BORDER, height=1).pack(fill="x")
    ftr = tk.Frame(ftr_wrap, bg="#161f2d", padx=24, pady=12)
    ftr.pack(fill="x")

    ftr_left = tk.Frame(ftr, bg="#161f2d")
    ftr_left.pack(side="left")

    lbl_footer = tk.Label(ftr_left, text=T("footer_note"), font=ui_small, fg=FG_SEC, bg="#161f2d", anchor="w")
    lbl_footer.pack(anchor="w")

    ftr_links = tk.Frame(ftr_left, bg="#161f2d")
    ftr_links.pack(anchor="w", pady=(2, 0))

    btn_link_gh = tk.Button(
        ftr_links, text=T("link_github"), font=ui_small, fg=ACCENT, bg="#161f2d",
        activebackground="#161f2d", activeforeground="#ffffff", relief="flat", bd=0,
        padx=0, pady=0, cursor="hand2", command=lambda: webbrowser.open(OFFICIAL_GITHUB_URL),
    )
    btn_link_gh.pack(side="left")
    tk.Label(ftr_links, text="  ·  ", font=ui_small, fg="#516278", bg="#161f2d").pack(side="left")
    btn_link_bili = tk.Button(
        ftr_links, text=T("link_bili"), font=ui_small, fg=ACCENT, bg="#161f2d",
        activebackground="#161f2d", activeforeground="#ffffff", relief="flat", bd=0,
        padx=0, pady=0, cursor="hand2", command=lambda: webbrowser.open(OFFICIAL_BILIBILI_URL),
    )
    btn_link_bili.pack(side="left")
    tk.Label(ftr_links, text="  ·  ", font=ui_small, fg="#516278", bg="#161f2d").pack(side="left")

    upd_state = {"busy": False, "kind": "idle", "ver": "", "url": OFFICIAL_RELEASES_URL}

    def _parse_ver(v):
        nums = [int(x) for x in re.findall(r"\d+", str(v))]
        while len(nums) < 3:
            nums.append(0)
        return tuple(nums[:3])

    def _refresh_upd_button():
        if upd_state["busy"]:
            btn_link_upd.config(text=T("upd_checking"), fg=FG_SEC, command=on_check_update)
            return
        st_k = upd_state["kind"]
        ver_s = upd_state["ver"]
        u_url = upd_state["url"]
        if st_k == "avail":
            btn_link_upd.config(
                text=T("upd_avail").format(v=ver_s), fg=GOLD,
                command=lambda u=u_url: webbrowser.open(u),
            )
        elif st_k == "latest":
            btn_link_upd.config(text=T("upd_latest").format(v=ver_s), fg=MINT, command=on_check_update)
        elif st_k == "none":
            btn_link_upd.config(text=T("upd_none"), fg=FG_SEC, command=on_check_update)
        elif st_k == "err":
            btn_link_upd.config(text=T("upd_err"), fg=ROSE, command=on_check_update)
        else:
            btn_link_upd.config(text=T("link_update"), fg=FG_SEC, command=on_check_update)

    def on_check_update():
        if upd_state["busy"]:
            return
        upd_state["busy"] = True
        _refresh_upd_button()

        def _check_worker():
            latest = None
            target = OFFICIAL_RELEASES_URL
            got_404 = False
            try:
                req = urllib.request.Request(
                    OFFICIAL_RELEASES_URL + "/latest",
                    headers={"User-Agent": f"BlueGlassHD/{APP_VERSION}"},
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    final_url = resp.geturl()
                    m = re.search(r"/releases/tag/([^/?#]+)", final_url)
                    if m:
                        latest = m.group(1)
                        target = final_url
            except urllib.error.HTTPError as he:
                if he.code == 404:
                    got_404 = True
            except Exception:
                pass

            if not latest and not got_404:
                try:
                    req2 = urllib.request.Request(
                        "https://api.github.com/repos/En-nagakiro/BlueGlassHD/releases/latest",
                        headers={"User-Agent": f"BlueGlassHD/{APP_VERSION}", "Accept": "application/vnd.github+json"},
                    )
                    with urllib.request.urlopen(req2, timeout=5) as resp2:
                        data = json.loads(resp2.read().decode("utf-8", errors="replace"))
                        latest = (data.get("tag_name") or "").strip()
                        target = data.get("html_url") or OFFICIAL_RELEASES_URL
                except urllib.error.HTTPError as he2:
                    if he2.code == 404:
                        got_404 = True
                except Exception:
                    pass

            if latest:
                if _parse_ver(latest) > _parse_ver(APP_VERSION):
                    msg_q.put(("upd", ("avail", latest, target)))
                else:
                    msg_q.put(("upd", ("latest", latest, target)))
            elif got_404:
                msg_q.put(("upd", ("none", "", OFFICIAL_RELEASES_URL)))
            else:
                msg_q.put(("upd", ("err", "", OFFICIAL_RELEASES_URL)))

        threading.Thread(target=_check_worker, daemon=True).start()

    btn_link_upd = tk.Button(
        ftr_links, text=T("link_update"), font=ui_small, fg=FG_SEC, bg="#161f2d",
        activebackground="#161f2d", activeforeground="#ffffff", relief="flat", bd=0,
        padx=0, pady=0, cursor="hand2", command=on_check_update,
    )
    btn_link_upd.pack(side="left")

    def on_launch_game():
        if state["mode"] == "android":
            p = state.get("last_pack_path") or clean_user_path(mob_out_var.get())
            if p and os.path.isfile(p):
                if sys.platform == "win32":
                    subprocess.Popen(["explorer", "/select,", os.path.normpath(p)])
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", "-R", p])
                else:
                    subprocess.Popen(["xdg-open", os.path.dirname(p)])
            elif p and os.path.isdir(os.path.dirname(p)):
                if sys.platform == "win32":
                    subprocess.Popen(["explorer", os.path.dirname(p)])
            return
        cmd = detect_game_launcher(clean_user_path(tgt_var.get()))
        if not cmd:
            messagebox.showinfo(T("dlg_launch_t"), T("dlg_launch_m"))
            return
        subprocess.Popen(cmd)
        root.destroy()

    btn_play = tk.Button(
        ftr, text=T("btn_play"), font=ui_bold,
        bg="#234942", fg="#e6fff6", disabledforeground="#627874",
        activebackground="#2f6258", activeforeground="#ffffff",
        relief="flat", padx=20, pady=7, cursor="hand2", state="disabled",
        command=on_launch_game,
    )
    btn_play.pack(side="right", padx=(10, 0))

    # --- Card 1: Single-Folder Source Picker + Auto-Detected Engine Status ---
    c1 = tk.Frame(root, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=16, pady=12)
    c1.pack(side="top", fill="x", padx=24, pady=(0, 10))
    c1.columnconfigure(1, weight=1)

    lbl_src = tk.Label(c1, text=T("src_lbl"), font=ui_bold, fg=FG_PRI, bg=BG_CARD, width=14, anchor="w")
    lbl_src.grid(row=0, column=0, sticky="w", pady=2)
    ent_src = tk.Entry(
        c1, textvariable=src_var, font=ui_font, bg=BG_INPUT, fg=FG_PRI,
        insertbackground=FG_PRI, relief="flat", highlightbackground=BORDER, highlightthickness=1,
    )
    ent_src.grid(row=0, column=1, sticky="ew", padx=(8, 10), pady=2, ipady=4)

    chk_labels = {}
    btn_start_ref = {"btn": None}

    def _normalize_pack_out_path(raw_out):
        p = clean_user_path(raw_out)
        if not p:
            return ""
        if os.path.isdir(p):
            p = os.path.join(p, "BlueGlassHD_Mobile_Pack.bghd.zip")
        elif p.lower().endswith(".bghd"):
            p = p + ".zip"
        elif not p.lower().endswith(".zip"):
            p = p + ".bghd.zip"
        return os.path.normpath(p)

    def _refresh_optional_fonts_ui():
        nonlocal avail_opt_fonts
        avail_opt_fonts = imp.list_available_optional_fonts(clean_user_path(tgt_var.get()) or APP_ROOT)
        has_fonts = bool(avail_opt_fonts)
        if not has_fonts:
            extra_fonts_var.set(False)
        chk_extra_fonts.config(
            text=(T("mob_fonts") if has_fonts else T("mob_fonts_miss")),
            fg=(FG_PRI if has_fonts else FG_SEC),
            state=("disabled" if (state["active"] or not has_fonts) else "normal"),
        )

    def update_ready_state():
        is_android = (state["mode"] == "android")
        eng_path = clean_user_path(tgt_var.get())
        eng_ok = is_valid_engine_dir(eng_path)
        if eng_ok:
            if os.path.abspath(eng_path) == os.path.abspath(APP_ROOT):
                eng_lbl.config(text=T("eng_ok_sibling"), fg=MINT)
            else:
                eng_lbl.config(text=T("eng_ok_path").format(path=eng_path), fg=MINT)
        else:
            eng_lbl.config(text=T("eng_missing"), fg=ROSE)

        out_pack = clean_user_path(mob_out_var.get())
        out_ok = bool(out_pack)

        raw_src = clean_user_path(src_var.get())
        if not raw_src:
            chk_labels["archive"].config(text=T("chk_wait_arc"), fg=FG_SEC)
            chk_labels["script"].config(text=T("chk_wait_scr"), fg=FG_SEC)
            chk_labels["bgm"].config(text=T("chk_wait_bgm"), fg=FG_SEC)
            info = {"valid": False}
        else:
            info = inspect_source_dir(raw_src, lang=state["lang"])
            chk_labels["archive"].config(
                text=("●  " if info["archive_ok"] else "○  ") + info["archive_msg"],
                fg=(MINT if info["archive_ok"] else FG_SEC),
            )
            chk_labels["script"].config(
                text=("●  " if info["script_ok"] else "○  ") + info["script_msg"],
                fg=(MINT if info["script_ok"] else FG_SEC),
            )
            chk_labels["bgm"].config(
                text=("●  " if info["bgm_count"] > 0 else "○  ") + info["bgm_msg"],
                fg=(MINT if info["bgm_count"] >= 10 else (GOLD if info["bgm_count"] > 0 else FG_SEC)),
            )

        if not state["active"] and btn_start_ref["btn"] is not None:
            can_go = bool(out_ok and info["valid"]) if is_android else bool(eng_ok and info["valid"])
            btn_start_ref["btn"].config(
                state=("normal" if can_go else "disabled"),
                bg=("#2e5d8c" if can_go else "#223042"),
            )
            if not state["imported"] and not state["failed"]:
                if is_android:
                    if not info["valid"]:
                        status_var.set(T("status_init"))
                    elif not out_ok:
                        status_var.set(T("status_no_out"))
                    else:
                        status_var.set(T("status_ready_android"))
                else:
                    if not eng_ok:
                        status_var.set(T("status_no_eng"))
                    elif info["valid"]:
                        status_var.set(T("status_ready"))
                    else:
                        status_var.set(T("status_init"))

    def browse_src():
        d = filedialog.askdirectory(title=T("browse_src_title"))
        if d:
            state["imported"] = False
            state["failed"] = False
            # src_var write trace invokes update_ready_state() automatically (avoid double scan)
            src_var.set(os.path.normpath(d))

    def browse_eng():
        d = filedialog.askdirectory(title=T("browse_eng_title"), initialdir=tgt_var.get() or APP_ROOT)
        if d:
            tgt_var.set(os.path.normpath(d))
            _refresh_optional_fonts_ui()
            update_ready_state()

    def browse_mob_out():
        cur = clean_user_path(mob_out_var.get())
        init_dir = os.path.dirname(cur) if cur and os.path.isdir(os.path.dirname(cur)) else APP_ROOT
        init_file = os.path.basename(cur) if cur else "BlueGlassHD_Mobile_Pack.bghd.zip"
        p = filedialog.asksaveasfilename(
            title=T("save_pack_title"),
            initialdir=init_dir,
            initialfile=init_file,
            defaultextension=".bghd.zip",
            filetypes=[("Blue Glass Android Pack", "*.bghd.zip"), ("ZIP Archive", "*.zip")],
        )
        if p:
            state["imported"] = False
            state["failed"] = False
            mob_out_var.set(_normalize_pack_out_path(p))

    btn_b_src = tk.Button(
        c1, text=T("browse"), font=ui_small, width=9, bg="#263448", fg=FG_PRI,
        activebackground="#334660", activeforeground="#ffffff",
        relief="flat", padx=8, pady=4, cursor="hand2", command=browse_src,
    )
    btn_b_src.grid(row=0, column=2, pady=2)

    chk_box = tk.Frame(c1, bg=BG_INPUT, padx=12, pady=7, highlightbackground=BORDER, highlightthickness=1)
    chk_box.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 6))
    for key, tkey in (("archive", "chk_wait_arc"), ("script", "chk_wait_scr"), ("bgm", "chk_wait_bgm")):
        lbl = tk.Label(chk_box, text=T(tkey), font=ui_small, fg=FG_SEC, bg=BG_INPUT, anchor="w")
        lbl.pack(fill="x", pady=1)
        chk_labels[key] = lbl

    # Desktop target status row (row 2 when mode == "desktop")
    eng_row = tk.Frame(c1, bg=BG_CARD)
    eng_row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(2, 0))
    eng_lbl = tk.Label(eng_row, text="", font=ui_small, fg=MINT, bg=BG_CARD, anchor="w")
    eng_lbl.pack(side="left", fill="x", expand=True)
    btn_b_eng = tk.Button(
        eng_row, text=T("change_eng"), font=ui_small, bg=BG_CARD, fg=FG_SEC,
        activebackground=BG_CARD, activeforeground=FG_PRI, relief="flat", cursor="hand2", command=browse_eng,
    )
    btn_b_eng.pack(side="right")

    # Android output pack path row (row 2 when mode == "android")
    mob_out_row = tk.Frame(c1, bg=BG_CARD)
    mob_out_row.columnconfigure(1, weight=1)
    lbl_mob_out = tk.Label(mob_out_row, text=T("mob_out_lbl"), font=ui_bold, fg=FG_PRI, bg=BG_CARD, width=14, anchor="w")
    lbl_mob_out.grid(row=0, column=0, sticky="w", pady=2)
    ent_mob_out = tk.Entry(
        mob_out_row, textvariable=mob_out_var, font=ui_font, bg=BG_INPUT, fg=FG_PRI,
        insertbackground=FG_PRI, relief="flat", highlightbackground=BORDER, highlightthickness=1,
    )
    ent_mob_out.grid(row=0, column=1, sticky="ew", padx=(8, 10), pady=2, ipady=4)
    btn_b_mob_out = tk.Button(
        mob_out_row, text=T("save_as"), font=ui_small, width=9, bg="#263448", fg=FG_PRI,
        activebackground="#334660", activeforeground="#ffffff",
        relief="flat", padx=8, pady=4, cursor="hand2", command=browse_mob_out,
    )
    btn_b_mob_out.grid(row=0, column=2, pady=2)

    src_var.trace_add("write", lambda *_: update_ready_state())
    mob_out_var.trace_add("write", lambda *_: update_ready_state())

    # --- Card 2: Mode-Specific Quality & Options ---
    c2 = tk.Frame(root, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=16, pady=10)
    c2.pack(side="top", fill="x", padx=24, pady=(0, 10))
    lbl_qual = tk.Label(c2, text=T("qual_title"), font=ui_bold, fg=FG_PRI, bg=BG_CARD)
    lbl_qual.pack(anchor="w", pady=(0, 4))

    desk_qual_frame = tk.Frame(c2, bg=BG_CARD)
    desk_qual_frame.pack(fill="x")
    rb_fast = tk.Radiobutton(
        desk_qual_frame, text=T("qual_fast"), variable=qual_var, value="fast", font=ui_small,
        fg=FG_PRI, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground="#ffffff",
    )
    rb_fast.pack(anchor="w")

    rb_hd = tk.Radiobutton(
        desk_qual_frame, text=T("qual_hd").format(hint=T("hd_ready") if esrgan_exe else T("hd_fallback")),
        variable=qual_var, value="hd", font=ui_small,
        fg=(FG_PRI if esrgan_exe else FG_SEC), disabledforeground="#5c6e84", bg=BG_CARD, selectcolor=BG_INPUT,
        activebackground=BG_CARD, activeforeground="#ffffff",
        state=("normal" if esrgan_exe else "disabled"),
    )
    rb_hd.pack(anchor="w", pady=(2, 0))

    mob_qual_frame = tk.Frame(c2, bg=BG_CARD)
    rb_mob_1x = tk.Radiobutton(
        mob_qual_frame, text=T("mob_1x"), variable=mob_scale_var, value="1x", font=ui_small,
        fg=FG_PRI, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground="#ffffff",
    )
    rb_mob_1x.pack(anchor="w")
    rb_mob_2x = tk.Radiobutton(
        mob_qual_frame,
        text=T("mob_2x").format(hint=T("mob_2x_ai") if esrgan_exe else T("mob_2x_cpu")),
        variable=mob_scale_var, value="2x", font=ui_small,
        fg=FG_PRI, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground="#ffffff",
    )
    rb_mob_2x.pack(anchor="w", pady=(2, 0))
    chk_extra_fonts = tk.Checkbutton(
        mob_qual_frame,
        text=(T("mob_fonts") if avail_opt_fonts else T("mob_fonts_miss")),
        variable=extra_fonts_var, font=ui_small,
        fg=(FG_PRI if avail_opt_fonts else FG_SEC), disabledforeground="#5c6e84",
        bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground="#ffffff",
        state=("normal" if avail_opt_fonts else "disabled"),
    )
    chk_extra_fonts.pack(anchor="w", pady=(4, 0))

    # --- Card 3: Progress & Compact Log Console (fills remaining middle space) ---
    c3 = tk.Frame(root, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=16, pady=10)
    c3.pack(side="top", fill="both", expand=True, padx=24, pady=(0, 10))

    tk.Label(c3, textvariable=status_var, font=ui_small, fg=ACCENT, bg=BG_CARD, anchor="w").pack(fill="x", pady=(0, 6))
    pbar = ttk.Progressbar(c3, style="Mist.Horizontal.TProgressbar", mode="determinate", maximum=100, value=0)
    pbar.pack(fill="x", pady=(0, 6))

    log_txt = tk.Text(
        c3, height=5, font=mono_font, bg=BG_INPUT, fg="#cdd9e8",
        relief="flat", state="disabled", wrap="word", padx=8, pady=5,
    )
    log_txt.pack(fill="both", expand=True)

    def append_log(line):
        log_txt.config(state="normal")
        log_txt.insert("end", line + "\n")
        log_txt.see("end")
        log_txt.config(state="disabled")
        m_sub = re.search(r"\[3/6\]\s*Progress:\s*\d+/\d+\s*\((\d+)%\)", line)
        if m_sub:
            pbar["value"] = 45 + int(int(m_sub.group(1)) * 0.25)
            return
        for step_i in range(1, 7):
            if f"[{step_i}/6]" in line:
                step_pcts = {1: 15, 2: 30, 3: 45, 4: 75, 5: 85, 6: 92}
                pbar["value"] = max(int(pbar["value"]), step_pcts[step_i])

    def worker_run_desktop(src_dir, target_proj, quality):
        old_out, old_err = sys.stdout, sys.stderr
        writer = _StreamQueueWriter(msg_q)
        sys.stdout = writer
        sys.stderr = writer
        try:
            target_game = os.path.join(target_proj, "game")
            vfs = imp.NScripterVFS(src_dir)
            if not vfs.entries:
                raise RuntimeError("No NScripter archive or image directory found.")
            print(f"[1/6] Mounted archive ({len(vfs.entries)} files): {', '.join(vfs.mounted_sources)}")

            script_text, enc, lang, script_src = imp.discover_and_decode_script(src_dir)
            print(f"      Script: {script_src} | encoding={enc} | lang={lang}")

            audio_ext_map = imp.import_audio(vfs, src_dir, target_game)
            imp.import_images(vfs, target_game, quality=quality)
            imp.generate_image_definitions(target_game)
            imp.synthesize_user_derived_gui(vfs, target_game, script_text=script_text)

            print("[6/6] Transpiling story scripts...")
            t = imp.transpiler.TsukihimeASTTranspiler(
                out_game_dir=target_game,
                script_text=script_text,
                edition_lang=lang,
                audio_ext_map=audio_ext_map,
            )
            t.transpile_all()
            imp.clean_stale_desktop_bytecode(target_game)
            writer.flush()
            msg_q.put(("done", (True, "")))
        except Exception as e:
            print(f"[ERROR] {e}")
            print(traceback.format_exc())
            writer.flush()
            msg_q.put(("done", (False, "")))
        finally:
            sys.stdout = old_out
            sys.stderr = old_err

    def worker_run_android(src_dir, out_zip_path, scale_tier, include_extra_fonts, fonts_dir):
        old_out, old_err = sys.stdout, sys.stderr
        writer = _StreamQueueWriter(msg_q)
        sys.stdout = writer
        sys.stderr = writer
        try:
            res = imp.export_mobile_pack(
                source_dir=src_dir,
                out_zip_path=out_zip_path,
                scale_tier=scale_tier,
                include_extra_fonts=include_extra_fonts,
                fonts_dir=fonts_dir or None,
                use_ai=True,
            )
            writer.flush()
            msg_q.put(("done", (True, res["pack_path"])))
        except Exception as e:
            print(f"[ERROR] {e}")
            print(traceback.format_exc())
            writer.flush()
            msg_q.put(("done", (False, "")))
        finally:
            sys.stdout = old_out
            sys.stderr = old_err

    def _set_controls_enabled(enabled):
        st = "normal" if enabled else "disabled"
        btn_mode_desk.config(state=st)
        btn_mode_and.config(state=st)
        btn_b_src.config(state=st)
        btn_b_eng.config(state=st)
        btn_b_mob_out.config(state=st)
        ent_src.config(state=st)
        ent_mob_out.config(state=st)
        rb_fast.config(state=st)
        rb_hd.config(state=("normal" if (enabled and esrgan_exe) else "disabled"))
        rb_mob_1x.config(state=st)
        rb_mob_2x.config(state=st)
        _refresh_optional_fonts_ui()

    def on_start_import():
        src_dir = clean_user_path(src_var.get())
        if not os.path.isdir(src_dir):
            messagebox.showerror(T("dlg_bad_src_t"), T("dlg_bad_src_m"))
            return

        is_android = (state["mode"] == "android")
        if is_android:
            out_zip = _normalize_pack_out_path(mob_out_var.get())
            if not out_zip:
                messagebox.showerror(T("dlg_bad_out_t"), T("dlg_bad_out_m"))
                return
            mob_out_var.set(out_zip)
        else:
            target_proj = clean_user_path(tgt_var.get())
            if not is_valid_engine_dir(target_proj):
                messagebox.showerror(T("dlg_no_eng_t"), T("dlg_no_eng_m"))
                return

        state["active"] = True
        state["imported"] = False
        state["failed"] = False
        state["last_pack_path"] = ""
        btn_start.config(state="disabled", bg="#223042")
        btn_play.config(state="disabled")
        _set_controls_enabled(False)
        pbar["value"] = 5
        status_var.set(T("status_running_android") if is_android else T("status_running"))
        log_txt.config(state="normal")
        log_txt.delete("1.0", "end")
        log_txt.config(state="disabled")

        if is_android:
            th = threading.Thread(
                target=worker_run_android,
                args=(
                    src_dir,
                    out_zip,
                    mob_scale_var.get(),
                    bool(extra_fonts_var.get() and avail_opt_fonts),
                    clean_user_path(tgt_var.get()) or APP_ROOT,
                ),
                daemon=True,
            )
        else:
            th = threading.Thread(
                target=worker_run_desktop,
                args=(src_dir, target_proj, qual_var.get()),
                daemon=True,
            )
        th.start()

    btn_start = tk.Button(
        ftr, text=T("btn_start"), font=ui_bold,
        bg="#223042", fg="#ffffff", disabledforeground="#7e94ae",
        activebackground="#3a71a8", activeforeground="#ffffff",
        relief="flat", padx=24, pady=7, cursor="hand2", state="disabled",
        command=on_start_import,
    )
    btn_start.pack(side="right")
    btn_start_ref["btn"] = btn_start

    def apply_mode(new_mode):
        if state["active"]:
            return
        state["mode"] = new_mode
        state["imported"] = False
        state["failed"] = False
        is_android = (new_mode == "android")
        btn_play.config(state="disabled", bg="#234942", text=(T("btn_open_dir") if is_android else T("btn_play")))
        btn_start.config(text=(T("btn_export") if is_android else T("btn_start")))
        lbl_sub.config(text=(T("subtitle_android") if is_android else T("subtitle")))
        lbl_qual.config(text=(T("mob_qual_title") if is_android else T("qual_title")))

        btn_mode_desk.config(
            bg=("#2e5d8c" if not is_android else BG_INPUT),
            fg=("#ffffff" if not is_android else FG_SEC),
        )
        btn_mode_and.config(
            bg=("#2e5d8c" if is_android else BG_INPUT),
            fg=("#ffffff" if is_android else FG_SEC),
        )

        if is_android:
            eng_row.grid_remove()
            mob_out_row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0))
            desk_qual_frame.pack_forget()
            mob_qual_frame.pack(fill="x")
        else:
            mob_out_row.grid_remove()
            eng_row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(2, 0))
            mob_qual_frame.pack_forget()
            desk_qual_frame.pack(fill="x")

        _refresh_optional_fonts_ui()
        update_ready_state()

    btn_mode_desk.config(command=lambda: apply_mode("desktop"))
    btn_mode_and.config(command=lambda: apply_mode("android"))

    # Language switch buttons inside top-right pill
    def apply_language(new_lang):
        state["lang"] = new_lang
        is_android = (state["mode"] == "android")
        root.title(T("win_title"))
        lbl_eye.config(text=T("eyebrow"))
        lbl_heading.config(text=T("heading"))
        lbl_sub.config(text=(T("subtitle_android") if is_android else T("subtitle")))
        btn_mode_desk.config(text=T("mode_desktop"))
        btn_mode_and.config(text=T("mode_android"))
        lbl_src.config(text=T("src_lbl"))
        lbl_mob_out.config(text=T("mob_out_lbl"))
        btn_b_src.config(text=T("browse"))
        btn_b_mob_out.config(text=T("save_as"))
        btn_b_eng.config(text=T("change_eng"))
        lbl_qual.config(text=(T("mob_qual_title") if is_android else T("qual_title")))
        rb_fast.config(text=T("qual_fast"))
        rb_hd.config(text=T("qual_hd").format(hint=T("hd_ready") if esrgan_exe else T("hd_fallback")))
        rb_mob_1x.config(text=T("mob_1x"))
        rb_mob_2x.config(text=T("mob_2x").format(hint=T("mob_2x_ai") if esrgan_exe else T("mob_2x_cpu")))
        _refresh_optional_fonts_ui()
        btn_start.config(text=(T("btn_export") if is_android else T("btn_start")))
        btn_play.config(text=(T("btn_open_dir") if is_android else T("btn_play")))
        lbl_footer.config(text=T("footer_note"))
        btn_link_gh.config(text=T("link_github"))
        btn_link_bili.config(text=T("link_bili"))
        _refresh_upd_button()
        btn_lang_zh.config(
            bg=("#2e5d8c" if new_lang == "zh" else BG_INPUT),
            fg=("#ffffff" if new_lang == "zh" else FG_SEC),
        )
        btn_lang_en.config(
            bg=("#2e5d8c" if new_lang == "en" else BG_INPUT),
            fg=("#ffffff" if new_lang == "en" else FG_SEC),
        )
        if state["imported"]:
            status_var.set(T("status_done_android") if is_android else T("status_done"))
        elif state["active"]:
            status_var.set(T("status_running_android") if is_android else T("status_running"))
        elif state["failed"]:
            status_var.set(T("status_fail"))
        if not state["active"]:
            update_ready_state()

    btn_lang_zh = tk.Button(
        lang_box, text="中文", font=ui_small, relief="flat", padx=10, pady=2, cursor="hand2",
        activebackground="#3a71a8", activeforeground="#ffffff",
        command=lambda: apply_language("zh"),
    )
    btn_lang_zh.pack(side="left")
    btn_lang_en = tk.Button(
        lang_box, text="EN", font=ui_small, relief="flat", padx=10, pady=2, cursor="hand2",
        activebackground="#3a71a8", activeforeground="#ffffff",
        command=lambda: apply_language("en"),
    )
    btn_lang_en.pack(side="left")

    def poll_queue():
        try:
            while True:
                kind, payload = msg_q.get_nowait()
                if kind == "log":
                    append_log(payload)
                elif kind == "upd":
                    upd_state["busy"] = False
                    st_k, ver_s, u_url = payload
                    upd_state["kind"] = st_k
                    upd_state["ver"] = ver_s
                    upd_state["url"] = u_url
                    _refresh_upd_button()
                elif kind == "done":
                    ok_flag, out_pack_path = payload
                    is_android = (state["mode"] == "android")
                    state["active"] = False
                    _set_controls_enabled(True)
                    if ok_flag:
                        state["imported"] = True
                        state["failed"] = False
                        state["last_pack_path"] = out_pack_path
                        pbar["value"] = 100
                        status_var.set(T("status_done_android") if is_android else T("status_done"))
                        btn_play.config(state="normal", bg="#2a6054")
                        btn_start.config(state="normal", bg="#2e5d8c")
                        if is_android and out_pack_path and os.path.isfile(out_pack_path):
                            sz_mb = os.path.getsize(out_pack_path) / (1024.0 * 1024.0)
                            messagebox.showinfo(
                                T("dlg_android_done_t"),
                                T("dlg_android_done_m").format(name=os.path.basename(out_pack_path), mb=sz_mb),
                            )
                    else:
                        state["failed"] = True
                        status_var.set(T("status_fail"))
                        btn_start.config(state="normal", bg="#2e5d8c")
        except queue.Empty:
            pass
        root.after(80, poll_queue)

    # Measure required geometry across Android (tallest) + EN/ZH so neither mode ever clips!
    init_lang = state["lang"]
    req_w, req_h = 800, 690
    for probe_mode in ("android", "desktop"):
        for probe_lang in ("en", "zh"):
            apply_mode(probe_mode)
            apply_language(probe_lang)
            root.update_idletasks()
            req_w = max(req_w, root.winfo_reqwidth() + 28)
            req_h = max(req_h, root.winfo_reqheight() + 36)
    apply_mode("desktop")
    apply_language(init_lang)

    # High-DPI safe auto-sizing & centering (prevents clipping at 125% / 150% / 200% scaling!)
    root.update_idletasks()
    scr_w = root.winfo_screenwidth()
    scr_h = root.winfo_screenheight()
    win_w = min(req_w, max(680, scr_w - 60))
    win_h = min(req_h, max(560, scr_h - 80))
    pos_x = max(0, (scr_w - win_w) // 2)
    pos_y = max(0, (scr_h - win_h) // 2)
    root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
    root.minsize(min(win_w, 720), min(win_h, 580))

    root.after(80, poll_queue)
    root.mainloop()


def main():
    if len(sys.argv) > 1:
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        elif hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        elif hasattr(sys.stderr, "reconfigure"):
            try:
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
        is_mobile_cli = (
            "--export-mobile" in sys.argv
            or any(a.startswith("--export-mobile=") for a in sys.argv)
        )
        if is_mobile_cli:
            if "--fonts-dir" not in sys.argv and not any(a.startswith("--fonts-dir=") for a in sys.argv):
                eng = detect_engine_dir()
                if eng:
                    sys.argv.extend(["--fonts-dir", eng])
        elif "--target" not in sys.argv and not any(a.startswith("--target=") for a in sys.argv):
            eng = detect_engine_dir()
            if not eng:
                sys.stderr.write(
                    "[ERROR] Engine core (game/ui and game/core) not found beside BYOA_Importer. "
                    "Keep it in the unzipped game root or pass --target.\n"
                )
                sys.exit(2)
            sys.argv.extend(["--target", eng])
        imp.main()
    else:
        launch_gui()


if __name__ == "__main__":
    main()
