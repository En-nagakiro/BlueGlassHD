# -*- coding: utf-8 -*-
"""
Blue Glass Engine - Standalone Bilingual BYOA GUI/CLI Importer (BYOA_Importer.exe)
==================================================================================
Zero-Python-dependency graphical importer for legally owned Tsukihime (2000) copies.
Visual craft: Calibrated Frosted Mist (Scheme 1, Route A):
  - Native Windows dark title bar (DwmSetWindowAttribute) + System DPI awareness
  - Private Win32 font loading of sibling game/fonts/{lxgw_xihei.ttf,notoserif_sc.otf}
  - 2x supersampled Pillow frosted-mist canvas (zero drop shadows, zero nested cards)
  - Embedded seamless native Entry fields & collapsible monospace log drawer
  - Live ZH / EN bilingual switch, Desktop Import & Android Pack (.bghd.zip) modes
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

APP_VERSION = "2.2.1"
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
        "win_title": "月姬 Classic HD · 资源导入工具",
        "title_main": "月姬 Classic HD",
        "title_sub": "资源导入",
        "mode_desktop": "桌面端导入",
        "mode_android": "导出安卓包",
        "src_lbl": "原版目录",
        "eng_lbl": "引擎目录",
        "mob_out_lbl": "导出路径",
        "browse": "浏览",
        "change": "更改",
        "browse_src_title": "选择原版《月姬 (2000)》目录",
        "browse_eng_title": "选择游戏根目录（需包含 game/ui 文件夹）",
        "save_pack_title": "保存安卓数据包 (.bghd.zip)",
        "chk_arc": "封包",
        "chk_scr": "剧本",
        "chk_bgm": "原声",
        "chk_wait": "等待选择",
        "chk_missing": "未检测到",
        "chk_err": "读取失败",
        "chk_bgm_none": "无 BGM",
        "chk_bgm_cnt": "{n} / 10",
        "opt_fast_t": "极速模式",
        "opt_fast_d": "纯 CPU WebP · 约 10 秒完成 · 兼容所有电脑 · 推荐",
        "opt_hd_t": "AI 4× 超分",
        "opt_hd_d_ready": "Vulkan 独显 · 耗时数分钟 · 已检测到超分工具",
        "opt_hd_d_miss": "Vulkan 独显 · 放入 tools/realesrgan/ 后可用",
        "opt_desk_hint": "自动提取立绘与背景，合成高清标题并生成分片剧本",
        "opt_1x_t": "1× 标准版",
        "opt_1x_d": "640×480 WebP + OGG · 约 60 MB · 推荐",
        "opt_2x_t": "2× 高清版",
        "opt_2x_d_ai": "1280×960 上限 · 约 100 MB · Vulkan AI 4×→2×",
        "opt_2x_d_cpu": "1280×960 上限 · 约 100 MB · CPU LANCZOS",
        "opt_fonts_t": "附带中文字库",
        "opt_fonts_d_ok": "霞鹜文楷 + 思源黑体 · 约 +21 MB",
        "opt_fonts_d_miss": "未检测到同级字库 · 将仅使用安卓壳内置字体",
        "status_init": "请选择包含 arc.nsa 与 0.txt / nscript.dat 的原版目录",
        "status_no_eng": "未检测到引擎核心（game/ui），请先指定游戏根目录",
        "status_no_out": "请指定有效的 .bghd.zip 导出路径",
        "status_ready": "检测通过，可直接导入本地游戏资源",
        "status_ready_android": "检测通过，可导出单文件数据包",
        "status_running": "正在解包、转码并构建本地资源…",
        "status_running_android": "正在转码 OGG、生成缩略图并打包 RPA-3.0…",
        "status_done": "导入完成，点击右下角启动游戏",
        "status_done_android": "导出完成，将 .bghd.zip 复制到手机后在安卓壳中选择导入",
        "status_fail": "操作失败，请查看下方日志定位原因",
        "btn_start": "开始导入",
        "btn_export": "导出安卓包",
        "btn_running": "正在处理…",
        "btn_play": "启动游戏",
        "btn_open_dir": "打开文件夹",
        "meta_ver": f"v{APP_VERSION} · 免费开源",
        "meta_eng_ok": "同级引擎已就绪",
        "meta_eng_custom": "引擎目录已就绪",
        "meta_eng_miss": "未检测到引擎",
        "link_github": "GitHub",
        "link_update": "检查更新",
        "link_log_show": "查看日志",
        "link_log_hide": "收起日志",
        "upd_checking": "检查中…",
        "upd_latest": "已是最新",
        "upd_avail": "有新版 {v}",
        "upd_none": "暂无发布",
        "upd_err": "检查失败",
        "dlg_no_eng_t": "缺少引擎目录",
        "dlg_no_eng_m": "未检测到引擎核心（game/ui），请将本工具放回解压后的游戏根目录或点击更改指定。",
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
            "2. 打开安卓端《月姬 Classic HD》壳应用，选择该文件即可导入。\n\n"
            "提示：可点击右下角「打开文件夹」快速定位文件。"
        ),
        "lang_names": {"zh_hans": "简体中文", "zh_hant": "繁体中文", "ja": "日文原版", "en": "英文版"},
    },
    "en": {
        "win_title": "Tsukihime Classic HD · Asset Importer",
        "title_main": "Tsukihime Classic HD",
        "title_sub": "Importer",
        "mode_desktop": "Desktop Import",
        "mode_android": "Android Pack",
        "src_lbl": "Source Dir",
        "eng_lbl": "Engine Dir",
        "mob_out_lbl": "Output Pack",
        "browse": "Browse",
        "change": "Change",
        "browse_src_title": "Select Your Tsukihime (2000) Directory",
        "browse_eng_title": "Select Game Root Folder (containing game/ui)",
        "save_pack_title": "Save Android Mobile Pack (.bghd.zip)",
        "chk_arc": "Archive",
        "chk_scr": "Script",
        "chk_bgm": "BGM",
        "chk_wait": "Waiting",
        "chk_missing": "Missing",
        "chk_err": "Read error",
        "chk_bgm_none": "None",
        "chk_bgm_cnt": "{n} / 10",
        "opt_fast_t": "Fast Mode",
        "opt_fast_d": "CPU WebP · ~10s · Works on all PCs · Recommended",
        "opt_hd_t": "AI 4x Upscale",
        "opt_hd_d_ready": "Vulkan GPU · Several minutes · Tool detected",
        "opt_hd_d_miss": "Vulkan GPU · Place under tools/realesrgan/ to enable",
        "opt_desk_hint": "Extracts sprites & BGs, synthesizes HD title art and sharded scripts",
        "opt_1x_t": "1x Standard",
        "opt_1x_d": "640x480 WebP + OGG · ~60 MB · Recommended",
        "opt_2x_t": "2x Mobile HD",
        "opt_2x_d_ai": "1280x960 cap · ~100 MB · Vulkan AI 4x->2x",
        "opt_2x_d_cpu": "1280x960 cap · ~100 MB · CPU LANCZOS",
        "opt_fonts_t": "Extra CJK Fonts",
        "opt_fonts_d_ok": "LXGW WenKai + Noto Sans · ~+21 MB",
        "opt_fonts_d_miss": "Sibling fonts not found · Shell base fonts only",
        "status_init": "Select a Tsukihime (2000) folder with arc.nsa and 0.txt / nscript.dat",
        "status_no_eng": "Engine core (game/ui) not found; select your game root folder",
        "status_no_out": "Specify a valid .bghd.zip output file path",
        "status_ready": "Checks passed; ready to import local assets",
        "status_ready_android": "Checks passed; ready to export single-file pack",
        "status_running": "Extracting, converting, and building local assets...",
        "status_running_android": "Encoding OGG audio, thumbnails, and RPA-3.0 pack...",
        "status_done": "Import complete; click Launch Game below",
        "status_done_android": "Export complete; copy .bghd.zip to your phone and select it in-app",
        "status_fail": "Operation failed; inspect the log below for details",
        "btn_start": "Start Import",
        "btn_export": "Export Pack",
        "btn_running": "Working...",
        "btn_play": "Launch Game",
        "btn_open_dir": "Open Folder",
        "meta_ver": f"v{APP_VERSION} · Open-source",
        "meta_eng_ok": "Engine ready",
        "meta_eng_custom": "Custom engine",
        "meta_eng_miss": "Engine missing",
        "link_github": "GitHub",
        "link_update": "Updates",
        "link_log_show": "View Log",
        "link_log_hide": "Hide Log",
        "upd_checking": "Checking...",
        "upd_latest": "Up to date",
        "upd_avail": "New {v}",
        "upd_none": "No release",
        "upd_err": "Failed",
        "dlg_no_eng_t": "Missing Engine Directory",
        "dlg_no_eng_m": "Engine core (game/ui) not found. Move BYOA_Importer.exe into the game root or pick Target Dir.",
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
            "1. Copy this .bghd.zip file to your phone (e.g., Download folder).\n"
            "2. Open Blue Glass Engine on Android and select this file to import.\n\n"
            "Tip: Click 'Open Folder' below to locate the exported file."
        ),
        "lang_names": {"zh_hans": "SC", "zh_hant": "TC", "ja": "JP", "en": "EN"},
    },
}


# ==============================================================================
# Path, Engine Detection & Source Pre-Check Helpers (Preserved Public API)
# ==============================================================================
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

    env_sdk = os.environ.get("RENPY_SDK", "").strip()
    if env_sdk:
        env_exe = os.path.join(env_sdk, "renpy.exe")
        if os.path.isfile(env_exe):
            return [os.path.abspath(env_exe), engine_dir]

    def _ver_key(path):
        m = re.search(r"renpy-(\d+)\.(\d+)\.(\d+)-sdk", os.path.basename(path))
        return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)

    search_roots = [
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
        "archive_state": "wait",   # "wait" | "ok" | "err"
        "archive_msg": tr["chk_wait"],
        "script_ok": False,
        "script_state": "wait",
        "script_msg": tr["chk_wait"],
        "bgm_count": 0,
        "bgm_state": "wait",       # "wait" | "ok" | "warn"
        "bgm_msg": tr["chk_wait"],
    }
    if not src_dir:
        return result
    if not os.path.isdir(src_dir):
        result["archive_state"] = "err"
        result["archive_msg"] = tr["chk_missing"]
        result["script_state"] = "err"
        result["script_msg"] = tr["chk_missing"]
        result["bgm_state"] = "wait"
        result["bgm_msg"] = tr["chk_bgm_none"]
        return result

    vfs = None
    try:
        vfs = imp.NScripterVFS(src_dir)
        if vfs.entries:
            result["archive_ok"] = True
            result["archive_state"] = "ok"
            # Concise first source token (e.g. "arc.nsa" or "arc.sar" or "image/")
            first_src = (vfs.mounted_sources[0].split(" ")[0] if vfs.mounted_sources else "arc.nsa")
            if first_src == "loose":
                first_src = "image/"
            if len(vfs.mounted_sources) > 1:
                first_src = f"{first_src} +{len(vfs.mounted_sources) - 1}"
            result["archive_msg"] = first_src
        else:
            result["archive_state"] = "err"
            result["archive_msg"] = tr["chk_missing"]
    except Exception:
        result["archive_state"] = "err"
        result["archive_msg"] = tr["chk_err"]

    try:
        _, _enc, slang, s_src = imp.discover_and_decode_script(src_dir)
        result["script_ok"] = True
        result["script_state"] = "ok"
        short_scr = s_src.split(" ")[0]
        if len(short_scr) > 14:
            short_scr = short_scr[:12] + "…"
        lang_disp = tr["lang_names"].get(slang, slang)
        result["script_msg"] = f"{short_scr} · {lang_disp}"
    except Exception:
        result["script_state"] = "err"
        result["script_msg"] = tr["chk_missing"]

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

    try:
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
    except OSError:
        pass

    bgm_n = min(10, len(found))
    result["bgm_count"] = bgm_n
    if bgm_n >= 10:
        result["bgm_state"] = "ok"
        result["bgm_msg"] = tr["chk_bgm_cnt"].format(n=bgm_n)
    elif bgm_n > 0:
        result["bgm_state"] = "warn"
        result["bgm_msg"] = tr["chk_bgm_cnt"].format(n=bgm_n)
    else:
        result["bgm_state"] = "wait"
        result["bgm_msg"] = tr["chk_bgm_none"]

    result["valid"] = bool(result["archive_ok"] and result["script_ok"])
    return result


# ==============================================================================
# Win32 Private Fonts, Dark Titlebar & 2x Supersampled Frosted Mist Renderer
# ==============================================================================
def _discover_font_paths(engine_dir=""):
    """Locate sibling game/fonts open-source fonts with clean Windows fallbacks."""
    search_dirs = []
    for base in (engine_dir, APP_ROOT, BUNDLE_DIR, os.path.dirname(APP_ROOT)):
        if not base:
            continue
        for sub in (os.path.join(base, "game", "fonts"), os.path.join(base, "fonts")):
            if os.path.isdir(sub) and sub not in search_dirs:
                search_dirs.append(sub)

    def _find_first(names, win_fallbacks):
        for d in search_dirs:
            for fn in names:
                p = os.path.join(d, fn)
                if os.path.isfile(p):
                    return p
        win_dir = os.environ.get("WINDIR", "")
        if win_dir:
            fdir = os.path.join(win_dir, "Fonts")
            for fn in win_fallbacks:
                p = os.path.join(fdir, fn)
                if os.path.isfile(p):
                    return p
        return ""

    return {
        "sans": _find_first(["lxgw_xihei.ttf"], ["msyh.ttc", "segoeui.ttf", "arial.ttf"]),
        "serif": _find_first(["notoserif_sc.otf"], ["simsun.ttc", "georgia.ttf", "msyh.ttc"]),
        "mono": _find_first([], ["CascadiaMono.ttf", "consola.ttf", "lucon.ttf"]),
    }


def _register_win32_private_fonts(font_paths):
    """Load sibling .ttf/.otf privately into this process via gdi32.AddFontResourceExW."""
    if sys.platform != "win32":
        return []
    loaded = []
    try:
        gdi32 = ctypes.windll.gdi32
        FR_PRIVATE = 0x10
        for key in ("sans", "serif"):
            p = font_paths.get(key)
            if p and os.path.isfile(p):
                # Only register non-system private fonts
                win_dir = os.environ.get("WINDIR", "").lower()
                if win_dir and os.path.abspath(p).lower().startswith(win_dir):
                    continue
                if gdi32.AddFontResourceExW(ctypes.c_wchar_p(p), FR_PRIVATE, 0) > 0:
                    loaded.append(p)
    except Exception:
        pass
    return loaded


def _apply_win32_dark_titlebar(root):
    """Enable native Windows 10/11 dark titlebar & caption color matching Scheme 1."""
    if sys.platform != "win32":
        return
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        if not hwnd:
            hwnd = root.winfo_id()
        dwmapi = ctypes.windll.dwmapi
        val = ctypes.c_int(1)
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20 (Win10 2004+ / Win11), fallback 19
        res = dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        if res != 0:
            dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
        # Win11 caption background (#12161E -> COLORREF 0x001E1612) & subtle text (#98ABBE -> 0x00BEAB98)
        cap_bg = ctypes.c_int(0x001E1612)
        cap_fg = ctypes.c_int(0x00BEAB98)
        cap_bd = ctypes.c_int(0x002B231B)
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_bg), ctypes.sizeof(cap_bg))
        dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(cap_fg), ctypes.sizeof(cap_fg))
        dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(cap_bd), ctypes.sizeof(cap_bd))
    except Exception:
        pass


def _get_window_dpi_scale(root):
    """Detect exact physical DPI scale factor (1.0, 1.25, 1.5, 2.0, ...)."""
    if sys.platform == "win32":
        try:
            hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
            dpi = ctypes.windll.user32.GetDpiForWindow(hwnd)
            if dpi and dpi >= 96:
                return max(1.0, min(2.5, float(dpi) / 96.0))
        except Exception:
            pass
    try:
        return max(1.0, min(2.5, float(root.winfo_fpixels("1i")) / 96.0))
    except Exception:
        return 1.0


# Calibrated Frosted Mist (Scheme 1) exact design tokens
MIST = {
    "sheet_radius": 14,
    "ctrl_radius": 8,
    "btn_radius": 19,
    "sheet_fill": (255, 255, 255, 14),
    "sheet_outline": (220, 234, 250, 26),
    "divider": (220, 234, 250, 22),
    "input_fill": (25, 32, 43, 245),          # Seamless match for native tk.Entry bg="#19202b"
    "input_bg_hex": "#19202b",
    "input_outline": (220, 234, 250, 28),
    "input_focus_outline": (178, 210, 238, 128),
    "log_fill": (21, 27, 36, 248),            # Seamless match for native tk.Text bg="#151b24"
    "log_bg_hex": "#151b24",
    "log_outline": (220, 234, 250, 24),
    "sec_btn_fill": (255, 255, 255, 14),
    "sec_btn_hover_fill": (255, 255, 255, 24),
    "sec_btn_outline": (220, 234, 250, 38),
    "sec_btn_hover_outline": (220, 234, 250, 68),
    "sec_btn_text": (220, 230, 242, 240),
    "sec_btn_dis_text": (120, 136, 156, 180),
    "pri_btn_fill": (158, 194, 228, 56),      # Matches in-game pill_active (Chroma <= 38)
    "pri_btn_hover_fill": (168, 204, 238, 76),
    "pri_btn_outline": (196, 222, 246, 116),
    "pri_btn_hover_outline": (214, 234, 252, 162),
    "pri_btn_text": (242, 247, 252, 255),
    "pri_btn_dis_fill": (255, 255, 255, 10),
    "pri_btn_dis_outline": (220, 234, 250, 24),
    "pri_btn_dis_text": (122, 138, 158, 210),
    "text_pri": (238, 244, 250, 255),
    "text_sec": (214, 226, 238, 255),
    "text_muted": (152, 171, 190, 255),
    "text_subtle": (108, 127, 149, 255),
    "text_hover": (196, 220, 244, 255),
    "dot_ok": (166, 200, 230, 235),           # Soft ice (zero neon mint!)
    "dot_wait": (152, 171, 190, 120),
    "dot_warn": (222, 200, 148, 230),
    "dot_err": (232, 156, 168, 230),
    "seg_track_fill": (8, 11, 18, 118),
    "seg_track_outline": (220, 234, 250, 24),
    "seg_active_fill": (168, 200, 232, 48),
    "seg_active_outline": (194, 220, 246, 102),
    "seg_hover_fill": (255, 255, 255, 10),
    "radio_ring": (220, 234, 250, 86),
    "radio_active_ring": (178, 210, 238, 195),
    "radio_fill": (178, 210, 238, 235),
    "radio_dis_ring": (152, 171, 190, 46),
    "check_fill": (158, 194, 228, 66),
    "check_outline": (188, 218, 244, 150),
    "check_off_fill": (10, 14, 22, 90),
    "check_off_outline": (220, 234, 250, 82),
    "check_mark": (238, 244, 250, 255),
    "prog_track": (10, 14, 22, 135),
    "prog_outline": (220, 234, 250, 22),
    "prog_fill": (166, 200, 230, 220),
}


def _make_silky_mist_backdrop(w, h, seed=11, grain=0.80):
    """Generate 16-bit dithered low-saturation Frosted Mist backdrop matching game_menu.webp."""
    import numpy as np
    from PIL import Image

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / float(max(1, w))
    ny = yy / float(max(1, h))
    t = np.clip(0.55 * nx + 0.45 * ny, 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    c_tl = (16.0, 20.0, 28.0)
    c_br = (27.0, 34.0, 46.0)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        arr[:, :, ch] = c_tl[ch] * (1.0 - t) + c_br[ch] * t

    # Off-center upper-right cool mist lift (matching s1_mist)
    gx, gy = 0.80 * w, 0.22 * h
    dist = np.sqrt(((xx - gx) / (w * 0.56)) ** 2 + ((yy - gy) / (h * 0.56 * 1.3)) ** 2)
    g_w = np.exp(-(dist ** 2))
    arr[:, :, 0] += 14.0 * g_w
    arr[:, :, 1] += 22.0 * g_w
    arr[:, :, 2] += 34.0 * g_w

    # Gentle lower-left atmospheric floor lift
    gx2, gy2 = 0.16 * w, 0.85 * h
    dist2 = np.sqrt(((xx - gx2) / (w * 0.48)) ** 2 + ((yy - gy2) / (h * 0.55)) ** 2)
    g_w2 = np.exp(-(dist2 ** 2))
    arr[:, :, 0] += 5.0 * g_w2
    arr[:, :, 1] += 7.5 * g_w2
    arr[:, :, 2] += 11.5 * g_w2

    rng = np.random.default_rng(seed)
    arr += rng.normal(0.0, grain, size=(h, w, 3)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")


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


def launch_gui(
    init_mode=None,
    init_lang=None,
    init_src=None,
    init_out=None,
    init_expanded=False,
    init_extra_fonts=None,
    on_ready=None,
):
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    import tkinter as tk
    from tkinter import filedialog, messagebox
    import tkinter.font as tkfont
    from PIL import Image, ImageDraw, ImageFont, ImageTk

    LW = 760
    LH_COLLAPSED = 478   # + ~36px native Win11 dark titlebar ~= 760x514 logical window
    LH_EXPANDED = 654    # +176px collapsible log drawer

    engine_dir_init = detect_engine_dir()
    font_paths = _discover_font_paths(engine_dir_init)
    _register_win32_private_fonts(font_paths)

    state = {
        "lang": init_lang if init_lang in ("zh", "en") else detect_default_lang(),
        "mode": init_mode if init_mode in ("desktop", "android") else "desktop",
        "active": False,
        "imported": False,
        "failed": False,
        "last_pack_path": "",
        "expanded": bool(init_expanded),
        "progress": 0,
        "hover": None,
        "focused_entry": None,
        "status_key": "status_init",
        "status_tone": "sec",   # "sec" | "ok" | "err"
    }
    upd_state = {"busy": False, "kind": "idle", "ver": "", "url": OFFICIAL_RELEASES_URL}

    def T(key):
        return I18N[state["lang"]][key]

    root = tk.Tk()
    root.title(T("win_title"))
    root.configure(bg="#12161e")
    root.resizable(False, False)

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

    dpi_scale = _get_window_dpi_scale(root)
    # 2x supersampling relative to physical pixels for crisp lines, radii & glyphs at any DPI
    SS = 2
    RS = dpi_scale * SS

    def P(val):
        """Logical px -> physical Tkinter px."""
        return int(round(val * dpi_scale))

    def R(val):
        """Logical px -> 2x-supersampled Pillow render px."""
        return int(round(val * RS))

    # Font cache for Pillow rendering
    pil_fonts = {}

    def F(kind, logical_px):
        key = (kind, int(round(logical_px * RS)))
        if key not in pil_fonts:
            fpath = font_paths.get(kind) or font_paths.get("sans") or ""
            try:
                pil_fonts[key] = ImageFont.truetype(fpath, max(8, key[1])) if fpath else ImageFont.load_default()
            except Exception:
                pil_fonts[key] = ImageFont.load_default()
        return pil_fonts[key]

    # Pick crisp native monospace family for tk.Entry / tk.Text
    avail_families = set(tkfont.families(root))
    mono_family = "Cascadia Mono" if "Cascadia Mono" in avail_families else (
        "Consolas" if "Consolas" in avail_families else "Courier New"
    )
    entry_font = (mono_family, -max(11, P(12.2)))
    log_font = (mono_family, -max(10, P(11.0)))
    log_line_h = max(12, tkfont.Font(root=root, font=log_font).metrics("linespace"))

    src_var = tk.StringVar(value=init_src or "")
    tgt_var = tk.StringVar(value=engine_dir_init)
    mob_out_var = tk.StringVar(
        value=init_out or os.path.join(APP_ROOT, "BlueGlassHD_Mobile_Pack.bghd.zip")
    )
    qual_var = tk.StringVar(value="fast")
    mob_scale_var = tk.StringVar(value="1x")
    extra_fonts_var = tk.BooleanVar(value=bool(init_extra_fonts) if init_extra_fonts is not None else False)

    msg_q = queue.Queue()
    esrgan_exe, _ = imp._find_realesrgan()
    avail_opt_fonts = imp.list_available_optional_fonts(engine_dir_init)
    if init_extra_fonts is None and avail_opt_fonts:
        extra_fonts_var.set(False)
    if not avail_opt_fonts:
        extra_fonts_var.set(False)

    # Cached source inspection to avoid redundant disk scans on every hover redraw
    scan_cache = {
        "key": None,
        "info": inspect_source_dir("", lang=state["lang"]),
    }

    def get_source_info(force=False):
        raw_src = clean_user_path(src_var.get())
        ck = (raw_src, state["lang"])
        if force or scan_cache["key"] != ck:
            scan_cache["key"] = ck
            scan_cache["info"] = inspect_source_dir(raw_src, lang=state["lang"])
        return scan_cache["info"]

    # Main custom-drawn Canvas
    canvas = tk.Canvas(
        root,
        width=P(LW),
        height=P(LH_EXPANDED if state["expanded"] else LH_COLLAPSED),
        bg="#12161e",
        bd=0,
        highlightthickness=0,
    )
    canvas.pack(fill="both", expand=True)

    # Embedded seamless native Entry widgets (recessed inside Pillow rounded frames)
    ent_src = tk.Entry(
        canvas,
        textvariable=src_var,
        font=entry_font,
        bg=MIST["input_bg_hex"],
        fg="#d6e2ee",
        disabledbackground=MIST["input_bg_hex"],
        disabledforeground="#7d8ea4",
        insertbackground="#eef4fa",
        selectbackground="#37485d",
        selectforeground="#eef4fa",
        relief="flat",
        bd=0,
        highlightthickness=0,
    )
    ent_row2 = tk.Entry(
        canvas,
        textvariable=(mob_out_var if state["mode"] == "android" else tgt_var),
        font=entry_font,
        bg=MIST["input_bg_hex"],
        fg="#d6e2ee",
        disabledbackground=MIST["input_bg_hex"],
        disabledforeground="#7d8ea4",
        insertbackground="#eef4fa",
        selectbackground="#37485d",
        selectforeground="#eef4fa",
        relief="flat",
        bd=0,
        highlightthickness=0,
    )

    # Collapsible log drawer native Text + whisper-slim custom dark scrollbar (avoids white Win32 scrollbar)
    log_frame = tk.Frame(canvas, bg=MIST["log_bg_hex"], bd=0, highlightthickness=0)
    sb_w = max(6, P(7))
    log_sb = tk.Canvas(log_frame, width=sb_w, bg=MIST["log_bg_hex"], bd=0, highlightthickness=0)
    sb_state = {"lo": 0.0, "hi": 1.0, "drag_y": None, "drag_lo": 0.0}

    def _draw_log_sb(lo=None, hi=None):
        if lo is not None and hi is not None:
            sb_state["lo"] = float(lo)
            sb_state["hi"] = float(hi)
        log_sb.delete("all")
        h_px = max(1, log_sb.winfo_height())
        if sb_state["hi"] - sb_state["lo"] >= 0.995:
            return
        y0 = int(round(sb_state["lo"] * h_px))
        y1 = max(y0 + max(16, P(18)), int(round(sb_state["hi"] * h_px)))
        y1 = min(h_px - 2, y1)
        x0 = max(1, sb_w - max(4, P(4)))
        log_sb.create_rectangle(x0, max(2, y0), sb_w - 1, y1, fill="#344459", outline="")

    def _sb_press(ev):
        sb_state["drag_y"] = ev.y
        sb_state["drag_lo"] = sb_state["lo"]

    def _sb_drag(ev):
        if sb_state["drag_y"] is None:
            return
        h_px = max(1, log_sb.winfo_height())
        delta = (ev.y - sb_state["drag_y"]) / float(h_px)
        new_lo = max(0.0, min(1.0 - (sb_state["hi"] - sb_state["lo"]), sb_state["drag_lo"] + delta))
        log_txt.yview_moveto(new_lo)

    log_sb.bind("<Configure>", lambda _e: _draw_log_sb())
    log_sb.bind("<Button-1>", _sb_press)
    log_sb.bind("<B1-Motion>", _sb_drag)
    log_sb.bind("<ButtonRelease-1>", lambda _e: sb_state.update({"drag_y": None}))

    log_txt = tk.Text(
        log_frame,
        font=log_font,
        bg=MIST["log_bg_hex"],
        fg="#cdd9e8",
        insertbackground="#eef4fa",
        selectbackground="#37485d",
        selectforeground="#eef4fa",
        relief="flat",
        bd=0,
        highlightthickness=0,
        state="disabled",
        wrap="word",
        yscrollcommand=_draw_log_sb,
        padx=P(6),
        pady=0,
        spacing1=0,
        spacing2=0,
        spacing3=0,
    )
    log_txt.pack(side="left", fill="both", expand=True)
    log_sb.pack(side="right", fill="y", padx=(2, 2))

    # Pre-baked silky mist backdrops for collapsed & expanded heights (fast hover redraws!)
    backdrop_cache = {}

    def get_backdrop(lh_logical):
        key = int(lh_logical)
        if key not in backdrop_cache:
            backdrop_cache[key] = _make_silky_mist_backdrop(R(LW), R(key), seed=11, grain=0.80)
        return backdrop_cache[key]

    # Canvas image item + window items
    bg_img_ref = {"photo": None, "item": None}
    win_items = {"ent_src": None, "ent_row2": None, "log": None}
    hit_rects = {}  # id -> (x0, y0, x1, y1, enabled) in logical coordinates
    redraw_pending = {"id": None}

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

    def _refresh_optional_fonts():
        nonlocal avail_opt_fonts
        avail_opt_fonts = imp.list_available_optional_fonts(clean_user_path(tgt_var.get()) or APP_ROOT)
        if not avail_opt_fonts:
            extra_fonts_var.set(False)

    def _can_run_action():
        if state["active"]:
            return False
        if state["imported"]:
            return True
        info = get_source_info()
        if state["mode"] == "android":
            return bool(clean_user_path(mob_out_var.get()) and info["valid"])
        return bool(is_valid_engine_dir(clean_user_path(tgt_var.get())) and info["valid"])

    def _sync_status_text():
        if state["active"]:
            state["status_key"] = "status_running_android" if state["mode"] == "android" else "status_running"
            state["status_tone"] = "ok"
            return
        if state["imported"]:
            state["status_key"] = "status_done_android" if state["mode"] == "android" else "status_done"
            state["status_tone"] = "ok"
            return
        if state["failed"]:
            state["status_key"] = "status_fail"
            state["status_tone"] = "err"
            return
        info = get_source_info()
        if state["mode"] == "android":
            if not info["valid"]:
                state["status_key"] = "status_init"
                state["status_tone"] = "muted"
            elif not clean_user_path(mob_out_var.get()):
                state["status_key"] = "status_no_out"
                state["status_tone"] = "err"
            else:
                state["status_key"] = "status_ready_android"
                state["status_tone"] = "sec"
        else:
            if not is_valid_engine_dir(clean_user_path(tgt_var.get())):
                state["status_key"] = "status_no_eng"
                state["status_tone"] = "err"
            elif info["valid"]:
                state["status_key"] = "status_ready"
                state["status_tone"] = "sec"
            else:
                state["status_key"] = "status_init"
                state["status_tone"] = "muted"

    # Drawing primitives (2x supersampled RGBA compositing)
    def _alpha_rect(cv, box_r, rad_r, fill=None, outline=None, outline_w=1.0):
        layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = [int(round(v)) for v in box_r]
        rr = int(round(rad_r))
        if fill is not None:
            d.rounded_rectangle([x0, y0, x1, y1], radius=rr, fill=fill)
        if outline is not None and outline_w > 0:
            d.rounded_rectangle([x0, y0, x1, y1], radius=rr, outline=outline, width=max(1, int(round(outline_w))))
        return Image.alpha_composite(cv, layer)

    def _alpha_line(cv, p0_r, p1_r, color, width_r=1.0):
        layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).line([p0_r, p1_r], fill=color, width=max(1, int(round(width_r))))
        return Image.alpha_composite(cv, layer)

    def _draw_text(cv, xy_r, text, font, fill, anchor="lt"):
        layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text(xy_r, text, font=font, fill=fill, anchor=anchor)
        return Image.alpha_composite(cv, layer)

    def _text_w_logical(text, font):
        if not text:
            return 0.0
        bb = font.getbbox(text)
        return float(bb[2] - bb[0]) / RS

    def _place_embedded_widgets(fx0, fx1, lh_logical):
        # Position native Entry widgets seamlessly inside Pillow rounded boxes
        ew = max(60, P(fx1 - fx0 - 18))
        eh = max(18, P(22))
        ex = P(fx0 + 10)
        if win_items["ent_src"] is None:
            win_items["ent_src"] = canvas.create_window(ex, P(140), window=ent_src, width=ew, height=eh, anchor="w")
        else:
            canvas.coords(win_items["ent_src"], ex, P(140))
            canvas.itemconfigure(win_items["ent_src"], width=ew, height=eh)

        if win_items["ent_row2"] is None:
            win_items["ent_row2"] = canvas.create_window(ex, P(182), window=ent_row2, width=ew, height=eh, anchor="w")
        else:
            canvas.coords(win_items["ent_row2"], ex, P(182))
            canvas.itemconfigure(win_items["ent_row2"], width=ew, height=eh)

        # Position or hide collapsible log drawer Text widget
        # Snap height to an exact whole-line multiple (with pady=0 inside tk.Text) so
        # scrolled-off lines never leave half-clipped descenders peeking at the top edge!
        if state["expanded"]:
            lx = P(32 + 10)
            box_top = P(506 + 10)
            box_h = P(638 - 506 - 20)
            lines_fit = max(4, box_h // log_line_h)
            lh_in = lines_fit * log_line_h
            ly = box_top + max(0, (box_h - lh_in) // 2)
            lw_in = P(728 - 32 - 20)
            if win_items["log"] is None:
                win_items["log"] = canvas.create_window(lx, ly, window=log_frame, width=lw_in, height=lh_in, anchor="nw")
            else:
                canvas.coords(win_items["log"], lx, ly)
                canvas.itemconfigure(win_items["log"], width=lw_in, height=lh_in, state="normal")
        else:
            if win_items["log"] is not None:
                canvas.itemconfigure(win_items["log"], state="hidden")

        # Keep canvas height synced
        canvas.configure(width=P(LW), height=P(lh_logical))

    def render_ui():
        redraw_pending["id"] = None
        _sync_status_text()

        is_zh = (state["lang"] == "zh")
        is_and = (state["mode"] == "android")
        hov = state["hover"]
        busy = state["active"]
        lh = LH_EXPANDED if state["expanded"] else LH_COLLAPSED

        cv = get_backdrop(lh).copy()
        hit_rects.clear()

        pad_x = 32
        right_x = LW - 32

        # --- 1. Header (y_mid = 31) ---
        f_title = F("serif", 22 if is_zh else 20.5)
        f_sub = F("sans", 14)
        cv = _draw_text(cv, (R(pad_x), R(31)), T("title_main"), f_title, MIST["text_pri"], anchor="lm")
        t_w = _text_w_logical(T("title_main"), f_title)
        cv = _draw_text(cv, (R(pad_x + t_w + 14), R(33)), T("title_sub"), f_sub, MIST["text_muted"], anchor="lm")

        # Minimal right-aligned 中文 / EN toggle (zero pill box)
        f_lang = F("sans", 12.5)
        en_w = _text_w_logical("EN", f_lang)
        zh_w = _text_w_logical("中文", f_lang)
        en_col = MIST["text_pri"] if not is_zh else (MIST["text_hover"] if hov == "lang_en" else MIST["text_subtle"])
        zh_col = MIST["text_pri"] if is_zh else (MIST["text_hover"] if hov == "lang_zh" else MIST["text_subtle"])
        cv = _draw_text(cv, (R(right_x), R(32)), "EN", f_lang, en_col, anchor="rm")
        cv = _draw_text(cv, (R(right_x - en_w - 8), R(32)), "/", F("sans", 12), MIST["text_subtle"], anchor="rm")
        zh_r = right_x - en_w - 20
        cv = _draw_text(cv, (R(zh_r), R(32)), "中文", f_lang, zh_col, anchor="rm")
        hit_rects["lang_en"] = (right_x - en_w - 4, 18, right_x + 4, 46, True)
        hit_rects["lang_zh"] = (zh_r - zh_w - 4, 18, zh_r + 4, 46, True)

        # --- 2. Capsule Mode Switcher (y = 60..94) ---
        track_w = 296 if is_zh else 312
        split_x = pad_x + (132 if is_zh else 156)
        cv = _alpha_rect(
            cv, (R(pad_x), R(60), R(pad_x + track_w), R(94)), R(17),
            fill=MIST["seg_track_fill"], outline=MIST["seg_track_outline"], outline_w=1.0 * RS,
        )
        if not is_and:
            # Desktop active pill
            cv = _alpha_rect(
                cv, (R(pad_x + 3), R(63), R(split_x), R(91)), R(14),
                fill=MIST["seg_active_fill"], outline=MIST["seg_active_outline"], outline_w=1.0 * RS,
            )
            if hov == "mode_android" and not busy:
                cv = _alpha_rect(
                    cv, (R(split_x + 2), R(63), R(pad_x + track_w - 3), R(91)), R(14),
                    fill=MIST["seg_hover_fill"],
                )
        else:
            # Android active pill
            if hov == "mode_desktop" and not busy:
                cv = _alpha_rect(
                    cv, (R(pad_x + 3), R(63), R(split_x - 2), R(91)), R(14),
                    fill=MIST["seg_hover_fill"],
                )
            cv = _alpha_rect(
                cv, (R(split_x), R(63), R(pad_x + track_w - 3), R(91)), R(14),
                fill=MIST["seg_active_fill"], outline=MIST["seg_active_outline"], outline_w=1.0 * RS,
            )

        f_seg = F("sans", 13)
        desk_cx = (pad_x + split_x) * 0.5
        and_cx = (split_x + pad_x + track_w) * 0.5
        cv = _draw_text(
            cv, (R(desk_cx), R(77)), T("mode_desktop"), f_seg,
            MIST["text_pri"] if not is_and else (MIST["text_sec"] if hov == "mode_desktop" and not busy else MIST["text_muted"]),
            anchor="mm",
        )
        cv = _draw_text(
            cv, (R(and_cx), R(77)), T("mode_android"), f_seg,
            MIST["text_pri"] if is_and else (MIST["text_sec"] if hov == "mode_android" and not busy else MIST["text_muted"]),
            anchor="mm",
        )
        hit_rects["mode_desktop"] = (pad_x, 60, split_x, 94, not busy)
        hit_rects["mode_android"] = (split_x, 60, pad_x + track_w, 94, not busy)

        # --- 3. Single Frosted Mist Task Sheet (y = 108..390) ---
        sx0, sy0, sx1, sy1 = pad_x, 108, right_x, 390
        cv = _alpha_rect(
            cv, (R(sx0), R(sy0), R(sx1), R(sy1)), R(MIST["sheet_radius"]),
            fill=MIST["sheet_fill"], outline=MIST["sheet_outline"], outline_w=1.0 * RS,
        )

        in_l = sx0 + 22
        in_r = sx1 - 22
        lbl_col_w = 76 if is_zh else 88
        btn_w = 72
        fx0 = in_l + lbl_col_w
        fx1 = in_r - btn_w - 10
        bx0, bx1 = fx1 + 10, in_r

        def _draw_path_chrome(y_mid, label_txt, btn_txt, btn_id, focus_id):
            nonlocal cv
            cv = _draw_text(cv, (R(in_l), R(y_mid)), label_txt, F("sans", 13), MIST["text_muted"], anchor="lm")
            fy0, fy1 = y_mid - 16, y_mid + 16
            in_out = MIST["input_focus_outline"] if state["focused_entry"] == focus_id else MIST["input_outline"]
            cv = _alpha_rect(
                cv, (R(fx0), R(fy0), R(fx1), R(fy1)), R(MIST["ctrl_radius"]),
                fill=MIST["input_fill"], outline=in_out, outline_w=1.0 * RS,
            )
            is_h = (hov == btn_id and not busy)
            cv = _alpha_rect(
                cv, (R(bx0), R(fy0), R(bx1), R(fy1)), R(MIST["ctrl_radius"]),
                fill=(MIST["sec_btn_hover_fill"] if is_h else MIST["sec_btn_fill"]),
                outline=(MIST["sec_btn_hover_outline"] if is_h else MIST["sec_btn_outline"]),
                outline_w=1.0 * RS,
            )
            cv = _draw_text(
                cv, (R((bx0 + bx1) * 0.5), R(y_mid)), btn_txt, F("sans", 12.5),
                MIST["sec_btn_dis_text"] if busy else MIST["sec_btn_text"], anchor="mm",
            )
            hit_rects[btn_id] = (bx0, fy0, bx1, fy1, not busy)

        _draw_path_chrome(140, T("src_lbl"), T("browse"), "btn_src", "src")
        _draw_path_chrome(
            182,
            T("mob_out_lbl") if is_and else T("eng_lbl"),
            T("change"),
            "btn_row2",
            "row2",
        )

        # Hairline Divider 1 (y = 214)
        cv = _alpha_line(cv, (R(in_l), R(214)), (R(in_r), R(214)), MIST["divider"], width_r=1.0 * RS)

        # --- Section 2: Single-Line 3-Item Verification Strip (y = 236) ---
        info = get_source_info()
        cy = 236
        chk_cols = [
            (T("chk_arc"), info["archive_msg"], info["archive_state"], in_l),
            (T("chk_scr"), info["script_msg"], info["script_state"], in_l + (196 if is_zh else 210)),
            (T("chk_bgm"), info["bgm_msg"], info["bgm_state"], in_l + (448 if is_zh else 458)),
        ]
        f_chk_k = F("sans", 12.5)
        f_chk_v = F("sans", 12.5)
        for k_txt, v_txt, st_kind, cx0 in chk_cols:
            dot_layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            dd = ImageDraw.Draw(dot_layer)
            dr = R(3)
            dx, dy = R(cx0 + 3), R(cy)
            if st_kind == "ok":
                dd.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=MIST["dot_ok"])
                v_col = MIST["text_sec"]
            elif st_kind == "warn":
                dd.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=MIST["dot_warn"])
                v_col = MIST["dot_warn"]
            elif st_kind == "err":
                dd.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=MIST["dot_err"])
                v_col = MIST["dot_err"]
            else:
                dd.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], outline=MIST["dot_wait"], width=max(1, R(1.1)))
                v_col = MIST["text_subtle"]
            cv = Image.alpha_composite(cv, dot_layer)
            cv = _draw_text(cv, (R(cx0 + 13), R(cy)), k_txt, f_chk_k, MIST["text_muted"], anchor="lm")
            kw = _text_w_logical(k_txt, f_chk_k)
            cv = _draw_text(cv, (R(cx0 + 13 + kw + 8), R(cy)), v_txt, f_chk_v, v_col, anchor="lm")

        # Hairline Divider 2 (y = 258)
        cv = _alpha_line(cv, (R(in_l), R(258)), (R(in_r), R(258)), MIST["divider"], width_r=1.0 * RS)

        # --- Section 3: Mode-Specific Quality & Options (y = 258..390) ---
        desc_x = in_l + (128 if is_zh else 144)

        def _draw_radio_row(y_mid, selected, enabled, title_txt, desc_txt, hit_id):
            nonlocal cv
            is_h = (hov == hit_id and enabled and not busy)
            rx = R(in_l + 7)
            ry = R(y_mid)
            r_out = R(7)
            layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            ring_col = (
                MIST["radio_dis_ring"] if not enabled else
                (MIST["radio_active_ring"] if selected else (MIST["text_hover"] if is_h else MIST["radio_ring"]))
            )
            d.ellipse([rx - r_out, ry - r_out, rx + r_out, ry + r_out], outline=ring_col, width=max(2, R(1.3)))
            if selected and enabled:
                r_in = R(3.6)
                d.ellipse([rx - r_in, ry - r_in, rx + r_in, ry + r_in], fill=MIST["radio_fill"])
            cv = Image.alpha_composite(cv, layer)

            t_col = (
                MIST["text_subtle"] if not enabled else
                (MIST["text_pri"] if (selected or is_h) else MIST["text_sec"])
            )
            d_col = MIST["text_subtle"] if not enabled else MIST["text_muted"]
            cv = _draw_text(cv, (R(in_l + 24), R(y_mid)), title_txt, F("sans", 13.5), t_col, anchor="lm")
            cv = _draw_text(cv, (R(desc_x), R(y_mid)), desc_txt, F("sans", 12.5), d_col, anchor="lm")
            hit_rects[hit_id] = (in_l - 4, y_mid - 15, in_r, y_mid + 15, bool(enabled and not busy))

        if is_and:
            cur_scale = mob_scale_var.get()
            _draw_radio_row(286, cur_scale == "1x", True, T("opt_1x_t"), T("opt_1x_d"), "opt_0")
            _draw_radio_row(
                320, cur_scale == "2x", True,
                T("opt_2x_t"),
                T("opt_2x_d_ai") if esrgan_exe else T("opt_2x_d_cpu"),
                "opt_1",
            )
            # Optional fonts checkbox (y = 360)
            cby = 360
            has_f = bool(avail_opt_fonts)
            checked = bool(extra_fonts_var.get() and has_f)
            is_ch = (hov == "opt_chk" and has_f and not busy)
            cb_box = (R(in_l), R(cby - 7), R(in_l + 14), R(cby + 7))
            cb_fill = MIST["check_fill"] if checked else MIST["check_off_fill"]
            cb_out = (
                MIST["radio_dis_ring"] if not has_f else
                (MIST["check_outline"] if checked else (MIST["text_hover"] if is_ch else MIST["check_off_outline"]))
            )
            cv = _alpha_rect(cv, cb_box, R(3), fill=cb_fill, outline=cb_out, outline_w=1.2 * RS)
            if checked:
                ck_layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
                ImageDraw.Draw(ck_layer).line(
                    [(R(in_l + 3.2), R(cby + 0.3)), (R(in_l + 6.0), R(cby + 3.2)), (R(in_l + 10.8), R(cby - 3.0))],
                    fill=MIST["check_mark"], width=max(2, R(1.6)), joint="curve",
                )
                cv = Image.alpha_composite(cv, ck_layer)
            t_col = MIST["text_subtle"] if not has_f else (MIST["text_pri"] if (checked or is_ch) else MIST["text_sec"])
            d_col = MIST["text_subtle"] if not has_f else MIST["text_muted"]
            cv = _draw_text(cv, (R(in_l + 24), R(cby)), T("opt_fonts_t"), F("sans", 13), t_col, anchor="lm")
            cv = _draw_text(
                cv, (R(desc_x), R(cby)),
                T("opt_fonts_d_ok") if has_f else T("opt_fonts_d_miss"),
                F("sans", 12.5), d_col, anchor="lm",
            )
            hit_rects["opt_chk"] = (in_l - 4, cby - 15, in_r, cby + 15, bool(has_f and not busy))
        else:
            cur_q = qual_var.get()
            _draw_radio_row(290, cur_q == "fast", True, T("opt_fast_t"), T("opt_fast_d"), "opt_0")
            _draw_radio_row(
                326, cur_q == "hd", bool(esrgan_exe),
                T("opt_hd_t"),
                T("opt_hd_d_ready") if esrgan_exe else T("opt_hd_d_miss"),
                "opt_1",
            )
            cv = _draw_text(cv, (R(in_l), R(362)), T("opt_desk_hint"), F("sans", 12), MIST["text_subtle"], anchor="lm")

        # --- 4. Footer Action Bar (y = 404..468) ---
        st_col = (
            MIST["dot_err"] if state["status_tone"] == "err" else
            (MIST["dot_ok"] if state["status_tone"] == "ok" else
             (MIST["text_muted"] if state["status_tone"] == "muted" else MIST["text_sec"]))
        )
        cv = _draw_text(cv, (R(pad_x), R(420)), T(state["status_key"]), F("sans", 13), st_col, anchor="lm")

        # Footer subtle meta strip with clickable engine/GitHub/Updates/Log links + crisp vector chevron
        f_meta = F("sans", 11.5)
        cur_x = float(pad_x)
        meta_y = 446.0

        def _append_meta(text, color, hit_id=None, enabled=True):
            nonlocal cv, cur_x
            w_l = _text_w_logical(text, f_meta)
            c_use = MIST["text_hover"] if (hit_id and hov == hit_id and enabled) else color
            cv = _draw_text(cv, (R(cur_x), R(meta_y)), text, f_meta, c_use, anchor="lm")
            if hit_id:
                hit_rects[hit_id] = (cur_x - 3, meta_y - 10, cur_x + w_l + 3, meta_y + 10, enabled)
            cur_x += w_l

        def _append_sep():
            _append_meta("  ·  ", MIST["text_subtle"])

        _append_meta(T("meta_ver"), MIST["text_subtle"])
        _append_sep()

        eng_p = clean_user_path(tgt_var.get())
        eng_ok = is_valid_engine_dir(eng_p)
        if eng_ok:
            is_sib = bool(
                os.path.abspath(eng_p) == os.path.abspath(APP_ROOT)
                or (engine_dir_init and os.path.abspath(eng_p) == os.path.abspath(engine_dir_init))
            )
            _append_meta(T("meta_eng_ok") if is_sib else T("meta_eng_custom"), MIST["text_subtle"], "link_eng", not busy)
        else:
            _append_meta(T("meta_eng_miss"), MIST["dot_err"], "link_eng", not busy)

        _append_sep()
        _append_meta(T("link_github"), MIST["text_subtle"], "link_gh", True)
        _append_sep()

        # Live update label
        if upd_state["busy"]:
            upd_txt, upd_col = T("upd_checking"), MIST["text_subtle"]
        elif upd_state["kind"] == "avail":
            upd_txt, upd_col = T("upd_avail").format(v=upd_state["ver"]), MIST["dot_warn"]
        elif upd_state["kind"] == "latest":
            upd_txt, upd_col = T("upd_latest"), MIST["dot_ok"]
        elif upd_state["kind"] == "none":
            upd_txt, upd_col = T("upd_none"), MIST["text_subtle"]
        elif upd_state["kind"] == "err":
            upd_txt, upd_col = T("upd_err"), MIST["dot_err"]
        else:
            upd_txt, upd_col = T("link_update"), MIST["text_subtle"]
        _append_meta(upd_txt, upd_col, "link_upd", True)

        _append_sep()
        log_lbl = T("link_log_hide") if state["expanded"] else T("link_log_show")
        log_x0 = cur_x
        log_col = MIST["text_hover"] if hov == "link_log" else MIST["text_subtle"]
        _append_meta(log_lbl, log_col)
        # Crisp vector chevron (NEVER Unicode ▾!)
        ch_x = cur_x + 7.0
        ch_layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        if state["expanded"]:
            pts = [(R(ch_x - 3.0), R(meta_y + 1.5)), (R(ch_x), R(meta_y - 1.8)), (R(ch_x + 3.0), R(meta_y + 1.5))]
        else:
            pts = [(R(ch_x - 3.0), R(meta_y - 1.5)), (R(ch_x), R(meta_y + 1.8)), (R(ch_x + 3.0), R(meta_y - 1.5))]
        ImageDraw.Draw(ch_layer).line(pts, fill=log_col, width=max(2, R(1.1)), joint="curve")
        cv = Image.alpha_composite(cv, ch_layer)
        hit_rects["link_log"] = (log_x0 - 3, meta_y - 10, ch_x + 6, meta_y + 10, True)

        # Single restrained primary CTA button (bottom-right, transitions in-place on completion!)
        pb_w = 136 if is_zh else 142
        pb_h = 38
        pb_x0, pb_y0 = right_x - pb_w, 410
        cta_enabled = _can_run_action()
        cta_hov = (hov == "btn_cta" and cta_enabled)
        if state["active"]:
            cta_txt = T("btn_running")
        elif state["imported"]:
            cta_txt = T("btn_open_dir") if is_and else T("btn_play")
        else:
            cta_txt = T("btn_export") if is_and else T("btn_start")

        if cta_enabled:
            bfill = MIST["pri_btn_hover_fill"] if cta_hov else MIST["pri_btn_fill"]
            bout = MIST["pri_btn_hover_outline"] if cta_hov else MIST["pri_btn_outline"]
            btxt = MIST["pri_btn_text"]
        else:
            bfill = MIST["pri_btn_dis_fill"]
            bout = MIST["pri_btn_dis_outline"]
            btxt = MIST["pri_btn_dis_text"]

        cv = _alpha_rect(
            cv, (R(pb_x0), R(pb_y0), R(right_x), R(pb_y0 + pb_h)), R(MIST["btn_radius"]),
            fill=bfill, outline=bout, outline_w=1.1 * RS,
        )
        cv = _draw_text(
            cv, (R(pb_x0 + pb_w * 0.5), R(pb_y0 + pb_h * 0.5)), cta_txt,
            F("sans", 13.5), btxt, anchor="mm",
        )
        hit_rects["btn_cta"] = (pb_x0, pb_y0, right_x, pb_y0 + pb_h, cta_enabled)

        # --- 5. Collapsible Log Drawer (y = 476..654) ---
        if state["expanded"]:
            cv = _alpha_line(cv, (R(pad_x), R(476)), (R(right_x), R(476)), MIST["divider"], width_r=1.0 * RS)
            pct = max(0, min(100, int(state["progress"])))
            bar_x1 = right_x - 38
            cv = _alpha_rect(
                cv, (R(pad_x), R(490), R(bar_x1), R(495)), R(2.5),
                fill=MIST["prog_track"], outline=MIST["prog_outline"], outline_w=0.8 * RS,
            )
            if pct > 0:
                fill_w = max(5.0, (bar_x1 - pad_x) * (pct / 100.0))
                cv = _alpha_rect(
                    cv, (R(pad_x), R(490), R(pad_x + fill_w), R(495)), R(2.5),
                    fill=MIST["prog_fill"],
                )
            cv = _draw_text(cv, (R(right_x), R(492)), f"{pct}%", F("mono", 11), MIST["text_subtle"], anchor="rm")
            cv = _alpha_rect(
                cv, (R(pad_x), R(506), R(right_x), R(638)), R(10),
                fill=MIST["log_fill"], outline=MIST["log_outline"], outline_w=1.0 * RS,
            )

        # Downsample 2x supersampled canvas cleanly to exact physical window pixels
        final_rgb = cv.convert("RGB").resize((P(LW), P(lh)), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(final_rgb)
        bg_img_ref["photo"] = photo
        if bg_img_ref["item"] is None:
            bg_img_ref["item"] = canvas.create_image(0, 0, image=photo, anchor="nw")
        else:
            canvas.itemconfigure(bg_img_ref["item"], image=photo)
        canvas.tag_lower(bg_img_ref["item"])
        _place_embedded_widgets(fx0, fx1, lh)

    def schedule_render():
        if redraw_pending["id"] is None:
            redraw_pending["id"] = root.after(10, render_ui)

    def _sync_window_height(recenter=False):
        lh = LH_EXPANDED if state["expanded"] else LH_COLLAPSED
        pw, ph = P(LW), P(lh)
        if recenter:
            root.update_idletasks()
            sw_s = root.winfo_screenwidth()
            sh_s = root.winfo_screenheight()
            px = max(0, (sw_s - pw) // 2)
            py = max(0, (sh_s - ph - 36) // 2)
            root.geometry(f"{pw}x{ph}+{px}+{py}")
        else:
            rx = root.winfo_x()
            ry = root.winfo_y()
            root.geometry(f"{pw}x{ph}+{rx}+{ry}")

    def set_expanded(val):
        val = bool(val)
        if state["expanded"] == val:
            return
        state["expanded"] = val
        _sync_window_height(recenter=False)
        render_ui()

    def _set_entries_enabled(enabled):
        st = "normal" if enabled else "disabled"
        ent_src.config(state=st)
        ent_row2.config(state=st)

    def apply_mode(new_mode):
        if state["active"] or new_mode not in ("desktop", "android"):
            return
        state["mode"] = new_mode
        state["imported"] = False
        state["failed"] = False
        ent_row2.config(textvariable=(mob_out_var if new_mode == "android" else tgt_var))
        _refresh_optional_fonts()
        render_ui()

    def apply_language(new_lang):
        if new_lang not in ("zh", "en"):
            return
        state["lang"] = new_lang
        root.title(T("win_title"))
        get_source_info(force=True)
        render_ui()

    def browse_src():
        if state["active"]:
            return
        d = filedialog.askdirectory(title=T("browse_src_title"))
        if d:
            state["imported"] = False
            state["failed"] = False
            src_var.set(os.path.normpath(d))

    def browse_eng():
        if state["active"]:
            return
        d = filedialog.askdirectory(title=T("browse_eng_title"), initialdir=clean_user_path(tgt_var.get()) or APP_ROOT)
        if d:
            state["imported"] = False
            state["failed"] = False
            tgt_var.set(os.path.normpath(d))
            _refresh_optional_fonts()
            render_ui()

    def browse_mob_out():
        if state["active"]:
            return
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

    def _parse_ver(v):
        nums = [int(x) for x in re.findall(r"\d+", str(v))]
        while len(nums) < 3:
            nums.append(0)
        return tuple(nums[:3])

    def on_check_update():
        if upd_state["busy"]:
            return
        if upd_state["kind"] == "avail":
            webbrowser.open(upd_state["url"])
            return
        upd_state["busy"] = True
        schedule_render()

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

    def append_log(line):
        log_txt.config(state="normal")
        log_txt.insert("end", line + "\n")
        # Snap view to the bottom exact whole line (prevents sub-line descender peeking)
        log_txt.yview_moveto(1.0)
        log_txt.config(state="disabled")
        changed = False
        m_sub = re.search(r"\[3/6\]\s*Progress:\s*\d+/\d+\s*\((\d+)%\)", line)
        if m_sub:
            new_p = 45 + int(int(m_sub.group(1)) * 0.25)
            if new_p != state["progress"]:
                state["progress"] = new_p
                changed = True
        else:
            for step_i in range(1, 7):
                if f"[{step_i}/6]" in line:
                    step_pcts = {1: 15, 2: 30, 3: 45, 4: 75, 5: 85, 6: 92}
                    new_p = max(int(state["progress"]), step_pcts[step_i])
                    if new_p != state["progress"]:
                        state["progress"] = new_p
                        changed = True
                    break
        if changed:
            schedule_render()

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
            if hasattr(imp, "clean_stale_desktop_bytecode"):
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

    def on_launch_or_reveal():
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

    def on_primary_cta():
        if state["active"]:
            return
        if state["imported"]:
            on_launch_or_reveal()
            return

        src_dir = clean_user_path(src_var.get())
        if not os.path.isdir(src_dir):
            messagebox.showerror(T("dlg_bad_src_t"), T("dlg_bad_src_m"))
            return

        is_and = (state["mode"] == "android")
        if is_and:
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
        state["progress"] = 5
        _set_entries_enabled(False)
        log_txt.config(state="normal")
        log_txt.delete("1.0", "end")
        log_txt.config(state="disabled")
        set_expanded(True)
        render_ui()

        if is_and:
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

    # Canvas hit-testing & pointer bindings
    def _hit_at(px, py):
        lx, ly = px / dpi_scale, py / dpi_scale
        for hid, (x0, y0, x1, y1, enabled) in hit_rects.items():
            if x0 <= lx <= x1 and y0 <= ly <= y1:
                return hid if enabled else None
        return None

    def _on_motion(event):
        h = _hit_at(event.x, event.y)
        if h != state["hover"]:
            state["hover"] = h
            canvas.configure(cursor=("hand2" if h else ""))
            schedule_render()

    def _on_leave(_event):
        if state["hover"] is not None:
            state["hover"] = None
            canvas.configure(cursor="")
            schedule_render()

    def _on_click(event):
        h = _hit_at(event.x, event.y)
        if not h:
            return
        if h == "lang_zh":
            apply_language("zh")
        elif h == "lang_en":
            apply_language("en")
        elif h == "mode_desktop":
            apply_mode("desktop")
        elif h == "mode_android":
            apply_mode("android")
        elif h == "btn_src":
            browse_src()
        elif h == "btn_row2":
            if state["mode"] == "android":
                browse_mob_out()
            else:
                browse_eng()
        elif h == "opt_0":
            state["imported"] = False
            state["failed"] = False
            if state["mode"] == "android":
                mob_scale_var.set("1x")
            else:
                qual_var.set("fast")
            render_ui()
        elif h == "opt_1":
            state["imported"] = False
            state["failed"] = False
            if state["mode"] == "android":
                mob_scale_var.set("2x")
            elif esrgan_exe:
                qual_var.set("hd")
            render_ui()
        elif h == "opt_chk":
            if avail_opt_fonts:
                state["imported"] = False
                state["failed"] = False
                extra_fonts_var.set(not extra_fonts_var.get())
                render_ui()
        elif h == "link_eng":
            browse_eng()
        elif h == "link_gh":
            webbrowser.open(OFFICIAL_GITHUB_URL)
        elif h == "link_upd":
            on_check_update()
        elif h == "link_log":
            set_expanded(not state["expanded"])
        elif h == "btn_cta":
            on_primary_cta()

    canvas.bind("<Motion>", _on_motion)
    canvas.bind("<Leave>", _on_leave)
    canvas.bind("<Button-1>", _on_click)

    def _on_entry_focus(which):
        state["focused_entry"] = which
        schedule_render()

    ent_src.bind("<FocusIn>", lambda _e: _on_entry_focus("src"))
    ent_src.bind("<FocusOut>", lambda _e: _on_entry_focus(None))
    ent_row2.bind("<FocusIn>", lambda _e: _on_entry_focus("row2"))
    ent_row2.bind("<FocusOut>", lambda _e: _on_entry_focus(None))

    def _on_var_change(*_):
        if state["active"]:
            return
        state["imported"] = False
        state["failed"] = False
        _refresh_optional_fonts()
        schedule_render()

    src_var.trace_add("write", _on_var_change)
    tgt_var.trace_add("write", _on_var_change)
    mob_out_var.trace_add("write", _on_var_change)

    root.bind("<Escape>", lambda _e: set_expanded(False) if (state["expanded"] and not state["active"]) else None)
    root.bind("<Return>", lambda _e: on_primary_cta() if _can_run_action() else None)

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
                    schedule_render()
                elif kind == "done":
                    ok_flag, out_pack_path = payload
                    is_and = (state["mode"] == "android")
                    state["active"] = False
                    _set_entries_enabled(True)
                    if ok_flag:
                        state["imported"] = True
                        state["failed"] = False
                        state["last_pack_path"] = out_pack_path
                        state["progress"] = 100
                        render_ui()
                        if is_and and out_pack_path and os.path.isfile(out_pack_path):
                            sz_mb = os.path.getsize(out_pack_path) / (1024.0 * 1024.0)
                            messagebox.showinfo(
                                T("dlg_android_done_t"),
                                T("dlg_android_done_m").format(name=os.path.basename(out_pack_path), mb=sz_mb),
                            )
                    else:
                        state["failed"] = True
                        set_expanded(True)
                        render_ui()
        except queue.Empty:
            pass
        root.after(80, poll_queue)

    # Initial paint, geometry centering & native Win11 dark titlebar
    render_ui()
    _sync_window_height(recenter=True)
    _apply_win32_dark_titlebar(root)

    if callable(on_ready):
        ctx = {
            "root": root,
            "state": state,
            "src_var": src_var,
            "tgt_var": tgt_var,
            "mob_out_var": mob_out_var,
            "extra_fonts_var": extra_fonts_var,
            "apply_mode": apply_mode,
            "apply_language": apply_language,
            "set_expanded": set_expanded,
            "append_log": append_log,
            "render_ui": render_ui,
        }
        root.after(180, lambda: on_ready(ctx))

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
