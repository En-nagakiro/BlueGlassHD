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

    def mr_format_time(seconds):
        try:
            s = max(0, int(seconds))
        except Exception:
            return "--:--"
        return f"{s // 60:02d}:{s % 60:02d}"

    def mr_time_display(st, at, which, size_px):
        """Lightweight 2 Hz DynamicDisplayable for MM:SS timestamps (zero screen rebuild)."""
        playing = renpy.music.get_playing("music")
        if not playing:
            txt, col = "--:--", "#6c8096"
        else:
            dur = renpy.music.get_duration("music") or 0.0
            if which == "dur":
                if dur > 0.0:
                    txt, col = mr_format_time(dur), "#7c90a8"
                else:
                    txt, col = "--:--", "#6c8096"
            else:
                pos = renpy.music.get_pos("music")
                if pos is None or pos < 0.0:
                    txt, col = "--:--", "#6c8096"
                else:
                    if dur > 0.0 and pos > dur:
                        pos = dur
                    paused = bool(renpy.music.get_pause("music"))
                    txt = mr_format_time(pos)
                    col = "#9ab0c6" if paused else "#a2c6e6"
        return Text(txt, size=size_px, color=col, font="fonts/lxgw_xihei.ttf"), 0.5

    class SafeMusicPositionValue(AudioPositionValue):
        """
        Native Ren'Py 8.6.2 seekable AudioPositionValue with safe duration<=0 guard
        (headerless MP3 / stopped / initial decode frame) and EOF-safe seek clamping.
        """
        def get_pos_duration(self):
            if not renpy.music.is_playing(self.channel):
                return 0.0, 1.0
            dur = renpy.music.get_duration(self.channel) or 0.0
            if dur <= 0.0:
                return 0.0, 1.0
            pos = renpy.music.get_pos(self.channel)
            if pos is None or pos < 0.0:
                pos = 0.0
            return min(float(pos), float(dur)), float(dur)

        def changed(self, position):
            if not renpy.music.is_playing(self.channel):
                return
            dur = renpy.music.get_duration(self.channel) or 0.0
            if dur <= 0.0:
                return
            target = max(0.0, min(float(position), max(0.0, float(dur) - 0.15)))
            renpy.music.seek(target, self.channel)


init -1:
    style mr_seek_bar is bar:
        thumb Transform("gui/slider/hairline_thumb.png", alpha=0.88)
        hover_thumb "gui/slider/hairline_thumb_hover.png"

    style mr_seek_bar:
        variant "touch"
        ysize 44
        thumb Transform("gui/slider/hairline_thumb.png", zoom=2.0, alpha=0.92)
        hover_thumb Transform("gui/slider/hairline_thumb_hover.png", zoom=2.0)
        left_gutter 22
        right_gutter 22
        thumb_offset 22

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

    $ is_small = renpy.variant("small")
    $ is_touch = renpy.variant("touch")
    $ cur_num, cur_zh, cur_en, cur_desc, is_any_playing = get_current_track_info()
    $ is_paused = bool(is_any_playing and renpy.music.get_pause("music"))
    $ is_spinning = bool(is_any_playing and not is_paused)
    $ vol_pct = get_music_vol_pct()
    $ has_bgm = (MUSIC_ROOM_AVAILABLE > 0)

    add "gui/game_menu.webp"

    # Airy Header
    hbox:
        xpos 76
        ypos (30 if is_small else 38)
        xsize 1768

        hbox:
            spacing 16
            yalign 0.5
            text ui_tr("音乐鉴赏", "Sound Test") size (34 if is_small else 30) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
            text ui_tr("2000 原版原声带 · KATE", "2000 Original Soundtrack · KATE") size (18 if is_small else 14) color "#8599b0" font "fonts/lxgw_xihei.ttf" yalign 0.58

        button:
            action Return()
            xalign 1.0
            yalign 0.5
            ysize (60 if is_small else 40)
            background Frame("gui/mist/pill_idle.png", 20, 16)
            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
            padding ((30, 0) if is_small else (22, 0))
            text ui_tr("返回", "Back") size (20 if is_small else 14) color "#d6e2ef" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

    # Two Floating Soft Frosted Glass Cards
    hbox:
        xpos 76
        ypos (116 if is_small else 112)
        spacing 32

        # Left Frosted Card: Soft Rounded Tracklist
        frame:
            xsize 1072
            ysize (872 if is_small else 900)
            background Frame("gui/mist/card.png", 24, 24)
            padding (24, 22)

            viewport:
                xsize 1024
                ysize (828 if is_small else 856)
                scrollbars "vertical"
                mousewheel True
                draggable True

                vbox:
                    xsize 1004
                    spacing (8 if is_small else 6)

                    for num, name_zh, name_en, desc_zh, desc_en in OST_TRACKS:
                        $ path = tsuki_bgm_path(num)
                        $ is_curr = bool(path and renpy.music.get_playing("music") == path)

                        button:
                            action (Function(mr_play_track, path) if path else None)
                            xfill True
                            ysize (94 if is_small else 78)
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
                                        text num size (20 if is_small else 16) color "#6a7d94" font "fonts/lxgw_xihei.ttf" min_width 34 yalign 0.5

                                    vbox:
                                        spacing 4
                                        yalign 0.5
                                        hbox:
                                            spacing 12
                                            text (name_en if is_ui_en() else f"「{name_zh}」") size (23 if is_small else 18) color ("#ffffff" if is_curr else "#dce6f2") font "fonts/lxgw_xihei.ttf" yalign 0.5
                                            text (f"「{name_zh}」" if is_ui_en() else name_en) size (16 if is_small else 13) color ("#a2c6e6" if is_curr else "#7a8da4") font "fonts/lxgw_xihei.ttf" yalign 0.56
                                        text ui_tr(desc_zh, desc_en) size (16 if is_small else 13) color ("#a8bdd4" if is_curr else "#6f8198") font "fonts/lxgw_xihei.ttf"

                                if is_curr:
                                    frame:
                                        xalign 0.98
                                        yalign 0.5
                                        background (Frame("gui/mist/pill_gold.png", 16, 12) if is_paused else Frame("gui/mist/pill_active.png", 16, 12))
                                        padding ((16, 6) if is_small else (12, 4))
                                        text (ui_tr("已暂停", "Paused") if is_paused else ui_tr("播放中", "Playing")) size (15 if is_small else 12) color ("#fff2cc" if is_paused else "#eef4fa") font "fonts/lxgw_xihei.ttf"
                                elif not path:
                                    frame:
                                        xalign 0.98
                                        yalign 0.5
                                        background Frame("gui/mist/pill_idle.png", 16, 12)
                                        padding ((16, 6) if is_small else (12, 4))
                                        text ui_tr("未导入", "Missing") size (15 if is_small else 12) color "#6f8198" font "fonts/lxgw_xihei.ttf"

        # Right Frosted Card: Minimalist Vinyl Deck & Smooth Controls
        frame:
            xsize 664
            ysize (872 if is_small else 900)
            background Frame("gui/mist/card.png", 24, 24)
            padding ((32, 28) if is_small else (40, 36))

            $ bar_w = 540 if is_small else 460
            $ time_sz = 15 if is_small else 12

            vbox:
                xalign 0.5
                yalign 0.5
                spacing (22 if is_small else 24)

                fixed:
                    xsize (250 if is_small else 276)
                    ysize (250 if is_small else 276)
                    xalign 0.5

                    if is_spinning:
                        add "gui/music_disc.png" at disc_rotate_playing:
                            xalign 0.5
                            yalign 0.5
                            zoom (0.48 if is_small else 0.53)
                    else:
                        add "gui/music_disc.png":
                            xalign 0.5
                            yalign 0.5
                            zoom (0.48 if is_small else 0.53)

                vbox:
                    xalign 0.5
                    spacing 7

                    text f"TRACK {cur_num}  ·  2000 OST" size (15 if is_small else 12) color "#8396ac" font "fonts/lxgw_xihei.ttf" kerning 2 xalign 0.5
                    text (cur_en if is_ui_en() else f"「{cur_zh}」") size (34 if is_small else 30) color "#eef4fa" font "fonts/lxgw_xihei.ttf" xalign 0.5
                    text (f"「{cur_zh}」" if is_ui_en() else cur_en) size (19 if is_small else 15) color "#a2c6e6" font ("fonts/lxgw_xihei.ttf" if is_ui_en() else "fonts/lora_italic.ttf") xalign 0.5
                    text cur_desc size (17 if is_small else 14) color "#8b9db2" font "fonts/lxgw_xihei.ttf" xalign 0.5

                # Frosted Seekable Playback Progress Bar (native AudioPositionValue + 2 Hz DynamicDisplayable)
                vbox:
                    xalign 0.5
                    xsize bar_w
                    spacing (6 if is_small else 4)

                    if is_any_playing:
                        bar value SafeMusicPositionValue(channel="music", update_interval=0.25, adjustable=True):
                            style "mr_seek_bar"
                            xalign 0.5
                            xsize bar_w
                    else:
                        fixed:
                            xalign 0.5
                            xsize bar_w
                            ysize (44 if is_touch else 22)
                            add Transform(Frame("gui/slider/hairline_track.png", 6, 0), alpha=0.55) xsize bar_w ysize (44 if is_touch else 22) yalign 0.5

                    hbox:
                        xfill True
                        add DynamicDisplayable(mr_time_display, "pos", time_sz)
                        add DynamicDisplayable(mr_time_display, "dur", time_sz) xalign 1.0

                # Soft Capsule Transport Controls (Prev / Play-Pause / Stop / Next)
                hbox:
                    xalign 0.5
                    spacing 12

                    button:
                        action (Function(mr_prev_track) if has_bgm else None)
                        xsize (140 if is_small else 126)
                        ysize (64 if is_small else 44)
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        text ui_tr("上一曲", "Prev") size (18 if is_small else 14) color ("#d6e2ef" if has_bgm else "#55667a") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action (Function(mr_toggle_play_pause) if has_bgm else None)
                        xsize (146 if is_small else 132)
                        ysize (64 if is_small else 44)
                        background (Frame("gui/mist/pill_active.png", 20, 16) if has_bgm else Frame("gui/mist/pill_idle.png", 20, 16))
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        text ((ui_tr("暂停", "Pause") if is_spinning else ui_tr("播放", "Play")) if has_bgm else ui_tr("播放", "Play")) size (18 if is_small else 14) color ("#ffffff" if has_bgm else "#55667a") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action (Function(mr_stop_track) if has_bgm else None)
                        xsize (128 if is_small else 116)
                        ysize (64 if is_small else 44)
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                        text ui_tr("停止", "Stop") size (18 if is_small else 14) color ("#d6e2ef" if has_bgm else "#55667a") hover_color "#fae0e4" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action (Function(mr_next_track) if has_bgm else None)
                        xsize (140 if is_small else 126)
                        ysize (64 if is_small else 44)
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        text ui_tr("下一曲", "Next") size (18 if is_small else 14) color ("#d6e2ef" if has_bgm else "#55667a") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                # Smooth Rounded Volume Slider
                vbox:
                    xalign 0.5
                    xsize bar_w
                    spacing (10 if is_small else 8)

                    hbox:
                        xfill True
                        text ui_tr("播放音量", "Volume") size (18 if is_small else 14) color "#98abbe" font "fonts/lxgw_xihei.ttf"
                        text f"{vol_pct}%" size (18 if is_small else 14) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0

                    bar value Preference("music volume") xalign 0.5 xsize bar_w

                if not is_touch:
                    text ui_tr("快捷键：Space 播放/暂停  ·  ← / → 切换曲目", "Shortcuts: Space Play/Pause  ·  ← / → Prev/Next") size 12 color "#6f8298" font "fonts/lxgw_xihei.ttf" xalign 0.5

    key "K_SPACE" action (Function(mr_toggle_play_pause) if has_bgm else NullAction())
    key "K_LEFT" action (Function(mr_prev_track) if has_bgm else NullAction())
    key "K_RIGHT" action (Function(mr_next_track) if has_bgm else NullAction())
    key "K_ESCAPE" action Return()
    key "K_AC_BACK" action Return()
    key "game_menu" action Return()
