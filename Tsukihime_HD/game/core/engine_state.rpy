## ==============================================================================
## core/engine_state.rpy - Persistent Progression & User Experience Settings
## ==============================================================================

init -4 python:
    def tsuki_default_aspect_mode():
        try:
            if renpy.variant("small"):
                return "16x9_full"
        except Exception:
            pass
        return "4x3_ambient"

    def tsuki_default_nvl_font_size():
        try:
            if renpy.variant("small"):
                return 38
        except Exception:
            pass
        return 33

## 1. Visual, Typography & Reading Preferences (Live-adjustable in Config)
default persistent.aspect_mode = tsuki_default_aspect_mode()  # "4x3_ambient" | "4x3_black" | "16x9_full"
default persistent.story_font = "song"                        # "song" (宋体) | "kai" (楷体) | "sans" (黑体)
default persistent.nvl_opacity = 0.72                         # 0.35 .. 0.90 translucent dark glass veil
default persistent.nvl_font_size = tsuki_default_nvl_font_size()  # 26 .. 40 (PC) / 26 .. 48 (mobile)
default persistent.enable_ambient_lighting = True             # Dynamic sunset/night/deep-night character tint
default persistent.enable_cinematic_motion = True             # Subtle CG camera drift & impact pulses
default persistent.enable_nvl_ctc = True                      # Inline NVL line-wait / page-break indicators
default persistent.unlock_all_routes = False                  # Preserved for existing players' unlock status
default persistent.ui_lang = None                             # None = auto-detect OS locale ("zh" | "en")

## 2. Authentic Cross-Playthrough Persistent Clear Flags (NScripter Global >= 200)
default persistent.execution_cnt = 0
default persistent.cleared = 0
default persistent.ark_normalcleared = 0

default persistent.clear_ark = 0
default persistent.clear_ciel = 0
default persistent.clear_akiha = 0
default persistent.clear_hisui = 0
default persistent.clear_kohaku = 0

default persistent.clear_ark_true = 0
default persistent.clear_ark_good = 0
default persistent.clear_ciel_true = 0
default persistent.clear_ciel_good = 0
default persistent.clear_akiha_true = 0
default persistent.clear_akiha_good = 0
default persistent.clear_hisui_true = 0
default persistent.clear_hisui_good = 0
default persistent.clear_kohaku_true = 0
default persistent.clear_kohaku_good = 0

## 3. Automatic CG Gallery Seen Registry
default persistent.seen_cgs = set()

init -3 python:
    import locale as _sys_locale

    def _detect_default_ui_lang():
        # Prefer Ren'Py's cross-platform locale detector (uses java.util.Locale on Android, Win32 on Windows, NSLocale on Apple)
        try:
            _lang, _region = renpy.translation.detect_user_locale()
            if _lang:
                _l = str(_lang).lower()
                if _l.startswith("zh") or "chinese" in _l:
                    return "zh"
                return "en"
        except Exception:
            pass
        try:
            if sys.platform == "win32":
                import ctypes as _ct
                lid = _ct.windll.kernel32.GetUserDefaultUILanguage()
                if (lid & 0xFF) == 0x04:  # LANG_CHINESE
                    return "zh"
                return "en"
        except Exception:
            pass
        try:
            loc = (_sys_locale.getlocale()[0] or "").lower()
            if loc.startswith("zh") or "chinese" in loc:
                return "zh"
        except Exception:
            pass
        return "en"

    _DEFAULT_UI_LANG = _detect_default_ui_lang()

    def get_ui_lang():
        v = getattr(persistent, "ui_lang", None)
        return v if v in ("zh", "en") else _DEFAULT_UI_LANG

    def is_ui_en():
        return get_ui_lang() == "en"

    def ui_tr(zh, en):
        return en if is_ui_en() else zh

    BYOA_SPLASH_QUOTE = ""
    BYOA_SPLASH_SUB = ""

    OFFICIAL_GITHUB_URL = "https://github.com/En-nagakiro/BlueGlassHD"
    OFFICIAL_RELEASES_URL = "https://github.com/En-nagakiro/BlueGlassHD/releases"
    OFFICIAL_BILIBILI_URL = "https://space.bilibili.com/1601243445"

    # Manual-only update check state (NEVER sends background network requests automatically;
    # use real builtins.dict so daemon worker thread never mutates a Ren'Py RevertableDict)
    import builtins as _es_builtins
    _update_check_state = _es_builtins.dict(
        status="idle",   # "idle" | "checking" | "latest" | "available" | "unavailable" | "error"
        latest="",
        url=OFFICIAL_RELEASES_URL,
    )

    def _parse_semver_tuple(ver_str):
        import re as _ure
        nums = [int(x) for x in _ure.findall(r"\d+", str(ver_str))]
        while len(nums) < 3:
            nums.append(0)
        return tuple(nums[:3])

    def tsuki_trigger_manual_update_check():
        """User-triggered manual update check against GitHub Releases in a daemon thread."""
        if _update_check_state["status"] == "checking":
            return
        _update_check_state["status"] = "checking"
        _update_check_state["latest"] = ""
        _update_check_state["url"] = OFFICIAL_RELEASES_URL

        import threading as _uth
        import urllib.request as _ureq
        import urllib.error as _uerr
        import json as _ujson
        import re as _ure

        cur_ver = str(config.version)

        def _worker():
            latest_tag = None
            target_url = OFFICIAL_RELEASES_URL
            had_error = False
            try:
                req = _ureq.Request(
                    OFFICIAL_RELEASES_URL + "/latest",
                    headers={"User-Agent": f"BlueGlassHD/{cur_ver}"},
                )
                with _ureq.urlopen(req, timeout=5) as resp:
                    final_url = resp.geturl()
                    m = _ure.search(r"/releases/tag/([^/?#]+)", final_url)
                    if m:
                        latest_tag = m.group(1)
                        target_url = final_url
            except _uerr.HTTPError as he:
                if he.code == 404:
                    _update_check_state["status"] = "unavailable"
                    return
                had_error = True
            except Exception:
                had_error = True

            if not latest_tag:
                try:
                    req2 = _ureq.Request(
                        "https://api.github.com/repos/En-nagakiro/BlueGlassHD/releases/latest",
                        headers={
                            "User-Agent": f"BlueGlassHD/{cur_ver}",
                            "Accept": "application/vnd.github+json",
                        },
                    )
                    with _ureq.urlopen(req2, timeout=5) as resp2:
                        data = _ujson.loads(resp2.read().decode("utf-8", errors="replace"))
                        latest_tag = (data.get("tag_name") or "").strip()
                        target_url = data.get("html_url") or OFFICIAL_RELEASES_URL
                except _uerr.HTTPError as he2:
                    if he2.code == 404:
                        _update_check_state["status"] = "unavailable"
                    else:
                        _update_check_state["status"] = "error"
                    return
                except Exception:
                    _update_check_state["status"] = "error"
                    return

            if not latest_tag:
                _update_check_state["status"] = "error" if had_error else "unavailable"
            elif _parse_semver_tuple(latest_tag) > _parse_semver_tuple(cur_ver):
                _update_check_state["latest"] = latest_tag
                _update_check_state["url"] = target_url
                _update_check_state["status"] = "available"
            else:
                _update_check_state["latest"] = latest_tag
                _update_check_state["url"] = target_url
                _update_check_state["status"] = "latest"

        _uth.Thread(target=_worker, daemon=True).start()
    # 100% Open-Source (SIL OFL 1.1) Story Typography; FontGroup ensures zero tofu on U+78A6 (碦)
    _KAI_FONT_GROUP = FontGroup().add("fonts/notoserif_sc.otf", 0x78A6, 0x78A6).add("fonts/lxgw_wenkai.ttf", 0x0000, 0x10FFFF)

    STORY_FONT_FILES = {
        "song": "fonts/notoserif_sc.otf",
        "kai":  "fonts/lxgw_wenkai.ttf",
        "sans": "fonts/notosans_med.otf",
    }

    STORY_FONT_MAP = {
        "song": ("fonts/notoserif_sc.otf", "思源宋体 · 文学印刷"),
        "kai":  (_KAI_FONT_GROUP,          "霞鹜文楷 · 经典情怀"),
        "sans": ("fonts/notosans_med.otf", "思源黑体 · 现代护眼"),
    }

    def is_story_font_available(fkey):
        """Dynamically check whether a bundled or optional pack-imported story font is loadable."""
        fpath = STORY_FONT_FILES.get(fkey)
        if not fpath:
            return False
        try:
            return bool(renpy.loadable(fpath))
        except Exception:
            return False

    def get_story_font_preview(fkey):
        """Return safe font spec for Preferences preview cards (falls back cleanly if optional font missing)."""
        if is_story_font_available(fkey):
            return STORY_FONT_MAP[fkey][0]
        return "fonts/notoserif_sc.otf"

    CANONICAL_ENDINGS = [
        ("clear_ark_true", "s52a", "爱尔奎特 TRUE · 月姬"),
        ("clear_ark_good", "s53a", "爱尔奎特 GOOD · 黎明之月"),
        ("clear_ciel_true", "s310", "希耶尔 TRUE · 日光"),
        ("clear_ciel_good", "s308", "希耶尔 GOOD · 白昼之梦"),
        ("clear_akiha_true", "s385", "秋叶 TRUE · 苍之月"),
        ("clear_akiha_good", "s384", "秋叶 NORMAL · 远方的苇莺"),
        ("clear_hisui_true", "s412", "翡翠 TRUE · 真昼之月"),
        ("clear_hisui_good", "s413", "翡翠 GOOD · 日向之梦"),
        ("clear_kohaku_true", "s429", "琥珀 TRUE · 向阳之庭"),
    ]

    def get_story_font():
        fkey = getattr(persistent, "story_font", "song")
        if fkey in STORY_FONT_MAP and is_story_font_available(fkey):
            return STORY_FONT_MAP[fkey][0]
        return "fonts/notoserif_sc.otf"

    def tsuki_reset_default_preferences():
        """Restore all display, reading, audio, and skip preferences to defaults."""
        persistent.aspect_mode = tsuki_default_aspect_mode()
        persistent.story_font = "song"
        persistent.nvl_opacity = 0.72
        persistent.nvl_font_size = tsuki_default_nvl_font_size()
        persistent.enable_ambient_lighting = True
        persistent.enable_cinematic_motion = True
        persistent.enable_nvl_ctc = True
        try:
            _preferences.text_cps = 55
            _preferences.afm_time = 15
            _preferences.skip_unseen = False
            _preferences.skip_after_choices = False
            for _mx in ("main", "music", "sfx"):
                _preferences.set_mute(_mx, False)
                _preferences.set_mixer(_mx, 1.0)
        except Exception:
            pass
        renpy.save_persistent()
        if "tsuki_refresh_stage" in globals():
            tsuki_refresh_stage()
        renpy.notify(ui_tr("已恢复全部默认设置", "Restored default preferences"))

    def is_ending_cleared(p_var, seen_lbl):
        return bool(getattr(persistent, p_var, 0) > 0 or renpy.seen_label(seen_lbl))

    def get_cleared_endings_count():
        return sum(1 for p_var, lbl, _ in CANONICAL_ENDINGS if is_ending_cleared(p_var, lbl))

    def can_enter_cleared_branch():
        """Day 1 unlocked choices after clearing any 1 route."""
        return bool(persistent.unlock_all_routes or persistent.cleared > 0 or get_cleared_endings_count() > 0)

    def can_enter_far_side():
        """Far Side (Akiha / Hisui / Kohaku) unlocks after clearing Arcueid or Ciel route."""
        return bool(
            persistent.unlock_all_routes
            or persistent.clear_ark > 0
            or persistent.clear_ciel > 0
            or is_ending_cleared("clear_ark_true", "s52a")
            or is_ending_cleared("clear_ciel_true", "s310")
        )

    def can_enter_hisui_unlocked():
        """Unlocks Kohaku Day-1 clue and Hisui Good End after clearing Hisui route."""
        return bool(
            persistent.unlock_all_routes
            or persistent.clear_hisui > 0
            or is_ending_cleared("clear_hisui_true", "s412")
        )

    def can_enter_kohaku():
        return can_enter_hisui_unlocked()

    def can_enter_ark_good():
        """Arcueid Good End unlocks after clearing Arcueid True End once."""
        return bool(
            persistent.unlock_all_routes
            or persistent.ark_normalcleared > 0
            or is_ending_cleared("clear_ark_true", "s52a")
        )

    def is_tsukishoku_unlocked():
        """Eclipse (月蝕) unlocks once all 9 canonical endings are cleared (or master unlock)."""
        if persistent.unlock_all_routes:
            return True
        if renpy.seen_label("eclipse"):
            return True
        return get_cleared_endings_count() >= len(CANONICAL_ENDINGS)

    def mark_cg_seen(cname):
        if not isinstance(persistent.seen_cgs, set):
            persistent.seen_cgs = set(persistent.seen_cgs) if persistent.seen_cgs else set()
        if cname not in persistent.seen_cgs:
            persistent.seen_cgs.add(cname)
            renpy.save_persistent()

    # ==========================================================================
    # BYOA Multi-Edition Compatibility Helpers (Dynamic Audio & Asset Gate)
    # ==========================================================================
    def tsuki_bgm_path(track_id):
        """Resolve BGM track 01..10 across WAV / FLAC / OGG / MP3 transparently."""
        tid = str(track_id).strip().replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if tid.isdigit():
            tid = f"{int(tid):02d}"
        for ext in ("wav", "flac", "ogg", "mp3"):
            cand = f"audio/{tid}.{ext}"
            if renpy.loadable(cand):
                return cand
        return None

    def tsuki_se_path(se_stem):
        """Resolve SE track across WAV / FLAC / OGG / MP3 transparently."""
        stem = str(se_stem).strip().replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
        for ext in ("wav", "flac", "ogg", "mp3"):
            cand = f"audio/{stem}.{ext}"
            if renpy.loadable(cand):
                return cand
        return None

    def tsuki_play_bgm(track_id, fadein=1.2):
        """Play BGM safely; no-ops cleanly if optional BGM files were not imported."""
        p = tsuki_bgm_path(track_id)
        if p:
            renpy.music.play(p, channel="music", loop=True, fadein=fadein, if_changed=True)

    TSUKI_SE_CHANNELS = ("sound", "sfx_2", "sfx_3", "sfx_4")
    _tsuki_se_rr_idx = 0

    def tsuki_play_se(se_stem):
        """Play one-shot SE safely across a 4-channel SFX pool so rapid/simultaneous SE never clip."""
        global _tsuki_se_rr_idx
        p = tsuki_se_path(se_stem)
        if not p:
            return
        chosen = None
        for ch in TSUKI_SE_CHANNELS:
            if not renpy.music.is_playing(ch):
                chosen = ch
                break
        if chosen is None:
            chosen = TSUKI_SE_CHANNELS[_tsuki_se_rr_idx % len(TSUKI_SE_CHANNELS)]
            _tsuki_se_rr_idx = (_tsuki_se_rr_idx + 1) % len(TSUKI_SE_CHANNELS)
        renpy.music.play(p, channel=chosen, loop=False, if_changed=False)

    def tsuki_stop_sfx():
        """Stop all one-shot SE channels."""
        for ch in TSUKI_SE_CHANNELS:
            renpy.music.stop(channel=ch, fadeout=0.0)

    def tsuki_play_ambient(se_stem, fadein=0.5):
        """Play looping ambient SFX safely; no-ops cleanly if missing."""
        p = tsuki_se_path(se_stem)
        if p:
            renpy.music.play(p, channel="ambient", loop=True, fadein=fadein, if_changed=True)

    def tsuki_stop_wave(fadeout=0.5):
        """Stop SE/ambient channels and any looping se_* track started on music channel via mp3loop."""
        tsuki_stop_sfx()
        renpy.music.stop(channel="ambient", fadeout=fadeout)
        cur = renpy.music.get_playing("music")
        if cur and cur.startswith("audio/se_"):
            renpy.music.stop(channel="music", fadeout=fadeout)

    def get_byoa_status():
        """Return live availability dict for user-imported BYOA asset categories."""
        return {
            "story":     renpy.has_label("f20") and renpy.has_label("s20"),
            "images":    renpy.loadable("images/bg/bg_01a.webp") and renpy.loadable("images/tachi/ark_t01a.webp"),
            "title_art": renpy.loadable("gui/main_menu.webp"),
            "portraits": renpy.loadable("gui/portraits/arc_norm.png"),
            "audio":     tsuki_bgm_path("08") is not None,
        }

    def is_byoa_assets_installed():
        st = get_byoa_status()
        return bool(st["story"] and st["images"] and st["title_art"])

    # ==========================================================================
    # Preferences Easter Egg: 7x Rapid Click on Heroines Tab -> Toggle Full Unlock
    # ==========================================================================
    import time as _time_mod

    _HEROINE_TAB_EASTER_STATE = {"count": 0, "last_ts": 0.0}
    HEROINE_TAB_EASTER_CLICKS = 7
    HEROINE_TAB_EASTER_WINDOW = 2.5

    def tsuki_reset_easter_click():
        _HEROINE_TAB_EASTER_STATE["count"] = 0
        _HEROINE_TAB_EASTER_STATE["last_ts"] = 0.0

    def tsuki_on_pref_tab_click(tid):
        """Track rapid consecutive clicks on Heroines tab to toggle persistent.unlock_all_routes.
        Must return None so Ren'Py Function() action does not terminate the screen interaction.
        """
        if tid != "heroines":
            tsuki_reset_easter_click()
            return
        now = _time_mod.monotonic()
        if now - _HEROINE_TAB_EASTER_STATE["last_ts"] > HEROINE_TAB_EASTER_WINDOW:
            _HEROINE_TAB_EASTER_STATE["count"] = 0
        _HEROINE_TAB_EASTER_STATE["last_ts"] = now
        _HEROINE_TAB_EASTER_STATE["count"] += 1
        if _HEROINE_TAB_EASTER_STATE["count"] >= HEROINE_TAB_EASTER_CLICKS:
            tsuki_reset_easter_click()
            persistent.unlock_all_routes = not bool(persistent.unlock_all_routes)
            renpy.save_persistent()
            if persistent.unlock_all_routes:
                renpy.notify(ui_tr(
                    "彩蛋已解锁：全 Flowchart、CG 画廊与女主暖色立绘已开启（再连点 7 次可还原）",
                    "Easter Egg: All Flowchart, Gallery CGs & Heroine portraits unlocked (7x click to revert)"
                ))
            else:
                renpy.notify(ui_tr(
                    "已关闭全解锁彩蛋，还原真实周目解锁进度",
                    "Easter Egg disabled: restored authentic playthrough unlock progress"
                ))
