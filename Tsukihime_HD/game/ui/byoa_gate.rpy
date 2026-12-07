## ==============================================================================
## ui/byoa_gate.rpy - First-Run BYOA Asset Setup & Android In-App Importer Wizard
## Calibrated Frosted Mist (single glass sheet + <=10% hairlines, zero eyebrows).
## Desktop: shows PC BYOA_Importer.exe / CLI setup screen.
## Android: shows touch-friendly bilingual .bghd.zip / raw .zip SAF Importer Wizard.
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
            xsize 960
            background Frame("gui/mist/card.png", 24, 24)
            padding (44, 36)

            vbox:
                spacing 20
                xfill True

                # Quiet literary header: Noto Serif SC title + muted subtitle + minimal language toggle
                hbox:
                    xfill True
                    yalign 0.5
                    hbox:
                        spacing 14
                        yalign 0.5
                        text ui_tr("月姬 Classic HD", "Tsukihime Classic HD") size 30 color "#eef4fa" font "fonts/notoserif_sc.otf" yalign 0.5
                        text ui_tr("资源未导入", "Assets Required") size 16 color "#8fa4bc" font "fonts/lxgw_xihei.ttf" yalign 0.72

                    hbox:
                        xalign 1.0
                        yalign 0.5
                        spacing 10
                        button:
                            action SetField(persistent, "ui_lang", "zh")
                            background None
                            padding (4, 4)
                            text "中文" size 14 color ("#eef4fa" if not is_en else "#7e92a8") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf"
                        text "/" size 14 color "#5a6d82" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        button:
                            action SetField(persistent, "ui_lang", "en")
                            background None
                            padding (4, 4)
                            text "EN" size 14 color ("#eef4fa" if is_en else "#7e92a8") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf"

                add Solid("#dceafa18", xsize=872, ysize=1)

                text ui_tr(
                    "本发行包仅含开源引擎，不含原版图像、音频与剧本。运行导入工具指向本地原版《月姬 (2000)》目录（支持日文原盘、月箱、汉化版或英化版）即可构建：",
                    "This package contains only the open-source engine (zero copyrighted assets). Point the importer to your local Tsukihime (2000) directory (JP / Tsukibako / CN / EN) to build:"
                ) size 15 color "#b8c7d8" font "fonts/lxgw_xihei.ttf" line_spacing 6

                add Solid("#dceafa18", xsize=872, ysize=1)

                # Flat borderless 5-category readiness rows inside the single mist sheet
                vbox:
                    spacing 10
                    xfill True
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
                            add ("gui/mist/dot_accent.png" if ok else "gui/mist/dot_dim.png") xpos 0 yalign 0.5
                            text ui_tr(lbl_zh, lbl_en) xpos 24 yalign 0.5 size 14 color ("#eef4fa" if ok else "#cbd7e5") font "fonts/lxgw_xihei.ttf"
                            text ui_tr(desc_zh, desc_en) xpos 330 yalign 0.5 size 13 color "#8496ab" font "fonts/lxgw_xihei.ttf"
                            text (ui_tr("已就绪", "Ready") if ok else ui_tr("缺失", "Missing")) xalign 1.0 yalign 0.5 size 13 color ("#a6c8e6" if ok else "#d8a0aa") font "fonts/lxgw_xihei.ttf"

                add Solid("#dceafa18", xsize=872, ysize=1)

                vbox:
                    spacing 6
                    xfill True
                    text ui_tr(
                        "1. 双击同目录 BYOA_Importer.exe，选择原版《月姬》目录导入（免装 Python）",
                        "1. Launch BYOA_Importer.exe in this folder and select your Tsukihime (2000) directory"
                    ) size 15 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                    text ui_tr(
                        "2. 命令行：pwsh -File import_assets.ps1 -Source \"<原版目录>\"",
                        "2. CLI: pwsh -File import_assets.ps1 -Source \"<Tsukihime_Dir>\""
                    ) size 13 color "#8fa4bc" font "fonts/lxgw_xihei.ttf"

                add Solid("#dceafa18", xsize=872, ysize=1)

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
                        text ui_tr("免费开源 · 仅含引擎", "Free & open-source · Engine only") size 12 color "#7c90a6" font "fonts/lxgw_xihei.ttf"

                    hbox:
                        xalign 1.0
                        spacing 12
                        button:
                            action Quit(confirm=False)
                            ysize 42
                            background Frame("gui/mist/pill_idle.png", 20, 16)
                            hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                            padding (22, 0)
                            text ui_tr("退出", "Quit") size 14 color "#c8d6e6" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        button:
                            action Function(renpy.reload_script)
                            ysize 42
                            background Frame("gui/mist/pill_active.png", 20, 16)
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            padding (24, 0)
                            text ui_tr("重新检测", "Re-check") size 14 color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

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
    $ card_w = 1440 if is_small else 1200
    $ inner_w = card_w - 96
    $ bar_w = inner_w

    if imp_st in ("picking", "validating", "importing"):
        timer 0.15 repeat True action Function(bghd_importer_poll)

    frame:
        xalign 0.5
        yalign 0.5
        xsize card_w
        ymaximum 960
        background Frame("gui/mist/card.png", 26, 26)
        padding (48, 38)

        vbox:
            spacing 22
            xfill True

            # Calm Scheme 1 Header Row: Noto Serif SC title + muted subtitle + minimal language toggle + free space
            hbox:
                xfill True
                yalign 0.5

                hbox:
                    spacing 16
                    yalign 0.5
                    text ui_tr("月姬 Classic HD", "Tsukihime Classic HD") size (36 if is_small else 32) color "#eef4fa" font "fonts/notoserif_sc.otf" yalign 0.5
                    text (
                        ui_tr("资源导入", "Asset Import")
                        if standalone else
                        ui_tr("重新导入资源", "Re-import Assets")
                    ) size (20 if is_small else 18) color "#8fa4bc" font "fonts/lxgw_xihei.ttf" yalign 0.68

                hbox:
                    xalign 1.0
                    yalign 0.5
                    spacing 20

                    text (f"Free {bghd_format_bytes(free_b)}" if is_en else f"可用空间 {bghd_format_bytes(free_b)}") size (17 if is_small else 15) color "#8ea4bc" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    add Solid("#dceafa18", xsize=1, ysize=22) yalign 0.5

                    hbox:
                        spacing 10
                        yalign 0.5
                        button:
                            action SetField(persistent, "ui_lang", "zh")
                            background None
                            padding (8, 8)
                            text "中文" size (18 if is_small else 16) color ("#eef4fa" if not is_en else "#7e92a8") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf"
                        text "/" size (17 if is_small else 15) color "#5a6d82" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        button:
                            action SetField(persistent, "ui_lang", "en")
                            background None
                            padding (8, 8)
                            text "EN" size (18 if is_small else 16) color ("#eef4fa" if is_en else "#7e92a8") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf"

            add Solid("#dceafa18", xsize=inner_w, ysize=1)

            # ------------------------------------------------------------------
            # STATE 1: IDLE / FIRST-LAUNCH GUIDE & PACK SELECTION
            # ------------------------------------------------------------------
            if imp_st == "idle":
                text ui_tr(
                    "本应用仅含开源引擎，不含原版图像、音频与剧本。选择 PC 导出包（.bghd.zip）或原版压缩包（.zip）即可离线导入，已有存档始终保留。",
                    "This app contains only the open-source engine (zero copyrighted assets). Pick either a PC-exported .bghd.zip pack or a raw Tsukihime .zip archive below; saves are always preserved."
                ) size (19 if is_small else 17) color "#b8c7d8" font "fonts/lxgw_xihei.ttf" line_spacing 7

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                # Borderless 5-category BYOA status strip
                hbox:
                    xfill True
                    spacing 22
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
                            add ("gui/mist/dot_accent.png" if ok else "gui/mist/dot_dim.png") yalign 0.5
                            text ui_tr(lbl_zh, lbl_en) size (18 if is_small else 16) color ("#eef4fa" if ok else "#9cb0c6") font "fonts/lxgw_xihei.ttf" yalign 0.5
                            text (ui_tr("就绪", "Ready") if ok else ui_tr("缺失", "—")) size (16 if is_small else 14) color ("#a6c8e6" if ok else "#d8a0aa") font "fonts/lxgw_xihei.ttf" yalign 0.5

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                # Clean borderless Dual-Mode Guide (zero nested boxes)
                vbox:
                    spacing 14
                    xfill True

                    vbox:
                        spacing 4
                        text ui_tr("方式 A · PC 导出包（.bghd.zip，推荐）", "Mode A · PC Pack (.bghd.zip, Recommended)") size (17 if is_small else 15) color "#a6c8e6" font "fonts/lxgw_xihei.ttf"
                        text ui_tr(
                            "通过电脑版 BYOA_Importer 导出（约 60–110 MB，OGG 音乐、可选 2x 高清与扩展字库），拷贝至手机后数秒完成校验导入。",
                            "Export via BYOA_Importer on PC (~60–110 MB, OGG audio, optional 2x HD & extra fonts), copy to phone, and import in seconds."
                        ) size (18 if is_small else 16) color "#dce6f2" font "fonts/lxgw_xihei.ttf" line_spacing 6

                    vbox:
                        spacing 4
                        text ui_tr("方式 B · 免电脑直导原版（.zip）", "Mode B · Direct Raw Archive (.zip, No PC)") size (17 if is_small else 15) color "#a6c8e6" font "fonts/lxgw_xihei.ttf"
                        text ui_tr(
                            "将原版《月姬》目录（含 arc.nsa 与 0.txt / nscript.dat）打包为无密码 .zip 后直接选择；含原版 WAV 音乐时需预留约 400 MB 空间。",
                            "Zip your Tsukihime folder (with arc.nsa and 0.txt / nscript.dat, no password) and pick it directly (~400 MB free space needed with WAV audio)."
                        ) size (18 if is_small else 16) color "#c2d0e0" font "fonts/lxgw_xihei.ttf" line_spacing 6

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                # Footer row: quiet links + exit/close on left, single restrained primary CTA on right
                hbox:
                    xfill True
                    yalign 0.5
                    spacing 16

                    hbox:
                        yalign 0.5
                        spacing 16

                        text f"v{config.version}" size (16 if is_small else 14) color "#7e92a8" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        text "·" size (16 if is_small else 14) color "#5a6d82" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        button:
                            action OpenURL(OFFICIAL_GITHUB_URL)
                            background None
                            padding (4, 10)
                            text "GitHub" size (17 if is_small else 15) color "#9ec4e8" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        text "·" size (16 if is_small else 14) color "#5a6d82" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        button:
                            action OpenURL(OFFICIAL_BILIBILI_URL)
                            background None
                            padding (4, 10)
                            text ui_tr("B 站主页", "Bilibili") size (17 if is_small else 15) color "#9ec4e8" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    hbox:
                        xalign 1.0
                        yalign 0.5
                        spacing 14

                        if standalone:
                            button:
                                action Quit(confirm=False)
                                ysize (64 if is_small else 56)
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("退出", "Quit") size (18 if is_small else 16) color "#c8d6e6" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        else:
                            button:
                                action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
                                ysize (64 if is_small else 56)
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("关闭", "Close") size (18 if is_small else 16) color "#c8d6e6" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        button:
                            action Function(bghd_importer_start_pick)
                            ysize (68 if is_small else 60)
                            background Frame("gui/mist/pill_active.png", 24, 18)
                            hover_background Frame("gui/mist/pill_hover.png", 24, 18)
                            padding (34, 0)
                            text ui_tr("选择 .bghd.zip 或原版 .zip", "Select .bghd.zip or Raw .zip") size (20 if is_small else 18) color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 2: PICKING (Waiting for Android SAF Document Picker Result)
            # ------------------------------------------------------------------
            elif imp_st == "picking":
                vbox:
                    xfill True
                    yminimum 220
                    yalign 0.5
                    spacing 14

                    null height 24
                    text ui_tr("等待系统文件选择器返回…", "Waiting for Android File Picker...") size (25 if is_small else 22) color "#eef4fa" font "fonts/lxgw_xihei.ttf" xalign 0.5
                    text ui_tr(
                        "请在弹出的文件管理器中选择 .bghd.zip 数据包，或打包后的原版《月姬》.zip（建议存放在本机「下载」目录）。",
                        "Pick your .bghd.zip pack or raw Tsukihime .zip archive in Android's file picker (local Downloads recommended)."
                    ) size (18 if is_small else 16) color "#9eb3c8" font "fonts/lxgw_xihei.ttf" xalign 0.5 textalign 0.5 line_spacing 6
                    null height 24

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                hbox:
                    xalign 1.0
                    spacing 16
                    button:
                        action Function(bghd_importer_cancel)
                        ysize (64 if is_small else 56)
                        background Frame("gui/mist/pill_idle.png", 22, 16)
                        hover_background Frame("gui/mist/pill_rose.png", 22, 16)
                        padding (30, 0)
                        text ui_tr("取消选择", "Cancel") size (19 if is_small else 17) color "#dce6f2" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 3: VALIDATING / IMPORTING (Live Progress Bar + SHA-256)
            # ------------------------------------------------------------------
            elif imp_st in ("validating", "importing"):
                $ pct = max(0, min(100, int(round(imp["progress"] * 100.0))))
                $ fill_w = int(round(bar_w * max(0.0, min(1.0, imp["progress"]))))

                vbox:
                    xfill True
                    spacing 18

                    hbox:
                        xfill True
                        text bghd_escape_tags(imp["stage_en"] if is_en else imp["stage_zh"]) substitute False size (22 if is_small else 20) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        text f"{pct}%" size (26 if is_small else 24) color "#a6c8e6" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5

                    fixed:
                        xsize bar_w
                        ysize 16
                        add Frame("gui/mist/prog_track.png", 8, 0) xsize bar_w ysize 16
                        if fill_w > 0:
                            add Frame("gui/mist/prog_ciel.png", 8, 0) xsize max(16, fill_w) ysize 16

                    hbox:
                        xfill True
                        spacing 16
                        $ _mc = 66 if is_small else 50
                        $ _raw_cur = ((f"File: {imp['current_file']}" if is_en else f"当前条目：{imp['current_file']}") if imp["current_file"] else (imp["picked_name"] or ui_tr("正在初始化…", "Initializing...")))
                        $ _disp_cur = (_raw_cur[:(_mc - 18)] + "..." + _raw_cur[-15:]) if len(_raw_cur) > _mc else _raw_cur
                        text bghd_escape_tags(_disp_cur) substitute False size (16 if is_small else 15) color "#9bb0c6" font "fonts/lxgw_xihei.ttf" xmaximum (bar_w - 310)
                        if imp["files_total"] > 0 and imp["bytes_total"] > 0:
                            text f"{imp['files_done']} / {imp['files_total']}  ·  {bghd_format_bytes(imp['bytes_done'])} / {bghd_format_bytes(imp['bytes_total'])}" substitute False size (16 if is_small else 15) color "#a6c8e6" font "fonts/lxgw_xihei.ttf" xalign 1.0
                        elif imp["files_total"] > 0:
                            text f"{imp['files_done']} / {imp['files_total']}" substitute False size (16 if is_small else 15) color "#a6c8e6" font "fonts/lxgw_xihei.ttf" xalign 1.0
                        elif imp["bytes_total"] > 0:
                            text f"{bghd_format_bytes(imp['bytes_done'])} / {bghd_format_bytes(imp['bytes_total'])}" substitute False size (16 if is_small else 15) color "#a6c8e6" font "fonts/lxgw_xihei.ttf" xalign 1.0

                    text ui_tr("导入期间请保持应用在前台（原版 ZIP 本地转码约需 30–60 秒），完成后会自动切换并清理临时文件。", "Please keep the app in the foreground (raw ZIP conversion takes ~30–60s); files are swapped atomically when complete.") size (15 if is_small else 14) color "#7e93aa" font "fonts/lxgw_xihei.ttf"

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                hbox:
                    xalign 1.0
                    button:
                        action Function(bghd_importer_cancel)
                        ysize (64 if is_small else 56)
                        background Frame("gui/mist/pill_idle.png", 22, 16)
                        hover_background Frame("gui/mist/pill_rose.png", 22, 16)
                        padding (30, 0)
                        text ui_tr("取消导入", "Cancel Import") size (18 if is_small else 16) color "#e0a8b2" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 4: ERROR DIAGNOSTICS
            # ------------------------------------------------------------------
            elif imp_st == "error":
                vbox:
                    xfill True
                    spacing 14
                    hbox:
                        spacing 12
                        yalign 0.5
                        add "gui/mist/dot_dim.png" yalign 0.5
                        text ui_tr("导入未完成 · 错误诊断", "Import Failed · Diagnostics") size (22 if is_small else 20) color "#e8aab4" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    text bghd_escape_tags(imp["error_en"] if is_en else imp["error_zh"]) substitute False size (19 if is_small else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf" line_spacing 7

                    if imp["error_detail"] or imp["error_code"]:
                        frame:
                            xsize inner_w
                            clipping True
                            background Solid("#090e1888")
                            padding (18, 14)
                            text bghd_escape_tags(f"[{imp['error_code'] or 'error'}] {imp['error_detail']}") substitute False size 15 color "#9eb2c6" font "fonts/lxgw_xihei.ttf" line_spacing 5 xmaximum (inner_w - 36) language "anywhere"

                    text ui_tr(
                        "排查建议：确认所选为未加密的 .bghd.zip 或包含 arc.nsa 与 0.txt/nscript.dat 的原版《月姬》.zip，且已完整保存到手机本地存储（勿直接从网盘流式打开；散装文件夹请先压缩为 .zip）。",
                        "Tip: Ensure you picked a non-encrypted .bghd.zip or raw Tsukihime .zip (with arc.nsa + 0.txt/nscript.dat) stored locally on your phone (zip loose folders first; avoid cloud streaming)."
                    ) size (16 if is_small else 14) color "#8ea2b8" font "fonts/lxgw_xihei.ttf" line_spacing 6

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                hbox:
                    xfill True
                    spacing 14

                    hbox:
                        spacing 12
                        button:
                            action Function(bghd_importer_reset)
                            ysize (64 if is_small else 56)
                            background Frame("gui/mist/pill_idle.png", 20, 16)
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            padding (28, 0)
                            text ui_tr("返回", "Back") size (18 if is_small else 16) color "#d6e2ef" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        if standalone:
                            button:
                                action Quit(confirm=False)
                                ysize (64 if is_small else 56)
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("退出", "Quit") size (18 if is_small else 16) color "#e0a8b2" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5
                        else:
                            button:
                                action [Function(bghd_importer_reset), Hide("byoa_android_reimport_modal")]
                                ysize (64 if is_small else 56)
                                background Frame("gui/mist/pill_idle.png", 20, 16)
                                hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                padding (26, 0)
                                text ui_tr("关闭", "Close") size (18 if is_small else 16) color "#d0dce8" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    button:
                        action Function(bghd_importer_start_pick)
                        xalign 1.0
                        ysize (68 if is_small else 60)
                        background Frame("gui/mist/pill_active.png", 22, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 22, 18)
                        padding (32, 0)
                        text ui_tr("重新选择文件", "Try Another File") size (19 if is_small else 17) color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

            # ------------------------------------------------------------------
            # STATE 5: DONE / READY TO LAUNCH
            # ------------------------------------------------------------------
            else:
                $ summ = imp.get("summary") or {}
                $ scounts = summ.get("counts") or {}
                $ opt_fonts = summ.get("optional_fonts") or []
                $ is_raw = (summ.get("source_mode") == "raw_zip")
                $ mode_tag = (ui_tr("手机原版直导", "Raw ZIP") if is_raw else ui_tr("PC 数据包", "PC Pack"))

                vbox:
                    xfill True
                    spacing 14
                    hbox:
                        spacing 12
                        yalign 0.5
                        add "gui/mist/dot_accent.png" yalign 0.5
                        text (
                            ui_tr("手机本地转换导入完成", "On-Device Raw ZIP Import Complete")
                            if is_raw else
                            ui_tr("导入完成 · 全部文件已通过 SHA-256 校验", "Import Complete · SHA-256 Verified")
                        ) size (22 if is_small else 20) color "#a6c8e6" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    hbox:
                        xfill True
                        spacing 24
                        text bghd_escape_tags(f"Mode: {mode_tag}  ·  Scale: {summ.get('scale_tier', '1x')}  ·  Audio: {summ.get('audio_format', 'ogg').upper()}" if is_en else f"方式：{mode_tag}  ·  画质：{summ.get('scale_tier', '1x')}  ·  音频：{summ.get('audio_format', 'ogg').upper()}") substitute False size (18 if is_small else 16) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                        text (f"Size: {bghd_format_bytes(summ.get('total_bytes', 0))}" if is_en else f"占用空间：{bghd_format_bytes(summ.get('total_bytes', 0))}") substitute False size (18 if is_small else 16) color "#a6c8e6" font "fonts/lxgw_xihei.ttf" xalign 1.0

                    text bghd_escape_tags(
                        f"Images: {scounts.get('images', '—')}  ·  Thumbs: {scounts.get('thumbs', '—')}  ·  Audio: {scounts.get('audio', '—')}  ·  Story Shards: {summ.get('story_shards', scounts.get('story_shards', '—'))}"
                        if is_en else
                        f"图像：{scounts.get('images', '—')}  ·  缩略图：{scounts.get('thumbs', '—')}  ·  音频：{scounts.get('audio', '—')}  ·  剧本分片：{summ.get('story_shards', scounts.get('story_shards', '—'))}"
                    ) substitute False size (16 if is_small else 15) color "#b4c5d8" font "fonts/lxgw_xihei.ttf"

                    if opt_fonts:
                        text bghd_escape_tags(f"Optional fonts included: {', '.join(opt_fonts)}" if is_en else f"已含扩展字库：{', '.join(opt_fonts)}") substitute False size (16 if is_small else 14) color "#9ec4e8" font "fonts/lxgw_xihei.ttf"

                    text (
                        ui_tr("首次启动将编译分片剧本（耗时数秒），之后秒开；日后可在「设置 → 数据管理」更换 PC .bghd.zip，存档始终保留。", "First launch compiles sharded scripts (a few seconds). You can switch to a PC .bghd.zip anytime in Config -> Data with saves preserved.")
                        if is_raw else
                        ui_tr("首次启动将编译分片剧本（耗时数秒），之后秒开；所有已有存档均完整保留。", "First launch compiles sharded scripts (a few seconds); all existing saves are preserved.")
                    ) size (16 if is_small else 14) color "#8ea2b8" font "fonts/lxgw_xihei.ttf" line_spacing 5

                add Solid("#dceafa18", xsize=inner_w, ysize=1)

                hbox:
                    xfill True
                    spacing 16
                    button:
                        action Function(bghd_importer_quit_fallback)
                        yalign 0.5
                        ysize (62 if is_small else 54)
                        background Frame("gui/mist/pill_idle.png", 20, 16)
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        padding (24, 0)
                        text ui_tr("退出并手动重开", "Quit & Reopen") size (17 if is_small else 15) color "#b8c7d8" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    button:
                        action Function(bghd_importer_launch_after_import)
                        xalign 1.0
                        ysize (72 if is_small else 62)
                        background Frame("gui/mist/pill_active.png", 24, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 24, 18)
                        padding (38, 0)
                        text ui_tr("立即启动游戏", "Launch Game") size (22 if is_small else 19) color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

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
