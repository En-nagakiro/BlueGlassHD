## ==============================================================================
## ui/byoa_gate.rpy - First-Run BYOA Asset Setup & Android In-App Importer Wizard
## Desktop: shows PC BYOA_Importer.exe / CLI setup screen.
## Android: shows touch-friendly bilingual .bghd.zip SAF Importer Wizard.
## ==============================================================================

screen byoa_setup_required():
    tag menu
    add "gui/game_menu.webp"

    if renpy.android:
        use byoa_android_importer_wizard(standalone=True)
    else:
        $ byoa_st = get_byoa_status()
        $ is_en = is_ui_en()

        frame:
            xalign 0.5
            yalign 0.5
            xsize 980
            background Frame("gui/mist/card.png", 24, 24)
            padding (44, 38)

            vbox:
                spacing 22
                xfill True

                hbox:
                    xfill True
                    vbox:
                        spacing 6
                        text ui_tr("BYOA  ·  资源未导入", "BYOA  ·  ASSETS NOT IMPORTED") size 13 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" kerning 2
                        text ui_tr("请先从本地原版《月姬 (2000)》导入游戏文件", "Import Assets From Your Local Tsukihime (2000) Copy") size 26 color "#eef4fa" font "fonts/lxgw_xihei.ttf"

                    hbox:
                        xalign 1.0
                        yalign 0.5
                        spacing 12

                        # Bilingual ZH / EN instant switcher
                        frame:
                            background Frame("gui/mist/seg_track.png", 18, 14)
                            padding (3, 3)
                            hbox:
                                spacing 2
                                button:
                                    action SetField(persistent, "ui_lang", "zh")
                                    xsize 58
                                    ysize 30
                                    background (Frame("gui/mist/pill_active.png", 14, 10) if not is_en else None)
                                    hover_background (Frame("gui/mist/pill_active.png", 14, 10) if not is_en else Frame("gui/mist/pill_hover.png", 14, 10))
                                    text "中文" size 12 color ("#ffffff" if not is_en else "#9ab0c8") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                button:
                                    action SetField(persistent, "ui_lang", "en")
                                    xsize 58
                                    ysize 30
                                    background (Frame("gui/mist/pill_active.png", 14, 10) if is_en else None)
                                    hover_background (Frame("gui/mist/pill_active.png", 14, 10) if is_en else Frame("gui/mist/pill_hover.png", 14, 10))
                                    text "EN" size 12 color ("#ffffff" if is_en else "#9ab0c8") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                        frame:
                            yalign 0.5
                            background Frame("gui/mist/pill_idle.png", 20, 14)
                            padding (14, 6)
                            text ui_tr("仅含开源引擎", "ENGINE ONLY") size 12 color "#c6d6e8" font "fonts/lxgw_xihei.ttf"

                add Solid("#dce8f51c", xsize=892, ysize=1)

                text ui_tr(
                    "本发行包不含任何原版图像、音频与剧本。运行导入工具指向你的原版目录（支持日文原盘、月箱、汉化版或英化版）即可本地构建：",
                    "This package contains no copyrighted art, audio, or script. Point the importer to your legally owned Tsukihime (2000) folder (JP / Tsukibako / CN / EN) to build locally:"
                ) size 15 color "#b8c7d8" font "fonts/lxgw_xihei.ttf" line_spacing 6

                frame:
                    xfill True
                    background Frame("gui/mist/seg_track.png", 20, 18)
                    padding (24, 18)

                    vbox:
                        spacing 10
                        for k, lbl_zh, lbl_en, desc_zh, desc_en in [
                            ("story",     "剧本（game/story/）",           "Script (game/story/)",           "支持 0.txt 与 nscript.dat，自动识别编码", "Supports 0.txt & nscript.dat with auto encoding"),
                            ("images",    "图像（game/images/）",          "Images (game/images/)",          "支持 arc.nsa / arc.sar 与散装目录",        "Supports arc.nsa / arc.sar or unpacked image/"),
                            ("title_art", "标题图（game/gui/）",           "Title Art (game/gui/)",          "从原版 title1.jpg 本地合成",               "Synthesized locally from original title1.jpg"),
                            ("portraits", "角色肖像（game/gui/portraits/）", "Portraits (game/gui/portraits/)", "从解包立绘本地裁切生成",                   "Cropped locally from extracted standing sprites"),
                            ("audio",     "音乐与音效（game/audio/，可选）", "Audio & BGM (game/audio/, opt.)", "支持 WAV / FLAC / OGG / MP3",             "Supports WAV / FLAC / OGG / MP3"),
                        ]:
                            $ ok = byoa_st.get(k, False)
                            fixed:
                                xfill True
                                ysize 28
                                add ("gui/mist/dot_mint.png" if ok else "gui/mist/dot_dim.png") xpos 0 yalign 0.5
                                text ui_tr(lbl_zh, lbl_en) xpos 24 yalign 0.5 size 14 color ("#e8f8f0" if ok else "#d4e0ee") font "fonts/lxgw_xihei.ttf"
                                text ui_tr(desc_zh, desc_en) xpos 330 yalign 0.5 size 13 color "#8496ab" font "fonts/lxgw_xihei.ttf"
                                text (ui_tr("已就绪", "Ready") if ok else ui_tr("缺失", "Missing")) xalign 1.0 yalign 0.5 size 13 color ("#8ee6c6" if ok else "#e0a2ac") font "fonts/lxgw_xihei.ttf"

                frame:
                    xfill True
                    background Frame("gui/mist/card.png", 18, 18)
                    padding (22, 16)
                    vbox:
                        spacing 6
                        text ui_tr("导入方式：", "How to import:") size 13 color "#8ea2b8" font "fonts/lxgw_xihei.ttf"
                        text ui_tr(
                            "1. 双击同目录下的 BYOA_Importer.exe，选择原版《月姬》目录一键导入（免装 Python）",
                            "1. Launch BYOA_Importer.exe in this folder and select your Tsukihime (2000) directory (no Python needed)"
                        ) size 15 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                        text ui_tr(
                            "2. 开发者命令行：pwsh -File import_assets.ps1 -Source \"<原版目录>\"",
                            "2. CLI (developers): pwsh -File import_assets.ps1 -Source \"<Tsukihime_Dir>\""
                        ) size 13 color "#9fb2c8" font "fonts/lxgw_xihei.ttf"

                hbox:
                    xfill True
                    yalign 0.5

                    vbox:
                        spacing 4
                        yalign 0.5
                        hbox:
                            spacing 12
                            yalign 0.5
                            text f"v{config.version}" size 12 color "#7e92a8" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            text "·" size 12 color "#5f7288" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            button:
                                action OpenURL(OFFICIAL_GITHUB_URL)
                                background None
                                padding (0, 0)
                                text "GitHub" size 13 color "#9ec4e8" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf"
                            text "·" size 12 color "#5f7288" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            button:
                                action OpenURL(OFFICIAL_BILIBILI_URL)
                                background None
                                padding (0, 0)
                                text ui_tr("B 站主页", "Bilibili") size 13 color "#9ec4e8" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf"
                        text ui_tr("永久免费开源，谨防付费倒卖与过期搬运", "Free & open-source forever · Beware of paid resellers") size 12 color "#7c90a6" font "fonts/lxgw_xihei.ttf"

                    hbox:
                        xalign 1.0
                        spacing 14
                        button:
                            action Function(renpy.reload_script)
                            ysize 42
                            background Frame("gui/mist/pill_active.png", 20, 16)
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            padding (24, 0)
                            text ui_tr("重新检测", "Re-check") size 14 color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        button:
                            action Quit(confirm=False)
                            ysize 42
                            background Frame("gui/mist/pill_idle.png", 20, 16)
                            hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                            padding (24, 0)
                            text ui_tr("退出", "Quit") size 14 color "#d0dce8" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

        key "K_ESCAPE" action NullAction()
        key "K_AC_BACK" action NullAction()
        key "game_menu" action NullAction()


## ==============================================================================
## Android In-App BYOA Pack Importer Wizard (Touch-Optimized, Bilingual ZH / EN)
## Reusable both on first launch (standalone=True) and inside Preferences modal.
## ==============================================================================
screen byoa_android_reimport_modal():
    modal True
    zorder 260

    add Solid("#060a12e0")
    use byoa_android_importer_wizard(standalone=False)


screen byoa_android_importer_wizard(standalone=True):
    $ imp = bghd_importer_snapshot()
    $ imp_st = imp["state"]
    $ is_en = is_ui_en()
    $ byoa_st = get_byoa_status()
    $ free_b = bghd_get_available_storage_bytes()
    $ is_small = renpy.variant("small")
    $ card_w = 1480 if is_small else 1240
    $ inner_w = card_w - 88
    $ bar_w = inner_w - 48

    if imp_st in ("picking", "validating", "importing"):
        timer 0.15 repeat True action Function(bghd_importer_poll)

    frame:
        xalign 0.5
        yalign 0.5
        xsize card_w
        ymaximum 980
        background Frame("gui/mist/card.png", 26, 26)
        padding (44, 34)

        vbox:
            spacing 20
            xfill True

            # Header Row: Title + Bilingual Switcher + Free Storage Badge
            hbox:
                xfill True
                vbox:
                    spacing 6
                    text ui_tr("ANDROID BYOA  ·  资源导入向导", "ANDROID BYOA  ·  ASSET IMPORTER") size 16 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" kerning 2
                    text (
                        ui_tr("导入你的《月姬 (2000)》游戏资源", "Import Your Tsukihime (2000) Assets")
                        if standalone else
                        ui_tr("重新导入或更换游戏资源", "Re-import or Replace Game Assets")
                    ) size (32 if is_small else 28) color "#eef4fa" font "fonts/lxgw_xihei.ttf"

                hbox:
                    xalign 1.0
                    yalign 0.5
                    spacing 14

                    frame:
                        background Frame("gui/mist/seg_track.png", 20, 16)
                        padding (4, 4)
                        hbox:
                            spacing 4
                            button:
                                action SetField(persistent, "ui_lang", "zh")
                                xsize 84
                                ysize 48
                                background (Frame("gui/mist/pill_active.png", 16, 12) if not is_en else None)
                                hover_background (Frame("gui/mist/pill_active.png", 16, 12) if not is_en else Frame("gui/mist/pill_hover.png", 16, 12))
                                text "中文" size 17 color ("#ffffff" if not is_en else "#9ab0c8") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                            button:
                                action SetField(persistent, "ui_lang", "en")
                                xsize 84
                                ysize 48
                                background (Frame("gui/mist/pill_active.png", 16, 12) if is_en else None)
                                hover_background (Frame("gui/mist/pill_active.png", 16, 12) if is_en else Frame("gui/mist/pill_hover.png", 16, 12))
                                text "EN" size 17 color ("#ffffff" if is_en else "#9ab0c8") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    frame:
                        yalign 0.5
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        padding (18, 10)
                        text (f"Free {bghd_format_bytes(free_b)}" if is_en else f"可用空间 {bghd_format_bytes(free_b)}") size 16 color "#c6d6e8" font "fonts/lxgw_xihei.ttf"

            add Solid("#dce8f51c", xsize=inner_w, ysize=1)

            # ------------------------------------------------------------------
            # STATE 1: IDLE / FIRST-LAUNCH GUIDE & PACK SELECTION
            # ------------------------------------------------------------------
            if imp_st == "idle":
                text ui_tr(
                    "本安卓壳应用仅包含开源引擎，不含原版图像、音频与剧本。支持直接选择 PC 导出包（.bghd.zip）或原版游戏压缩包（.zip），自动识别并离线导入：",
                    "This shell APK contains only the open-source engine (zero copyrighted assets). Pick either a PC-exported .bghd.zip pack OR a raw Tsukihime .zip archive below:"
                ) size (19 if is_small else 17) color "#c2d0e0" font "fonts/lxgw_xihei.ttf" line_spacing 7

                # Compact 5-category BYOA readiness row
                frame:
                    xfill True
                    background Frame("gui/mist/seg_track.png", 22, 18)
                    padding (24, 16)

                    hbox:
                        xfill True
                        spacing 18
                        for k, lbl_zh, lbl_en in [
                            ("story",     "剧本", "Script"),
                            ("images",    "图像", "Images"),
                            ("title_art", "标题图", "Title"),
                            ("portraits", "肖像", "Portraits"),
                            ("audio",     "音频", "Audio"),
                        ]:
                            $ ok = byoa_st.get(k, False)
                            hbox:
                                spacing 10
                                yalign 0.5
                                add ("gui/mist/dot_mint.png" if ok else "gui/mist/dot_dim.png") yalign 0.5
                                text ui_tr(lbl_zh, lbl_en) size 18 color ("#e8f8f0" if ok else "#9cb0c6") font "fonts/lxgw_xihei.ttf" yalign 0.5
                                text (ui_tr("就绪", "OK") if ok else ui_tr("缺失", "—")) size 16 color ("#8ee6c6" if ok else "#e0a2ac") font "fonts/lxgw_xihei.ttf" yalign 0.5

                # Concise Dual-Mode Guide Card (PC .bghd.zip + No-PC Raw .zip)
                frame:
                    xfill True
                    background Frame("gui/mist/fc_meta_box.png", 18, 18)
                    padding (26, 18)
                    vbox:
                        spacing 10
                        text ui_tr("支持两种离线导入方式（单按钮自动识别 · 完整保留存档）：", "Two offline import modes (auto-detected · saves always preserved):") size 16 color "#8ea4bc" font "fonts/lxgw_xihei.ttf"
                        text ui_tr(
                            "方式 A（推荐 · PC 导出包 .bghd.zip）：用电脑版 BYOA_Importer 导出（约 60–110 MB，OGG 音乐、可选 2x 高清与扩展字库），拷贝后数秒导入。",
                            "Mode A (Recommended · PC .bghd.zip): Export via BYOA_Importer on PC (~60–110 MB, OGG audio, optional 2x HD & extra fonts), copy to phone, imports in seconds."
                        ) size (18 if is_small else 16) color "#eef4fa" font "fonts/lxgw_xihei.ttf" line_spacing 6
                        text ui_tr(
                            "方式 B（免电脑 · 手机直导原版 .zip）：将正版《月姬》文件夹（含 arc.nsa 与 0.txt / nscript.dat）打包为 .zip 后直接选择（无需解压；若含原版 WAV 音乐需预留约 400 MB 空间）。",
                            "Mode B (No PC · Raw Game .zip): Zip your Tsukihime folder (containing arc.nsa and 0.txt / nscript.dat) and pick it directly (~400 MB free space needed if WAV BGM is included)."
                        ) size (18 if is_small else 16) color "#d4e0ee" font "fonts/lxgw_xihei.ttf" line_spacing 6

                # Primary touch CTA + secondary controls
                hbox:
                    xfill True
                    yalign 0.5
                    spacing 18

                    button:
                        action Function(bghd_importer_start_pick)
                        ysize 74
                        background Frame("gui/mist/pill_active.png", 24, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 24, 18)
                        padding (34, 0)
                        text ui_tr("选择 .bghd.zip 或原版 .zip", "Select .bghd.zip or Raw .zip") size 22 color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    hbox:
                        xalign 1.0
                        yalign 0.5
                        spacing 14

                        button:
                            action OpenURL(OFFICIAL_GITHUB_URL)
                            ysize 62
                            background Frame("gui/mist/pill_idle.png", 20, 16)
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            padding (24, 0)
                            text "GitHub" size 18 color "#b8d2ec" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        button:
                            action OpenURL(OFFICIAL_BILIBILI_URL)
                            ysize 62
                            background Frame("gui/mist/pill_idle.png", 20, 16)
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            padding (24, 0)
                            text ui_tr("B 站主页", "Bilibili") size 18 color "#b8d2ec" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        if standalone:
                            button:
                                action Quit(confirm=False)
                                ysize 62
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("退出", "Quit") size 18 color "#d8b4bc" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        else:
                            button:
                                action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
                                ysize 62
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("关闭", "Close") size 18 color "#d0dce8" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 2: PICKING (Waiting for Android SAF Document Picker Result)
            # ------------------------------------------------------------------
            elif imp_st == "picking":
                frame:
                    xfill True
                    yminimum 240
                    background Frame("gui/mist/fc_meta_box.png", 20, 20)
                    padding (32, 32)

                    vbox:
                        xalign 0.5
                        yalign 0.5
                        spacing 16
                        text ui_tr("等待系统文件选择器返回…", "Waiting for Android File Picker...") size 26 color "#eef4fa" font "fonts/lxgw_xihei.ttf" xalign 0.5
                        text ui_tr("请在弹出的文件管理器中选择 .bghd.zip 数据包，或打包后的原版《月姬》.zip（建议存放在本机「下载」目录）。", "Pick your .bghd.zip pack or raw Tsukihime .zip archive in Android's file picker (local Downloads recommended).") size 18 color "#9eb3c8" font "fonts/lxgw_xihei.ttf" xalign 0.5 textalign 0.5

                hbox:
                    xalign 1.0
                    spacing 16
                    button:
                        action Function(bghd_importer_cancel)
                        ysize 66
                        background Frame("gui/mist/pill_idle.png", 22, 16)
                        hover_background Frame("gui/mist/pill_rose.png", 22, 16)
                        padding (30, 0)
                        text ui_tr("取消选择", "Cancel") size 20 color "#dce6f2" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 3: VALIDATING / IMPORTING (Live Progress Bar + SHA-256)
            # ------------------------------------------------------------------
            elif imp_st in ("validating", "importing"):
                $ pct = max(0, min(100, int(round(imp["progress"] * 100.0))))
                $ fill_w = int(round(bar_w * max(0.0, min(1.0, imp["progress"]))))

                frame:
                    xfill True
                    background Frame("gui/mist/fc_meta_box.png", 20, 20)
                    padding (24, 24)

                    vbox:
                        xfill True
                        spacing 16

                        hbox:
                            xfill True
                            text bghd_escape_tags(imp["stage_en"] if is_en else imp["stage_zh"]) substitute False size 22 color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            text f"{pct}%" size 28 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5

                        fixed:
                            xsize bar_w
                            ysize 20
                            add Frame("gui/mist/prog_track.png", 8, 0) xsize bar_w ysize 20
                            if fill_w > 0:
                                add Frame("gui/mist/prog_ciel.png", 8, 0) xsize max(16, fill_w) ysize 20

                        hbox:
                            xfill True
                            spacing 16
                            $ _raw_cur = (
                                (f"File: {imp['current_file']}" if is_en else f"当前条目：{imp['current_file']}")
                                if imp["current_file"] else
                                (imp["picked_name"] or ui_tr("正在初始化…", "Initializing..."))
                            )
                            $ _max_cur_chars = 66 if is_small else 50
                            $ _disp_cur = (_raw_cur[:(_max_cur_chars - 18)] + "..." + _raw_cur[-15:]) if len(_raw_cur) > _max_cur_chars else _raw_cur
                            text bghd_escape_tags(_disp_cur) substitute False size 16 color "#9bb0c6" font "fonts/lxgw_xihei.ttf" xmaximum (bar_w - 310)
                            if imp["files_total"] > 0 and imp["bytes_total"] > 0:
                                text f"{imp['files_done']} / {imp['files_total']}  ·  {bghd_format_bytes(imp['bytes_done'])} / {bghd_format_bytes(imp['bytes_total'])}" substitute False size 16 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0
                            elif imp["files_total"] > 0:
                                text f"{imp['files_done']} / {imp['files_total']}" substitute False size 16 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0
                            elif imp["bytes_total"] > 0:
                                text f"{bghd_format_bytes(imp['bytes_done'])} / {bghd_format_bytes(imp['bytes_total'])}" substitute False size 16 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0

                        text ui_tr("导入期间请保持应用在前台（原版 ZIP 本地转码约需 30–60 秒），完成后会自动原子切换并清理临时文件。", "Please keep the app in the foreground (raw ZIP conversion takes ~30–60s); files are swapped atomically when complete.") size 15 color "#7e93aa" font "fonts/lxgw_xihei.ttf"

                hbox:
                    xalign 1.0
                    button:
                        action Function(bghd_importer_cancel)
                        ysize 64
                        background Frame("gui/mist/pill_idle.png", 22, 16)
                        hover_background Frame("gui/mist/pill_rose.png", 22, 16)
                        padding (30, 0)
                        text ui_tr("取消导入", "Cancel Import") size 19 color "#e8b4be" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 4: ERROR DIAGNOSTICS
            # ------------------------------------------------------------------
            elif imp_st == "error":
                frame:
                    xfill True
                    background Frame("gui/mist/fc_meta_box.png", 20, 20)
                    padding (26, 22)

                    vbox:
                        xfill True
                        spacing 14
                        hbox:
                            spacing 12
                            yalign 0.5
                            add "gui/mist/dot_dim.png" yalign 0.5
                            text ui_tr("导入未完成 · 错误诊断", "Import Failed · Diagnostics") size 22 color "#f0b4be" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        text bghd_escape_tags(imp["error_en"] if is_en else imp["error_zh"]) substitute False size 20 color "#eef4fa" font "fonts/lxgw_xihei.ttf" line_spacing 7

                        if imp["error_detail"] or imp["error_code"]:
                            frame:
                                xsize (inner_w - 52)
                                clipping True
                                background Solid("#090e18aa")
                                padding (18, 14)
                                text bghd_escape_tags(f"[{imp['error_code'] or 'error'}] {imp['error_detail']}") substitute False size 15 color "#9eb2c6" font "fonts/lxgw_xihei.ttf" line_spacing 5 xmaximum (inner_w - 88) language "anywhere"

                        text ui_tr(
                            "排查建议：确认所选为未加密的 .bghd.zip 或包含 arc.nsa 与 0.txt/nscript.dat 的原版《月姬》.zip，且已完整保存到手机本地存储（勿直接从网盘流式打开；散装文件夹请先压缩为 .zip）。",
                            "Tip: Ensure you picked a non-encrypted .bghd.zip or raw Tsukihime .zip (with arc.nsa + 0.txt/nscript.dat) stored locally on your phone (zip loose folders first; avoid cloud streaming)."
                        ) size 16 color "#8ea2b8" font "fonts/lxgw_xihei.ttf" line_spacing 6

                hbox:
                    xfill True
                    spacing 16
                    button:
                        action Function(bghd_importer_start_pick)
                        ysize 70
                        background Frame("gui/mist/pill_active.png", 22, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 22, 18)
                        padding (32, 0)
                        text ui_tr("重新选择文件", "Try Another File") size 20 color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    hbox:
                        xalign 1.0
                        spacing 14
                        button:
                            action Function(bghd_importer_reset)
                            ysize 66
                            background Frame("gui/mist/pill_idle.png", 20, 16)
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            padding (28, 0)
                            text ui_tr("返回", "Back") size 19 color "#d6e2ef" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        if standalone:
                            button:
                                action Quit(confirm=False)
                                ysize 66
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("退出", "Quit") size 19 color "#e8b4be" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        else:
                            button:
                                action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
                                ysize 66
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("关闭", "Close") size 19 color "#d0dce8" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 5: DONE / READY TO LAUNCH
            # ------------------------------------------------------------------
            else:
                $ summ = imp.get("summary") or {}
                $ scounts = summ.get("counts") or {}
                $ opt_fonts = summ.get("optional_fonts") or []
                $ is_raw = (summ.get("source_mode") == "raw_zip")
                $ mode_tag = (ui_tr("手机原版直导", "Raw ZIP") if is_raw else ui_tr("PC 数据包", "PC Pack"))

                frame:
                    xfill True
                    background Frame("gui/mist/fc_meta_box.png", 20, 20)
                    padding (26, 22)

                    vbox:
                        xfill True
                        spacing 14
                        hbox:
                            spacing 12
                            yalign 0.5
                            add "gui/mist/dot_mint.png" yalign 0.5
                            text (
                                ui_tr("手机本地转换导入成功 · 已就绪", "On-Device Raw ZIP Import Complete")
                                if is_raw else
                                ui_tr("导入成功 · 全部文件已通过 SHA-256 校验", "Import Complete · All SHA-256 Checksums Verified")
                            ) size 22 color "#8ee6c6" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        hbox:
                            xfill True
                            spacing 24
                            text bghd_escape_tags(f"Mode: {mode_tag}  ·  Scale: {summ.get('scale_tier', '1x')}  ·  Audio: {summ.get('audio_format', 'ogg').upper()}" if is_en else f"方式：{mode_tag}  ·  画质：{summ.get('scale_tier', '1x')}  ·  音频：{summ.get('audio_format', 'ogg').upper()}") substitute False size 18 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                            text (f"Size: {bghd_format_bytes(summ.get('total_bytes', 0))}" if is_en else f"占用空间：{bghd_format_bytes(summ.get('total_bytes', 0))}") substitute False size 18 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0

                        text bghd_escape_tags(
                            f"Images: {scounts.get('images', '—')}  ·  Thumbs: {scounts.get('thumbs', '—')}  ·  Audio: {scounts.get('audio', '—')}  ·  Story Shards: {summ.get('story_shards', scounts.get('story_shards', '—'))}"
                            if is_en else
                            f"图像：{scounts.get('images', '—')}  ·  缩略图：{scounts.get('thumbs', '—')}  ·  音频：{scounts.get('audio', '—')}  ·  剧本分片：{summ.get('story_shards', scounts.get('story_shards', '—'))}"
                        ) substitute False size 16 color "#b4c5d8" font "fonts/lxgw_xihei.ttf"

                        if opt_fonts:
                            text bghd_escape_tags(f"Optional fonts included: {', '.join(opt_fonts)}" if is_en else f"已含扩展字库：{', '.join(opt_fonts)}") substitute False size 16 color "#9ec4e8" font "fonts/lxgw_xihei.ttf"

                        text (
                            ui_tr("首次启动将编译分片剧本（耗时数秒），之后秒开；日后也可在「设置 → 数据管理」更换 PC .bghd.zip（支持 OGG 压缩与 2x 高清），存档完全保留。", "First launch compiles sharded scripts (a few seconds). You can upgrade to a PC .bghd.zip (smaller OGG / 2x HD) anytime in Config -> Data with saves preserved.")
                            if is_raw else
                            ui_tr("首次启动将编译分片剧本（耗时数秒），之后秒开；所有已有存档均完整保留。", "First launch compiles sharded scripts (a few seconds); all existing saves are preserved.")
                        ) size 16 color "#8ea2b8" font "fonts/lxgw_xihei.ttf" line_spacing 5

                hbox:
                    xfill True
                    spacing 16
                    button:
                        action Function(bghd_importer_launch_after_import)
                        ysize 76
                        background Frame("gui/mist/pill_active.png", 24, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 24, 18)
                        padding (38, 0)
                        text ui_tr("立即启动游戏", "Launch Game") size 23 color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    button:
                        action Function(bghd_importer_quit_fallback)
                        xalign 1.0
                        yalign 0.5
                        ysize 62
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        padding (24, 0)
                        text ui_tr("退出并手动重开", "Quit & Reopen") size 17 color "#b8c7d8" font "fonts/lxgw_xihei.ttf" yalign 0.5

    # Android Back & Escape protection: never abort mid-extraction
    if imp_st in ("validating", "importing"):
        key "K_ESCAPE" action NullAction()
        key "K_AC_BACK" action NullAction()
        key "game_menu" action NullAction()
    elif not standalone and imp_st in ("idle", "error"):
        key "K_ESCAPE" action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
        key "K_AC_BACK" action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
        key "game_menu" action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
    elif imp_st == "error":
        key "K_ESCAPE" action Function(bghd_importer_reset)
        key "K_AC_BACK" action Function(bghd_importer_reset)
        key "game_menu" action Function(bghd_importer_reset)
    else:
        key "K_ESCAPE" action NullAction()
        key "K_AC_BACK" action NullAction()
        key "game_menu" action NullAction()
