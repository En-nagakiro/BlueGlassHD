## ==============================================================================
## core/stage_engine.rpy - Dual-Aspect Cinema Stage, 3-Slot Tachi, True Monocro,
##                         NScripter Transitions & 3-Layer Chapter Title Cards
## ==============================================================================

## Rollback-safe stage state (never mutate dicts in-place!)
default _stage_kind = "solid"        # "solid" | "bg" | "cg" | "word"
default _stage_name = "#000000"
default _stage_monocro = None        # None or "#rrggbb"
default _stage_ambient = "day"       # "day" | "sunset" | "night" | "deep_night"
default _stage_slots = {"l": None, "c": None, "r": None}
default _stage_render_prefs = None   # (aspect_mode, enable_ambient_lighting, enable_cinematic_motion)

init -2:
    ## Smooth cinematic camera drift transforms (when cinematic motion is enabled)
    transform tsuki_cg_drift_down:
        subpixel True
        xysize (1920, 1440)
        xalign 0.5
        yalign 0.02
        zoom 1.0
        easein 7.5 yalign 0.40

    transform tsuki_cg_drift_4x3:
        subpixel True
        xysize (1440, 1080)
        xalign 0.5
        yalign 0.5
        zoom 1.045
        yoffset 16
        easein 7.5 zoom 1.0 yoffset 0

    transform tsuki_bg_fit_16x9:
        xysize (1920, 1440)
        xalign 0.5
        yalign 0.5
        zoom 1.0

    transform tsuki_cg_fit_16x9:
        xysize (1920, 1440)
        xalign 0.5
        yalign 0.08
        zoom 1.0

    transform tsuki_fit_4x3:
        xysize (1440, 1080)
        xalign 0.5
        yalign 0.5
        zoom 1.0

    transform tsuki_solid_fit:
        xysize (1920, 1080)
        xalign 0.5
        yalign 0.5
        zoom 1.0

    ## Chapter day banner gentle fade-in (authentic NScripter 16-frame alpha ramp)
    transform tsuki_phase_day_fade(px, py, tw=720, th=90):
        xpos px
        ypos py
        xysize (tw, th)
        alpha 0.0
        easein 0.55 alpha 1.0

    ## Flashes
    define flash_red = Fade(0.08, 0.0, 0.28, color="#ff0000")
    define flash_white = Fade(0.08, 0.0, 0.28, color="#ffffff")
    define flash_black = Fade(0.15, 0.0, 0.35, color="#000000")

init -2 python:
    # Dedicated overlay layer above "master" (and below "screens") so 4:3 cinema pillars
    # cleanly mask wide sprites & directional CropMove/PushMove transitions without being dragged!
    renpy.add_layer("pillars", above="master", menu_clear=True)

    CINEMATIC_DRIFT_CGS = {
        "aki_e01", "aki_e01b", "ao_01", "ao_02", "ark_e01",
        "his_e08", "cmo_04a", "cmo_04b", "cmo_16", "cmo_20",
    }

    # NScripter semantics (matching Tsukihime 2000 0.txt effect types 0..14):
    #   0 / waitdisp   = defer display until the next transition (None)
    #   1 / nowaitdisp = immediate single-beat cut so consecutive flashes/cuts stay visible (Pause(0.05))
    #   2..5 / shutter = simultaneous multi-slat Venetian blinds (ImageDissolve procedural masks)
    #   6..9 / cartain = cascading pleated curtain wave (ImageDissolve procedural masks)
    #   10   / crossfade = smooth dissolve
    #   11..14 / scroll  = directional push
    _SHUTTER_DURS = {"fst": 0.35, "mid": 0.65, "slw": 1.20}
    _CARTAIN_DURS = {"fst": 0.40, "mid": 0.75, "slw": 1.35}

    TSUKI_TRANSITION_DURATIONS = {
        "nowaitdisp": 0.05,
        "waitdisp": 0.0,
        "crossfade_fst": 0.28,
        "crossfade_mid": 0.60,
        "crossfade_slw": 1.25,
        "lshutter_fst": _SHUTTER_DURS["fst"],
        "lshutter_mid": _SHUTTER_DURS["mid"],
        "lshutter_slw": _SHUTTER_DURS["slw"],
        "rshutter_fst": _SHUTTER_DURS["fst"],
        "rshutter_mid": _SHUTTER_DURS["mid"],
        "rshutter_slw": _SHUTTER_DURS["slw"],
        "tshutter_fst": _SHUTTER_DURS["fst"],
        "tshutter_mid": _SHUTTER_DURS["mid"],
        "tshutter_slw": _SHUTTER_DURS["slw"],
        "bshutter_fst": _SHUTTER_DURS["fst"],
        "bshutter_mid": _SHUTTER_DURS["mid"],
        "bshutter_slw": _SHUTTER_DURS["slw"],
        "lcartain_fst": _CARTAIN_DURS["fst"],
        "lcartain_mid": _CARTAIN_DURS["mid"],
        "lcartain_slw": _CARTAIN_DURS["slw"],
        "rcartain_fst": _CARTAIN_DURS["fst"],
        "rcartain_mid": _CARTAIN_DURS["mid"],
        "rcartain_slw": _CARTAIN_DURS["slw"],
        "tcartain_fst": _CARTAIN_DURS["fst"],
        "tcartain_mid": _CARTAIN_DURS["mid"],
        "tcartain_slw": _CARTAIN_DURS["slw"],
        "bcartain_fst": _CARTAIN_DURS["fst"],
        "bcartain_mid": _CARTAIN_DURS["mid"],
        "bcartain_slw": _CARTAIN_DURS["slw"],
        "lscroll_fst": 0.35,
        "lscroll_mid": 0.65,
        "lscroll_slw": 1.10,
        "rscroll_fst": 0.35,
        "rscroll_mid": 0.65,
        "rscroll_slw": 1.10,
        "tscroll_fst": 0.35,
        "tscroll_mid": 0.65,
        "tscroll_slw": 1.10,
        "bscroll_fst": 0.35,
        "bscroll_mid": 0.65,
        "bscroll_slw": 1.10,
        "flash_red": 0.36,
        "flash_white": 0.36,
        "flash_black": 0.50,
        "flash_blue": 0.33,
    }

    def _build_transition_table(aspect_tag):
        sh_h = f"gui/transitions/shutter_h_{aspect_tag}.png"
        cu_h = f"gui/transitions/curtain_h_{aspect_tag}.png"
        sh_v = "gui/transitions/shutter_v.png"
        cu_v = "gui/transitions/curtain_v.png"
        return {
            "nowaitdisp": Pause(0.05),
            "waitdisp": None,
            "crossfade_fst": Dissolve(0.28),
            "crossfade_mid": Dissolve(0.60),
            "crossfade_slw": Dissolve(1.25),
            # NScripter types 2..5: simultaneous multi-slat Venetian shutters
            "lshutter_fst": ImageDissolve(sh_h, _SHUTTER_DURS["fst"], ramplen=8, reverse=False),
            "lshutter_mid": ImageDissolve(sh_h, _SHUTTER_DURS["mid"], ramplen=8, reverse=False),
            "lshutter_slw": ImageDissolve(sh_h, _SHUTTER_DURS["slw"], ramplen=8, reverse=False),
            "rshutter_fst": ImageDissolve(sh_h, _SHUTTER_DURS["fst"], ramplen=8, reverse=True),
            "rshutter_mid": ImageDissolve(sh_h, _SHUTTER_DURS["mid"], ramplen=8, reverse=True),
            "rshutter_slw": ImageDissolve(sh_h, _SHUTTER_DURS["slw"], ramplen=8, reverse=True),
            "tshutter_fst": ImageDissolve(sh_v, _SHUTTER_DURS["fst"], ramplen=8, reverse=False),
            "tshutter_mid": ImageDissolve(sh_v, _SHUTTER_DURS["mid"], ramplen=8, reverse=False),
            "tshutter_slw": ImageDissolve(sh_v, _SHUTTER_DURS["slw"], ramplen=8, reverse=False),
            "bshutter_fst": ImageDissolve(sh_v, _SHUTTER_DURS["fst"], ramplen=8, reverse=True),
            "bshutter_mid": ImageDissolve(sh_v, _SHUTTER_DURS["mid"], ramplen=8, reverse=True),
            "bshutter_slw": ImageDissolve(sh_v, _SHUTTER_DURS["slw"], ramplen=8, reverse=True),
            # NScripter types 6..9: cascading pleated curtain blinds
            "lcartain_fst": ImageDissolve(cu_h, _CARTAIN_DURS["fst"], ramplen=8, reverse=False),
            "lcartain_mid": ImageDissolve(cu_h, _CARTAIN_DURS["mid"], ramplen=8, reverse=False),
            "lcartain_slw": ImageDissolve(cu_h, _CARTAIN_DURS["slw"], ramplen=8, reverse=False),
            "rcartain_fst": ImageDissolve(cu_h, _CARTAIN_DURS["fst"], ramplen=8, reverse=True),
            "rcartain_mid": ImageDissolve(cu_h, _CARTAIN_DURS["mid"], ramplen=8, reverse=True),
            "rcartain_slw": ImageDissolve(cu_h, _CARTAIN_DURS["slw"], ramplen=8, reverse=True),
            "tcartain_fst": ImageDissolve(cu_v, _CARTAIN_DURS["fst"], ramplen=8, reverse=False),
            "tcartain_mid": ImageDissolve(cu_v, _CARTAIN_DURS["mid"], ramplen=8, reverse=False),
            "tcartain_slw": ImageDissolve(cu_v, _CARTAIN_DURS["slw"], ramplen=8, reverse=False),
            "bcartain_fst": ImageDissolve(cu_v, _CARTAIN_DURS["fst"], ramplen=8, reverse=True),
            "bcartain_mid": ImageDissolve(cu_v, _CARTAIN_DURS["mid"], ramplen=8, reverse=True),
            "bcartain_slw": ImageDissolve(cu_v, _CARTAIN_DURS["slw"], ramplen=8, reverse=True),
            # NScripter types 11..14: directional scrolls
            "lscroll_fst": PushMove(0.35, "pushleft"),
            "lscroll_mid": PushMove(0.65, "pushleft"),
            "lscroll_slw": PushMove(1.10, "pushleft"),
            "rscroll_fst": PushMove(0.35, "pushright"),
            "rscroll_mid": PushMove(0.65, "pushright"),
            "rscroll_slw": PushMove(1.10, "pushright"),
            "tscroll_fst": PushMove(0.35, "pushup"),
            "tscroll_mid": PushMove(0.65, "pushup"),
            "tscroll_slw": PushMove(1.10, "pushup"),
            "bscroll_fst": PushMove(0.35, "pushdown"),
            "bscroll_mid": PushMove(0.65, "pushdown"),
            "bscroll_slw": PushMove(1.10, "pushdown"),
            "flash_red": Fade(0.08, 0.0, 0.28, color="#ff0000"),
            "flash_white": Fade(0.08, 0.0, 0.28, color="#ffffff"),
            "flash_black": Fade(0.15, 0.0, 0.35, color="#000000"),
            "flash_blue": Fade(0.08, 0.0, 0.25, color="#0044ff"),
        }

    TSUKI_TRANSITIONS = _build_transition_table("16x9")
    TSUKI_TRANSITIONS_4X3 = _build_transition_table("4x3")

    TSUKI_DIRECTIONAL_TRANS = {
        k for k in TSUKI_TRANSITIONS
        if any(tok in k for tok in ("shutter", "cartain", "scroll"))
    }

    # Uniform solid-color original backgrounds (ima_13 has blood-splatter edges so it keeps soft blur)
    TSUKI_SOLID_BG_COLORS = {
        "ima_10": "#000000",
        "ima_11": "#ffffff",
        "ima_11b": "#9d011f",
    }

    def tsuki_is_4x3():
        return getattr(persistent, "aspect_mode", "4x3_ambient") != "16x9_full"

    def tsuki_get_transition(name):
        if name is None:
            return None
        if not isinstance(name, str):
            return name
        table = TSUKI_TRANSITIONS_4X3 if tsuki_is_4x3() else TSUKI_TRANSITIONS
        return table.get(name, Dissolve(0.45))

    def _tsuki_resolve_trans_duration(trans, t_obj):
        if isinstance(trans, str) and trans in TSUKI_TRANSITION_DURATIONS:
            return float(TSUKI_TRANSITION_DURATIONS[trans])
        t_kwargs = getattr(t_obj, "kwargs", None) or {}
        if "time" in t_kwargs and isinstance(t_kwargs["time"], (int, float)):
            return float(t_kwargs["time"])
        t_args = getattr(t_obj, "args", None) or ()
        for arg in t_args:
            if isinstance(arg, (int, float)) and not isinstance(arg, bool):
                return float(arg)
        return float(getattr(t_obj, "delay", 0.45) or 0.45)

    def _current_stage_prefs():
        return (
            persistent.aspect_mode,
            bool(persistent.enable_ambient_lighting),
            bool(persistent.enable_cinematic_motion),
        )

    def _compute_monocro_matrix(hex_col):
        if not hex_col:
            return IdentityMatrix()
        # Authentic grayscale + tint on scene/tachi layers (never washes out NVL text!)
        return TintMatrix(hex_col) * SaturationMatrix(0.0)

    def _compute_ambient_matrix(ambient_key):
        if not persistent.enable_ambient_lighting:
            return IdentityMatrix()
        if ambient_key == "sunset":
            return TintMatrix("#fff2e8") * ContrastMatrix(1.02)
        elif ambient_key == "night":
            return TintMatrix("#eaf0ff") * BrightnessMatrix(-0.025) * ContrastMatrix(1.02)
        elif ambient_key == "deep_night":
            return TintMatrix("#dfe8ff") * BrightnessMatrix(-0.045) * ContrastMatrix(1.04)
        return IdentityMatrix()

    def _infer_ambient(bname):
        if bname.startswith("ima_"):
            return store._stage_ambient
        if bname.endswith("b"):
            return "sunset"
        elif bname.endswith("c"):
            return "night"
        elif bname.endswith(("d", "e", "f", "g")):
            return "deep_night"
        elif bname.endswith("a"):
            return "day"
        return "day"

    def _resolve_stage_displayable(kind, name):
        if kind == "bg":
            path = BG_FILES.get(name)
            return Image(path) if (path and renpy.loadable(path)) else Solid("#000000")
        elif kind == "cg":
            path = CG_FILES.get(name)
            return Image(path) if (path and renpy.loadable(path)) else Solid("#000000")
        elif kind == "word":
            path = WORD_FILES.get(name)
            return Image(path) if (path and renpy.loadable(path)) else Solid("#000000")
        else:
            col = name if (isinstance(name, str) and name.startswith("#")) else "#000000"
            return Solid(col)

    def _harmonize_pillar_solid(hex_col, monocro):
        """Derive a hue-matched ambient pillar fill + subtle edge hairline for pure-solid scenes."""
        raw = str(hex_col or "#000000").strip().lstrip("#").lower()
        if len(raw) == 3:
            raw = "".join(c * 2 for c in raw)
        try:
            r = int(raw[0:2], 16)
            g = int(raw[2:4], 16)
            b = int(raw[4:6], 16)
        except Exception:
            r, g, b = 0, 0, 0
        if r <= 8 and g <= 8 and b <= 8:
            return Solid("#000000", xsize=240, ysize=1080), None
        if r >= 245 and g >= 245 and b >= 245:
            # Soft cool pearl flanking white screens (ima_11 / #ffffff) without harsh black bars
            fill_col = "#d8dde6"
            rim_col = "#8ea2ba48"
        else:
            # Multiplicative darken preserves exact crimson/indigo hue (e.g., ima_11b #9d011f -> #620113)
            k = 0.62
            fill_col = f"#{int(round(r * k)):02x}{int(round(g * k)):02x}{int(round(b * k)):02x}"
            rim_col = f"#{min(255, int(round(r * 0.90 + 24))):02x}{min(255, int(round(g * 0.90 + 24))):02x}{min(255, int(round(b * 0.90 + 24))):02x}50"
        mat = _compute_monocro_matrix(monocro)
        return Transform(Solid(fill_col, xsize=240, ysize=1080), matrixcolor=mat), rim_col

    def tsuki_make_fullscreen_ambient_blur(base, blur_r=8.0, brightness=-0.56, saturation=0.45, monocro=None):
        """Downsampled GL2 FBO blur (360x270 -> blur -> 1920x1440) for low GPU overhead & zero border fade."""
        # Multiplicative dim preserves shadow gradations without crushing midtones to flat black
        dim_k = max(0.20, min(1.0, 1.0 + brightness * 0.85))
        c_hex = f"#{int(round(255 * dim_k)):02x}{int(round(255 * dim_k)):02x}{int(round(255 * min(1.0, dim_k * 1.06))):02x}"
        mat = _compute_monocro_matrix(monocro) * TintMatrix(c_hex) * BrightnessMatrix(-0.04) * SaturationMatrix(saturation)
        small = Flatten(
            Transform(base, xysize=(360, 270), blur=blur_r, matrixcolor=mat),
            drawable_resolution=False,
        )
        return Transform(small, crop=(16, 12, 328, 246), xysize=(1920, 1440), xalign=0.5, yalign=0.5)

    def _render_pillars(kind, name, monocro):
        """Render outer 240px left/right cinema bands on dedicated 'pillars' layer above master."""
        mode = persistent.aspect_mode
        if mode == "16x9_full":
            renpy.hide("pillar_left", layer="pillars")
            renpy.hide("pillar_right", layer="pillars")
            return

        if mode == "4x3_black":
            left_band = Solid("#000000", xsize=240, ysize=1080)
            right_band = Solid("#000000", xsize=240, ysize=1080)
        elif kind == "solid" or (kind == "bg" and name in TSUKI_SOLID_BG_COLORS):
            solid_hex = name if kind == "solid" else TSUKI_SOLID_BG_COLORS[name]
            fill_disp, rim_col = _harmonize_pillar_solid(solid_hex, monocro)
            if rim_col:
                left_band = Composite((240, 1080), (0, 0), fill_disp, (239, 0), Solid(rim_col, xsize=1, ysize=1080))
                right_band = Composite((240, 1080), (0, 0), fill_disp, (0, 0), Solid(rim_col, xsize=1, ysize=1080))
            else:
                left_band = fill_disp
                right_band = fill_disp
        else:
            # Downsample to 360x270 with 12px overscan margin -> small-radius FBO blur -> horizon-aligned side strips
            # (55x246 matches 240x1080 aspect 1:1 while keeping top/bottom aligned with the 4:3 center artwork;
            # multiplicative cool-slate TintMatrix dims gracefully without crushing foliage/shadows to flat black!)
            base = _resolve_stage_displayable(kind, name)
            mat = _compute_monocro_matrix(monocro) * TintMatrix("#6e7888") * BrightnessMatrix(-0.04) * SaturationMatrix(0.66)
            blurred_small = Flatten(
                Transform(base, xysize=(360, 270), blur=7.5, matrixcolor=mat),
                drawable_resolution=False,
            )
            left_strip = Transform(Crop((12, 12, 55, 246), blurred_small), xysize=(240, 1080))
            right_strip = Transform(Crop((293, 12, 55, 246), blurred_small), xysize=(240, 1080))
            left_band = Composite(
                (240, 1080),
                (0, 0), left_strip,
                (239, 0), Solid("#3b648f55", xsize=1, ysize=1080),
            )
            right_band = Composite(
                (240, 1080),
                (0, 0), right_strip,
                (0, 0), Solid("#3b648f55", xsize=1, ysize=1080),
            )

        renpy.show("pillar_left", what=left_band, at_list=[Transform(xpos=0, ypos=0)], zorder=25, layer="pillars")
        renpy.show("pillar_right", what=right_band, at_list=[Transform(xpos=1680, ypos=0)], zorder=25, layer="pillars")

    def _render_stage_bg(kind, name, monocro):
        base = _resolve_stage_displayable(kind, name)
        mat = _compute_monocro_matrix(monocro)
        mode = persistent.aspect_mode
        store._stage_render_prefs = _current_stage_prefs()

        if kind == "solid":
            disp = Transform(base, matrixcolor=mat)
            renpy.show("stage_bg", what=disp, at_list=[tsuki_solid_fit], zorder=10)
            return

        if mode == "16x9_full" and kind != "word":
            if persistent.enable_cinematic_motion and name in CINEMATIC_DRIFT_CGS:
                disp = Transform(base, matrixcolor=mat)
                renpy.show("stage_bg", what=disp, at_list=[tsuki_cg_drift_down], zorder=10)
            elif kind == "cg":
                disp = Transform(base, matrixcolor=mat)
                renpy.show("stage_bg", what=disp, at_list=[tsuki_cg_fit_16x9], zorder=10)
            else:
                disp = Transform(base, matrixcolor=mat)
                renpy.show("stage_bg", what=disp, at_list=[tsuki_bg_fit_16x9], zorder=10)
        else:
            # 4:3 zero-crop presentation (1440x1080 centered); optional subtle motion on iconic CGs
            disp = Transform(base, matrixcolor=mat)
            if kind != "word" and persistent.enable_cinematic_motion and name in CINEMATIC_DRIFT_CGS:
                renpy.show("stage_bg", what=disp, at_list=[tsuki_cg_drift_4x3], zorder=10)
            else:
                renpy.show("stage_bg", what=disp, at_list=[tsuki_fit_4x3], zorder=10)

    _TACHI_ZOOM_CACHE = {}

    def _get_tachi_zoom(path):
        """Compute exact vertical zoom so 1x (480px), 2x (960px), and 4x (1920px) sprites all fill 1080p identically."""
        z = _TACHI_ZOOM_CACHE.get(path)
        if z is not None:
            return z
        try:
            _, h = renpy.image_size(path)
            z = 1080.0 / float(h) if h and h > 0 else 0.5625
        except Exception:
            z = 0.5625
        _TACHI_ZOOM_CACHE[path] = z
        return z

    def _render_tachi_slot(slot, tname):
        tag = f"tachi_{slot}"
        if not tname:
            renpy.hide(tag)
            return
        path = TACHI_FILES.get(tname)
        if not path or not renpy.loadable(path):
            return

        if persistent.aspect_mode == "16x9_full":
            xpos_map = {"l": 480, "c": 960, "r": 1440}
        else:
            # Centered symmetrically inside the 1440px 4:3 frame (x=240..1680)
            xpos_map = {"l": 600, "c": 960, "r": 1320}

        mat = _compute_monocro_matrix(store._stage_monocro) * _compute_ambient_matrix(store._stage_ambient)
        t_zoom = _get_tachi_zoom(path)
        disp = Transform(
            Image(path),
            zoom=t_zoom,
            xpos=xpos_map[slot],
            xanchor=0.5,
            yalign=1.0,
            matrixcolor=mat,
        )
        renpy.show(tag, what=disp, zorder=20)

    def tsuki_clear_stage():
        store._stage_kind = "solid"
        store._stage_name = "#000000"
        store._stage_monocro = None
        store._stage_ambient = "day"
        store._stage_slots = {"l": None, "c": None, "r": None}
        for tag in ("tachi_l", "tachi_c", "tachi_r", "phase_a", "phase_b"):
            renpy.hide(tag)
        for ptag in ("pillar_left", "pillar_right"):
            renpy.hide(ptag, layer="pillars")
            renpy.hide(ptag)
        renpy.hide("stage_bg")
        renpy.show("stage_bg", what=Solid("#000000"), at_list=[tsuki_solid_fit], zorder=10)
        store._stage_render_prefs = _current_stage_prefs()

    def _apply_trans(trans):
        t = tsuki_get_transition(trans)
        if t is None:
            return
        if tsuki_is_4x3() and isinstance(trans, str) and trans in TSUKI_DIRECTIONAL_TRANS:
            dur = _tsuki_resolve_trans_duration(trans, t)
            renpy.with_statement({
                "master": t,
                "pillars": Dissolve(min(dur, 0.35)),
                None: Pause(dur),
            })
        else:
            renpy.with_statement(t)

    def tsuki_bg(name, trans="crossfade_mid"):
        # NScripter `bg` clears all active standing sprites
        for slot in ("l", "c", "r"):
            renpy.hide(f"tachi_{slot}")
        renpy.hide("phase_a")
        renpy.hide("phase_b")
        store._stage_slots = {"l": None, "c": None, "r": None}
        store._stage_kind = "bg"
        store._stage_name = name
        store._stage_ambient = _infer_ambient(name)

        if name.startswith("cmo_"):
            mark_cg_seen(name)

        _render_stage_bg("bg", name, store._stage_monocro)
        _render_pillars("bg", name, store._stage_monocro)
        _apply_trans(trans)

    def tsuki_cg(name, trans="crossfade_mid"):
        for slot in ("l", "c", "r"):
            renpy.hide(f"tachi_{slot}")
        renpy.hide("phase_a")
        renpy.hide("phase_b")
        store._stage_slots = {"l": None, "c": None, "r": None}
        store._stage_kind = "cg"
        store._stage_name = name
        mark_cg_seen(name)

        _render_stage_bg("cg", name, store._stage_monocro)
        _render_pillars("cg", name, store._stage_monocro)
        _apply_trans(trans)

    def tsuki_word_bg(name, trans="crossfade_mid"):
        for slot in ("l", "c", "r"):
            renpy.hide(f"tachi_{slot}")
        renpy.hide("phase_a")
        renpy.hide("phase_b")
        store._stage_slots = {"l": None, "c": None, "r": None}
        store._stage_kind = "word"
        store._stage_name = name

        _render_stage_bg("word", name, store._stage_monocro)
        _render_pillars("word", name, store._stage_monocro)
        _apply_trans(trans)

    def tsuki_solid(color_hex, trans="crossfade_mid"):
        for slot in ("l", "c", "r"):
            renpy.hide(f"tachi_{slot}")
        renpy.hide("phase_a")
        renpy.hide("phase_b")
        store._stage_slots = {"l": None, "c": None, "r": None}
        store._stage_kind = "solid"
        store._stage_name = color_hex

        _render_stage_bg("solid", color_hex, store._stage_monocro)
        _render_pillars("solid", color_hex, store._stage_monocro)
        _apply_trans(trans)

    def tsuki_ld(slot, tname, trans="crossfade_fst"):
        if slot not in ("l", "c", "r"):
            return
        new_slots = dict(store._stage_slots)
        new_slots[slot] = tname
        store._stage_slots = new_slots
        _render_tachi_slot(slot, tname)
        _apply_trans(trans)

    def tsuki_cl(slot, trans="crossfade_fst"):
        new_slots = dict(store._stage_slots)
        if slot == "a":
            for s in ("l", "c", "r"):
                new_slots[s] = None
                renpy.hide(f"tachi_{s}")
        elif slot in ("l", "c", "r"):
            new_slots[slot] = None
            renpy.hide(f"tachi_{slot}")
        store._stage_slots = new_slots
        _apply_trans(trans)

    def tsuki_monocro(color_hex, trans="crossfade_fst"):
        store._stage_monocro = color_hex
        _render_stage_bg(store._stage_kind, store._stage_name, color_hex)
        _render_pillars(store._stage_kind, store._stage_name, color_hex)
        for s, tname in store._stage_slots.items():
            if tname:
                _render_tachi_slot(s, tname)
        _apply_trans(trans)

    def tsuki_flash(color_hex="#ffffff"):
        renpy.with_statement(Fade(0.06, 0.0, 0.22, color=color_hex))

    def tsuki_cinematic_pulse(kind="red"):
        if not persistent.enable_cinematic_motion:
            return
        if kind == "red":
            renpy.with_statement(flash_red)
            renpy.with_statement(vpunch)
        elif kind == "white":
            renpy.with_statement(flash_white)

    def _refresh_context_stage_layers():
        # Hide before re-showing so no prior ATLTransform state leaks across 16:9 <-> 4:3 switches
        renpy.hide("stage_bg")
        # Clear any legacy pillars from older v2.0.4 saves that placed them on "master"
        renpy.hide("pillar_left")
        renpy.hide("pillar_right")
        _render_stage_bg(store._stage_kind, store._stage_name, store._stage_monocro)
        _render_pillars(store._stage_kind, store._stage_name, store._stage_monocro)
        for s, tname in store._stage_slots.items():
            if tname:
                renpy.hide(f"tachi_{s}")
                _render_tachi_slot(s, tname)
        store._stage_render_prefs = _current_stage_prefs()

    def tsuki_refresh_stage():
        """Re-render active gameplay stage immediately after changing aspect_mode / lighting in Preferences."""
        if getattr(renpy.context(), "_main_menu", False):
            return
        # ShowMenu("preferences") runs in a child _menu context; ONLY update underlying gameplay
        # context(s) (_menu == False) so we NEVER pollute the pause menu's master/pillars layers!
        saved_contexts = list(renpy.game.contexts)
        targets = [
            ctx for ctx in saved_contexts
            if not getattr(ctx, "_main_menu", False) and not getattr(ctx, "_menu", False)
        ]
        if not targets:
            return
        try:
            for ctx in targets:
                renpy.game.contexts[:] = [ctx]
                if renpy.showing("stage_bg"):
                    _refresh_context_stage_layers()
        finally:
            renpy.game.contexts[:] = saved_contexts

    def _tsuki_sync_stage_after_rollback(force=False):
        """Ensure stage layers match current aspect/ambient/motion prefs immediately after Rollback or Load."""
        ctx = renpy.game.context()
        if getattr(ctx, "init_phase", False) or getattr(ctx, "_main_menu", False) or getattr(ctx, "_menu", False):
            return
        if not renpy.showing("stage_bg"):
            return
        want_pillars = (persistent.aspect_mode != "16x9_full")
        has_pillars = bool(renpy.showing("pillar_left", layer="pillars") or renpy.showing("pillar_right", layer="pillars"))
        # Always refresh after rollback (Ren'Py delta rollback restores prior scene_lists even when
        # store._stage_render_prefs didn't differ between two consecutive old checkpoints!).
        if (
            force
            or getattr(renpy.game, "after_rollback", False)
            or (want_pillars != has_pillars)
            or getattr(store, "_stage_render_prefs", None) != _current_stage_prefs()
        ):
            _refresh_context_stage_layers()

    def _compute_phase_card_rect(path, side, is_day_badge=False):
        """
        Compute aspect-preserving 1080p rect (x, y, w, h) for NScripter phase cards
        (handles 320x88 horizontal banners, 320x480 vertical cards, and 320x40 day badges
        identically across 1x/4x assets and 4:3 / 16:9 modes without vertical/horizontal stretch).
        """
        try:
            iw, ih = renpy.image_size(path)
        except Exception:
            iw, ih = (1280, 160 if is_day_badge else 1920)
        tw = 720
        th = max(1, int(round(tw * (float(ih) / float(iw))))) if iw else (90 if is_day_badge else 1080)
        if persistent.aspect_mode == "16x9_full":
            px = 80 if side == "left" else (1920 - tw - 80)
        else:
            px = 240 if side == "left" else 960
        if is_day_badge:
            py = 108 if side == "left" else 990
        else:
            py = 1080 - th
        return px, py, tw, th

    config.after_load_callbacks.append(tsuki_refresh_stage)
    if _tsuki_sync_stage_after_rollback not in config.after_default_callbacks:
        config.after_default_callbacks.append(_tsuki_sync_stage_after_rollback)
    if _tsuki_sync_stage_after_rollback not in config.start_interact_callbacks:
        config.start_interact_callbacks.append(_tsuki_sync_stage_after_rollback)


## ==============================================================================
## Authentic 3-Layer Tsukihime Chapter Title Card Sequences
## ($phasebg + $phasetitle_a calligraphy + $phasetitle_b day badge)
## ==============================================================================
label tsuki_left_phase:
    nvl clear
    python:
        # 1. Background image wipes in from left
        if phase_bg:
            if phase_bg_kind == "cg" and phase_bg in CG_FILES:
                tsuki_cg(phase_bg, "lcartain_fst")
            elif phase_bg in BG_FILES:
                tsuki_bg(phase_bg, "lcartain_fst")
            else:
                tsuki_solid("#000000", "crossfade_fst")
        else:
            tsuki_solid("#000000", "crossfade_fst")

        # 2. Chapter title calligraphy on LEFT half (preserves exact native aspect ratio!)
        if phase_title_a and phase_title_a in WORD_FILES and renpy.loadable(WORD_FILES[phase_title_a]):
            p_a = WORD_FILES[phase_title_a]
            px_a, py_a, w_a, h_a = _compute_phase_card_rect(p_a, "left", is_day_badge=False)
            disp_a = Transform(Image(p_a), xysize=(w_a, h_a), xpos=px_a, ypos=py_a)
            renpy.show("phase_a", what=disp_a, zorder=22)
            _apply_trans("rcartain_fst")

        # 3. Day badge fades in at top-left (NScripter 0, 48 -> 240, 108 in 1080p 4:3)
        if phase_title_b and phase_title_b in WORD_FILES and renpy.loadable(WORD_FILES[phase_title_b]):
            p_b = WORD_FILES[phase_title_b]
            px_b, py_b, w_b, h_b = _compute_phase_card_rect(p_b, "left", is_day_badge=True)
            renpy.show("phase_b", what=Image(p_b), at_list=[tsuki_phase_day_fade(px_b, py_b, w_b, h_b)], zorder=23)

    $ renpy.pause(2.2)
    $ renpy.hide("phase_a")
    $ renpy.hide("phase_b")
    $ tsuki_solid("#000000", "crossfade_fst")
    $ renpy.pause(0.35)
    return


label tsuki_right_phase:
    nvl clear
    python:
        # 1. Background image wipes in from right
        if phase_bg:
            if phase_bg_kind == "cg" and phase_bg in CG_FILES:
                tsuki_cg(phase_bg, "rcartain_fst")
            elif phase_bg in BG_FILES:
                tsuki_bg(phase_bg, "rcartain_fst")
            else:
                tsuki_solid("#000000", "crossfade_fst")
        else:
            tsuki_solid("#000000", "crossfade_fst")

        # 2. Chapter title banner/calligraphy on RIGHT half (bottom-aligned, exact native aspect ratio!)
        if phase_title_a and phase_title_a in WORD_FILES and renpy.loadable(WORD_FILES[phase_title_a]):
            p_a = WORD_FILES[phase_title_a]
            px_a, py_a, w_a, h_a = _compute_phase_card_rect(p_a, "right", is_day_badge=False)
            disp_a = Transform(Image(p_a), xysize=(w_a, h_a), xpos=px_a, ypos=py_a)
            renpy.show("phase_a", what=disp_a, zorder=22)
            _apply_trans("lcartain_fst")

        # 3. Day badge fades in at bottom-right (NScripter 320, 440 -> 960, 990 in 1080p 4:3)
        if phase_title_b and phase_title_b in WORD_FILES and renpy.loadable(WORD_FILES[phase_title_b]):
            p_b = WORD_FILES[phase_title_b]
            px_b, py_b, w_b, h_b = _compute_phase_card_rect(p_b, "right", is_day_badge=True)
            renpy.show("phase_b", what=Image(p_b), at_list=[tsuki_phase_day_fade(px_b, py_b, w_b, h_b)], zorder=23)

    $ renpy.pause(2.2)
    $ renpy.hide("phase_a")
    $ renpy.hide("phase_b")
    $ tsuki_solid("#000000", "crossfade_fst")
    $ renpy.pause(0.35)
    return


label tsuki_center_phase:
    call tsuki_right_phase
    return
