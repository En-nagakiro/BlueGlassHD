## ==============================================================================
## Options.rpy - Core Engine Configuration (Blue Glass Engine / Classic HD v2.0)
## ==============================================================================

init -1 python:
    # Dedicated looping ambient channel for NScripter `waveloop` (rain, cicadas, heartbeats)
    renpy.music.register_channel("ambient", mixer="sfx", loop=True, tight=True)
    # Extra one-shot SFX channels so simultaneous / back-to-back SE calls never clip each other
    for _sfx_ch in ("sfx_2", "sfx_3", "sfx_4"):
        renpy.music.register_channel(_sfx_ch, mixer="sfx", loop=False)
    for _stop_ch in ("ambient", "sfx_2", "sfx_3", "sfx_4"):
        if _stop_ch not in config.main_menu_stop_channels:
            config.main_menu_stop_channels.append(_stop_ch)

init -1:
    define config.name = _("月姬 ～Classic HD～")
    define gui.show_name = False
    define config.version = "2.2.1"
    define gui.about = _("非官方开源 BYOA 兼容引擎（MIT）")
    define build.name = "BlueGlassHD"

    define config.has_sound = True
    define config.has_music = True
    define config.has_voice = False

    # Title music is resolved dynamically at init 0 below via tsuki_bgm_path("08")
    # so splashscreen -> main_menu hands off seamlessly without Ren'Py calling music.stop(),
    # while empty BYOA packages still keep config.main_menu_music = None.

    define config.enter_transition = Dissolve(0.25)
    define config.exit_transition = Dissolve(0.25)
    define config.intra_transition = Dissolve(0.22)
    define config.after_load_transition = Dissolve(0.35)
    define config.end_game_transition = Dissolve(0.5)
    define config.window_show_transition = Dissolve(0.18)
    define config.window_hide_transition = Dissolve(0.18)

    define config.window = "auto"
    # Keep save_directory stable across upgrades so existing player saves persist cleanly
    define config.save_directory = "Tsukihime_HD_v2"
    define config.window_icon = "gui/window_icon.png"

    # Authentic NVL Paged Rollback & Modern Tactile Reading Feel
    default preferences.fullscreen = True
    default preferences.text_cps = 55
    default preferences.afm_time = 15
    define config.nvl_paged_rollback = True
    define config.nvl_list_length = 24
    define config.rollback_enabled = True
    define config.rollback_length = 200
    define config.history_length = 400
    define config.fast_skipping = True
    define config.allow_skipping = True
    define config.hard_rollback_limit = 200
    define config.autosave_on_choice = True
    define config.autosave_on_quit = True

init python:
    # Dynamically bind main_menu_music when Track 08 is imported so 00start.rpy keeps
    # splashscreen music playing seamlessly (if_changed=True) instead of stopping it.
    _mm_bgm_init = tsuki_bgm_path("08")
    if _mm_bgm_init:
        config.main_menu_music = _mm_bgm_init
        config.main_menu_music_fadein = 1.5

    # Mobile / Android runtime tuning (VRAM cache cap, Back button semantics, gameplay-only touch gestures)
    if renpy.android or renpy.mobile or renpy.variant("mobile"):
        config.image_cache_size_mb = 96
        if hasattr(config, "mesh_oversample"):
            config.mesh_oversample = 2.0

    if renpy.android or renpy.variant("android"):
        if "K_AC_BACK" in config.keymap.get("rollback", []):
            config.keymap["rollback"].remove("K_AC_BACK")
        if "K_AC_BACK" not in config.keymap.get("game_menu", []):
            config.keymap["game_menu"].append("K_AC_BACK")

    config.gestures = {
        "e": "rollback",
        "w": "rollforward",
        "s": "hide_windows",
        "n": "game_menu",
        "s_n_e_s_w": "progress_screen",
    }

    def _tsuki_dispatch_gesture(gesture):
        event = config.gestures.get(gesture, None)
        if event is None:
            return
        # Never fire gameplay swipe gestures while inside pause/main menus or modal overlays
        if event != "progress_screen":
            ctx = renpy.context()
            if getattr(ctx, "_menu", False) or getattr(ctx, "_main_menu", False):
                return
            if renpy.get_screen("confirm") or renpy.get_screen("cg_viewer") or renpy.get_screen("byoa_android_reimport_modal"):
                return
        renpy.queue_event(event)
        raise renpy.display.core.IgnoreEvent()

    config.dispatch_gesture = _tsuki_dispatch_gesture

    # Standard exclusions
    build.classify('**~', None)
    build.classify('**.bak', None)
    build.classify('**/.**', None)
    build.classify('**/#**', None)
    build.classify('**/thumbs.db', None)
    build.classify('**/_smoke_test.*', None)
    build.classify('README.md', None)
    build.classify('log.txt', None)
    build.classify('traceback.txt', None)

    # Hard BYOA Compliance Guard: NEVER pack user-imported original/derived assets, saves, or bytecode cache!
    # Prepend to early_base_patterns so Ren'Py 00build.rpy's BYTECODE_FILE ("all") rule can NEVER leak story bytecode!
    build.early_base_patterns.insert(0, ("game/cache/**", None))
    build.early_base_patterns.insert(0, ("**.rpyb", None))
    build.classify('game/images/thumbs/**', None)
    build.classify('game/images/**', None)
    build.classify('game/story/**', None)
    build.classify('game/saves/**', None)
    build.classify('game/cache/**', None)
    build.classify('game/byoa_manifest.json', None)
    build.classify('game/byoa_assets.rpa', None)
    build.classify('game/gui/portraits/**', None)
    build.classify('game/gui/main_menu.webp', None)
    build.classify('game/gui/title_eclipse_moon.png', None)
    build.classify('game/gui/title_eclipse_kanji.png', None)
    build.classify('game/core/story_variables.rpy*', None)
    build.classify('game/core/image_definitions.rpy*', None)
    build.classify('game/core/byoa_meta.rpy*', None)
    # Shell APK Font Slimming: keep optional story fonts on desktop builds only; Android gets them via .bghd.zip packs
    build.classify('game/fonts/lxgw_wenkai.ttf', 'windows linux mac')
    build.classify('game/fonts/notosans_med.otf', 'windows linux mac')
    build.classify('game/audio/ui_*', 'all')
    build.classify('game/audio/**', None)
