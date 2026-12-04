## ==============================================================================
## ui/music_room.rpy - Plan A "Frosted Mist" Sound Test (CD Booklet Glass Deck)
## Authentic 2000 Tsukihime 10-Track OST (KATE / EVER AFTER verified, Bilingual)
## ==============================================================================

init -1 python:
    # Zero fadeout + gentle 0.15s fadein keeps Track/Prev/Next/Stop UI state synchronous
    # (no 800ms stale get_playing() window where Play-after-Stop accidentally pauses a fading track).
    music_player = MusicRoom(fadeout=0.0, fadein=0.15)
    MUSIC_ROOM_AVAILABLE = 0
    for _i in range(1, 11):
        _p = tsuki_bgm_path(_i)
        if _p:
            music_player.add(_p, always_unlocked=True)
            MUSIC_ROOM_AVAILABLE += 1

    OST_TRACKS = [
        ("01", "感情", "Feelings",            "馆・夜",   "Mansion · Night"),
        ("02", "灯火", "Lamplight",           "馆・朝",   "Mansion · Morning"),
        ("03", "日向", "Sunny Place",         "学校・昼", "School · Noon"),
        ("04", "幻舞", "Phantom Dance",       "传奇 I",   "Mystery I"),
        ("05", "訣別", "Farewell",            "终局",     "Finale"),
        ("06", "妖夏", "Strange Summer",      "传奇 II",  "Mystery II"),
        ("07", "望郷", "Nostalgia",           "追忆",     "Reminiscence"),
        ("08", "月姫", "Tsukihime",           "主题曲",   "Main Theme"),
        ("09", "月下", "Under the Moonlight", "主题变奏", "Theme Arrangement"),
        ("10", "ever after", "Ever After",    "片尾曲",   "Ending Theme"),
    ]

    def get_current_track_info():
        current = renpy.music.get_playing("music")
        for num, name_zh, name_en, desc_zh, desc_en in OST_TRACKS:
            path = tsuki_bgm_path(num)
            if path and current == path:
                return num, name_zh, name_en, ui_tr(desc_zh, desc_en), True
        return "08", "月姫", "Tsukihime", ui_tr("主题曲", "Main Theme"), False

    def get_music_vol_pct():
        try:
            return int(round(_preferences.get_mixer("music") * 100))
        except Exception:
            return 100

    # Snapshot gameplay BGM & ambient channel when entering Sound Test from the in-game pause menu;
    # Main Menu visits keep auditioned BGM playing seamlessly upon return.
    _mr_audio_snapshot = {
        "active": False,
        "bgm": None,
        "bgm_paused": False,
        "amb_paused": False,
    }

    def mr_on_enter():
        if store.main_menu or _mr_audio_snapshot["active"]:
            return
        _mr_audio_snapshot["active"] = True
        _mr_audio_snapshot["bgm"] = renpy.music.get_playing("music")
        _mr_audio_snapshot["bgm_paused"] = bool(renpy.music.get_pause("music"))
        _mr_audio_snapshot["amb_paused"] = bool(renpy.music.get_pause("ambient"))
        if renpy.music.is_playing("ambient") and not _mr_audio_snapshot["amb_paused"]:
            renpy.music.set_pause(True, channel="ambient")

    def mr_on_exit():
        if not _mr_audio_snapshot["active"]:
            return
        _mr_audio_snapshot["active"] = False
        renpy.music.set_pause(_mr_audio_snapshot["amb_paused"], channel="ambient")
        saved_bgm = _mr_audio_snapshot["bgm"]
        cur_bgm = renpy.music.get_playing("music")
        if saved_bgm:
            if cur_bgm != saved_bgm:
                renpy.music.play(saved_bgm, channel="music", loop=True, fadein=0.6, if_changed=False)
            else:
                # Replace any multi-track MusicRoom playlist queue with single-track looping of saved_bgm
                renpy.music.queue([saved_bgm], channel="music", loop=True, clear_queue=True)
            renpy.music.set_pause(_mr_audio_snapshot["bgm_paused"], channel="music")
        else:
            renpy.music.set_pause(False, channel="music")
            if cur_bgm:
                renpy.music.stop(channel="music", fadeout=0.5)

    def mr_play_track(path):
        if not path:
            return
        renpy.music.set_pause(False, channel="music")
        music_player.play(path)

    def mr_toggle_play_pause():
        if MUSIC_ROOM_AVAILABLE <= 0:
            return
        if renpy.music.get_playing("music"):
            renpy.music.set_pause(not renpy.music.get_pause("music"), channel="music")
        else:
            renpy.music.set_pause(False, channel="music")
            music_player.play()

    def mr_prev_track():
        if MUSIC_ROOM_AVAILABLE <= 0:
            return
        renpy.music.set_pause(False, channel="music")
        music_player.previous()

    def mr_next_track():
        if MUSIC_ROOM_AVAILABLE <= 0:
            return
        renpy.music.set_pause(False, channel="music")
        music_player.next()

    def mr_stop_track():
        renpy.music.set_pause(False, channel="music")
        music_player.stop()


init -1:
    transform disc_rotate_playing:
        subpixel True
        xanchor 0.5
        yanchor 0.5
        rotate 0
        linear 24.0 rotate 360
        repeat


screen music_room():
    tag menu

    on "show" action Function(mr_on_enter)
    on "hide" action Function(mr_on_exit)
    on "replaced" action Function(mr_on_exit)

    $ cur_num, cur_zh, cur_en, cur_desc, is_any_playing = get_current_track_info()
    $ is_paused = bool(is_any_playing and renpy.music.get_pause("music"))
    $ is_spinning = bool(is_any_playing and not is_paused)
    $ vol_pct = get_music_vol_pct()
    $ has_bgm = (MUSIC_ROOM_AVAILABLE > 0)

    add "gui/game_menu.webp"

    # Airy Header
    hbox:
        xpos 76
        ypos 38
        xsize 1768

        hbox:
            spacing 16
            yalign 0.5
            text ui_tr("音乐鉴赏", "Sound Test") size 30 color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
            text ui_tr("2000 原版原声带 · KATE", "2000 Original Soundtrack · KATE") size 14 color "#8599b0" font "fonts/lxgw_xihei.ttf" yalign 0.58

        button:
            action Return()
            xalign 1.0
            yalign 0.5
            ysize 40
            background Frame("gui/mist/pill_idle.png", 20, 16)
            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
            padding (22, 0)
            text ui_tr("返回", "Back") size 14 color "#d6e2ef" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

    # Two Floating Soft Frosted Glass Cards
    hbox:
        xpos 76
        ypos 112
        spacing 32

        # Left Frosted Card: Soft Rounded Tracklist
        frame:
            xsize 1072
            ysize 900
            background Frame("gui/mist/card.png", 24, 24)
            padding (24, 22)

            viewport:
                xsize 1024
                ysize 856
                scrollbars "vertical"
                mousewheel True
                draggable True

                vbox:
                    xsize 1004
                    spacing 6

                    for num, name_zh, name_en, desc_zh, desc_en in OST_TRACKS:
                        $ path = tsuki_bgm_path(num)
                        $ is_curr = bool(path and renpy.music.get_playing("music") == path)

                        button:
                            action (Function(mr_play_track, path) if path else None)
                            xfill True
                            ysize 78
                            background (Frame("gui/mist/nav_sel.png", 18, 16) if is_curr else None)
                            hover_background (Frame("gui/mist/nav_sel.png", 18, 16) if is_curr else Frame("gui/mist/nav_hover.png", 18, 16))
                            padding (22, 0)

                            fixed:
                                xfill True
                                yfill True

                                hbox:
                                    yalign 0.5
                                    spacing 22

                                    if is_curr:
                                        add ("gui/mist/dot_gold.png" if is_paused else "gui/mist/dot_accent.png") yalign 0.5
                                    else:
                                        text num size 16 color "#6a7d94" font "fonts/lxgw_xihei.ttf" min_width 28 yalign 0.5

                                    vbox:
                                        spacing 3
                                        yalign 0.5
                                        hbox:
                                            spacing 12
                                            text (name_en if is_ui_en() else f"「{name_zh}」") size 18 color ("#ffffff" if is_curr else "#dce6f2") font "fonts/lxgw_xihei.ttf" yalign 0.5
                                            text (f"「{name_zh}」" if is_ui_en() else name_en) size 13 color ("#a2c6e6" if is_curr else "#7a8da4") font "fonts/lxgw_xihei.ttf" yalign 0.56
                                        text ui_tr(desc_zh, desc_en) size 13 color ("#a8bdd4" if is_curr else "#6f8198") font "fonts/lxgw_xihei.ttf"

                                if is_curr:
                                    frame:
                                        xalign 0.98
                                        yalign 0.5
                                        background (Frame("gui/mist/pill_gold.png", 16, 12) if is_paused else Frame("gui/mist/pill_active.png", 16, 12))
                                        padding (12, 4)
                                        text (ui_tr("已暂停", "Paused") if is_paused else ui_tr("播放中", "Playing")) size 12 color ("#fff2cc" if is_paused else "#eef4fa") font "fonts/lxgw_xihei.ttf"
                                elif not path:
                                    frame:
                                        xalign 0.98
                                        yalign 0.5
                                        background Frame("gui/mist/pill_idle.png", 16, 12)
                                        padding (12, 4)
                                        text ui_tr("未导入", "Missing") size 12 color "#6f8198" font "fonts/lxgw_xihei.ttf"

        # Right Frosted Card: Minimalist Vinyl Deck & Smooth Controls
        frame:
            xsize 664
            ysize 900
            background Frame("gui/mist/card.png", 24, 24)
            padding (40, 36)

            vbox:
                xalign 0.5
                yalign 0.5
                spacing 30

                fixed:
                    xsize 300
                    ysize 300
                    xalign 0.5

                    if is_spinning:
                        add "gui/music_disc.png" at disc_rotate_playing:
                            xalign 0.5
                            yalign 0.5
                            zoom 0.58
                    else:
                        add "gui/music_disc.png":
                            xalign 0.5
                            yalign 0.5
                            zoom 0.58

                vbox:
                    xalign 0.5
                    spacing 8

                    text f"TRACK {cur_num}  ·  2000 OST" size 12 color "#8396ac" font "fonts/lxgw_xihei.ttf" kerning 2 xalign 0.5
                    text (cur_en if is_ui_en() else f"「{cur_zh}」") size 30 color "#eef4fa" font "fonts/lxgw_xihei.ttf" xalign 0.5
                    text (f"「{cur_zh}」" if is_ui_en() else cur_en) size 15 color "#a2c6e6" font ("fonts/lxgw_xihei.ttf" if is_ui_en() else "fonts/lora_italic.ttf") xalign 0.5
                    text cur_desc size 14 color "#8b9db2" font "fonts/lxgw_xihei.ttf" xalign 0.5

                # Soft Capsule Transport Controls (Prev / Play-Pause / Stop / Next)
                hbox:
                    xalign 0.5
                    spacing 12

                    button:
                        action (Function(mr_prev_track) if has_bgm else None)
                        xsize 126
                        ysize 44
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        text ui_tr("上一曲", "Prev") size 14 color ("#d6e2ef" if has_bgm else "#55667a") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action (Function(mr_toggle_play_pause) if has_bgm else None)
                        xsize 132
                        ysize 44
                        background (Frame("gui/mist/pill_active.png", 20, 16) if has_bgm else Frame("gui/mist/pill_idle.png", 20, 16))
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        text ((ui_tr("暂停", "Pause") if is_spinning else ui_tr("播放", "Play")) if has_bgm else ui_tr("播放", "Play")) size 14 color ("#ffffff" if has_bgm else "#55667a") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action (Function(mr_stop_track) if has_bgm else None)
                        xsize 116
                        ysize 44
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                        text ui_tr("停止", "Stop") size 14 color ("#d6e2ef" if has_bgm else "#55667a") hover_color "#fae0e4" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action (Function(mr_next_track) if has_bgm else None)
                        xsize 126
                        ysize 44
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        text ui_tr("下一曲", "Next") size 14 color ("#d6e2ef" if has_bgm else "#55667a") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                # Smooth Rounded Volume Slider
                vbox:
                    xalign 0.5
                    xsize 460
                    spacing 12

                    hbox:
                        xfill True
                        text ui_tr("播放音量", "Volume") size 14 color "#98abbe" font "fonts/lxgw_xihei.ttf"
                        text f"{vol_pct}%" size 14 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0

                    bar value Preference("music volume") xalign 0.5 xsize 460

                text ui_tr("快捷键：Space 播放/暂停  ·  ← / → 切换曲目", "Shortcuts: Space Play/Pause  ·  ← / → Prev/Next") size 12 color "#6f8298" font "fonts/lxgw_xihei.ttf" xalign 0.5

    key "K_SPACE" action (Function(mr_toggle_play_pause) if has_bgm else NullAction())
    key "K_LEFT" action (Function(mr_prev_track) if has_bgm else NullAction())
    key "K_RIGHT" action (Function(mr_next_track) if has_bgm else NullAction())
    key "K_ESCAPE" action Return()
    key "game_menu" action Return()
