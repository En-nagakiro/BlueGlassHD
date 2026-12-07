## ==============================================================================
## ui/screens.rpy - Plan A "Frosted Mist" (薄雾琉璃) Soft Minimalist Cinema UI
## Slender DengXian Typography + 2x Supersampled Rounded Glass + Pill Switches
## ==============================================================================

init offset = -1

init -1 python:
    def get_main_vol_pct():
        try:
            return int(round(_preferences.get_mixer("main") * 100))
        except Exception:
            return 100

    def get_bgm_vol_pct():
        try:
            return int(round(_preferences.get_mixer("music") * 100))
        except Exception:
            return 100

    def get_sfx_vol_pct():
        try:
            return int(round(_preferences.get_mixer("sfx") * 100))
        except Exception:
            return 100

    # Soft Morandi-pastel Heroine Portrait & Affection definitions (Plan 3: Near 2 + Far 3)
    NEAR_HEROINE_PROFILES = [
        ("arc",  "爱尔奎特", "ARCUEID", "ark_regard", "#dec894", [
            ("clear_ark_true", "s52a", "TRUE · 月姬",     "TRUE · Moon Princess"),
            ("clear_ark_good", "s53a", "GOOD · 黎明之月", "GOOD · Dawn Moon"),
        ]),
        ("ciel", "希耶尔",   "CIEL",    "ciel_regard", "#98c2e2", [
            ("clear_ciel_true", "s310", "TRUE · 日光",     "TRUE · Sunlight"),
            ("clear_ciel_good", "s308", "GOOD · 白昼之梦", "GOOD · Daydream"),
        ]),
    ]

    FAR_HEROINE_PROFILES = [
        ("akiha",  "远野秋叶", "AKIHA",  "akiha_regard",  "#d698a3", [
            ("clear_akiha_true", "s385", "TRUE · 苍之月",       "TRUE · Blue Moon"),
            ("clear_akiha_good", "s384", "NORMAL · 远方的苇莺", "NORMAL · Distant Warbler"),
        ]),
        ("hisui",  "翡翠",     "HISUI",  "hisui_regard",  "#9ac9cf", [
            ("clear_hisui_true", "s412", "TRUE · 真昼之月", "TRUE · Midday Moon"),
            ("clear_hisui_good", "s413", "GOOD · 日向之梦", "GOOD · Sunny Dream"),
        ]),
        ("kohaku", "琥珀",     "KOHAKU", "kohaku_regard", "#ddb692", [
            ("clear_kohaku_true", "s429", "TRUE · 向阳之庭", "TRUE · Sunny Garden"),
        ]),
    ]

    # True per-heroine max achievable affection & warm-portrait threshold from 0.txt
    HEROINE_AFFECTION_SPEC = {
        "ark_regard":    (19, 8),
        "ciel_regard":   (14, 6),
        "akiha_regard":  (12, 5),
        "hisui_regard":  (7,  4),
        "kohaku_regard": (5,  3),
    }

    def get_heroine_affection(var_name):
        try:
            return max(0, int(getattr(store, var_name, 0)))
        except Exception:
            return 0

    import math as _title_math
    import random as _title_random
    import time as _title_time

    class _TitleParallaxTracker(NoRollback):
        """
        Frame-rate independent exponentially damped mouse tracker for the title screen.
        Uses high-resolution perf_counter (QPC) timing and locks strictly to Ren'Py's
        per-frame counter (`config.frames`) so all depth layers rendered in the same
        frame share the exact same normalized offset in [-1, +1] with zero inter-layer
        tearing, zero Windows 15.6ms GetTickCount64 judder, and zero startup corner snap.
        """
        def __init__(self):
            self.cx = 0.0
            self.cy = 0.0
            self.last_t = None
            self.last_frame = None
            self.has_mouse = False

        def __getstate__(self):
            return {}

        def __setstate__(self, state):
            self.cx = 0.0
            self.cy = 0.0
            self.last_t = None
            self.last_frame = None
            self.has_mouse = False

        def get_offset(self):
            frame_id = getattr(config, "frames", None)
            if frame_id is not None and self.last_frame == frame_id:
                return self.cx, self.cy

            now = _title_time.perf_counter()
            try:
                mx, my = renpy.get_mouse_pos()
                mx_f, my_f = float(mx), float(my)
            except Exception:
                mx_f, my_f = 0.0, 0.0

            iface = getattr(renpy.display, "interface", None)
            mouse_focused = getattr(iface, "mouse_focused", True) if iface is not None else True

            if mx_f != 0.0 or my_f != 0.0:
                self.has_mouse = True

            # Keep title centered on cold startup / keyboard launch / unfocused window
            if (not self.has_mouse) or (not mouse_focused):
                tx, ty = 0.0, 0.0
            else:
                hw = max(1.0, float(config.screen_width) * 0.5)
                hh = max(1.0, float(config.screen_height) * 0.5)
                tx = max(-1.0, min(1.0, (mx_f - hw) / hw))
                ty = max(-1.0, min(1.0, (my_f - hh) / hh))

            if self.last_t is None:
                self.last_t = now
                self.last_frame = frame_id
                return self.cx, self.cy

            dt = now - self.last_t
            if dt > 0.0:
                # Gently resume smoothing after returning from submenus without snapping
                if dt > 0.25:
                    dt = 0.016
                k = 1.0 - _title_math.exp(-dt / 0.16)
                self.cx += (tx - self.cx) * k
                self.cy += (ty - self.cy) * k
                self.last_t = now
            self.last_frame = frame_id
            return self.cx, self.cy

    _TITLE_PARALLAX = _TitleParallaxTracker()

    class _TitleParallaxFn(NoRollback):
        """Pickle-safe, value-comparable ATL function driving soft 4-10px depth parallax."""
        def __init__(self, amp_x=6.0, amp_y=4.0):
            self.amp_x = float(amp_x)
            self.amp_y = float(amp_y)

        def __call__(self, trans, st, at):
            if renpy.variant("touch") or renpy.mobile:
                trans.xoffset = 0
                trans.yoffset = 0
                return None
            nx, ny = _TITLE_PARALLAX.get_offset()
            trans.subpixel = True
            trans.xoffset = -nx * self.amp_x
            trans.yoffset = -ny * self.amp_y
            return 0.0

        def __eq__(self, other):
            return (
                isinstance(other, _TitleParallaxFn)
                and self.amp_x == other.amp_x
                and self.amp_y == other.amp_y
            )

        def __hash__(self):
            return hash(("_TitleParallaxFn", self.amp_x, self.amp_y))

    class TitleParticleField(renpy.Displayable, NoRollback):
        """
        Stateless real-time GL2/ANGLE2 astronomical starry-night particle field.
        Renders breathing high-altitude star glints, occasional slender shooting stars
        with gossamer fading tails (every ~6-10s along sky edges), and ultra-fine
        moonlight / cloud-crevice dust motes (~0.15ms/frame, pickle-safe, reentrant).
        """

        _duplicatable = False
        _MCX = 1330.5
        _MCY = 495.5
        _MR = 346.0
        _img_cache = None
        _visit_imgs = None
        nosave = ["_img_cache", "_visit_imgs"]

        _SPRITE_PATHS = {
            "glint":         "gui/particles/star_glint.png",
            "dust":          "gui/particles/moon_dust.png",
            "dust_violet":   "gui/particles/moon_dust_violet.png",
            "meteor_silver": "gui/particles/meteor_silver.png",
            "meteor_cyan":   "gui/particles/meteor_cyan.png",
        }

        def __init__(self, preset="eclipse_mid", **properties):
            super(TitleParticleField, self).__init__(**properties)
            self.preset = preset
            self.specs, self.meteors, self.meteor_cycle, self.meteor_first_t = self._build_specs(preset)
            self._img_cache = None
            self._visit_imgs = None

        def __getstate__(self):
            return {"preset": self.preset}

        def __setstate__(self, state):
            super(TitleParticleField, self).__init__()
            self.preset = state["preset"]
            self.specs, self.meteors, self.meteor_cycle, self.meteor_first_t = self._build_specs(self.preset)
            self._img_cache = None
            self._visit_imgs = None

        def __eq__(self, other):
            return isinstance(other, TitleParticleField) and self.preset == other.preset

        def __hash__(self):
            return hash(("TitleParticleField", self.preset))

        @staticmethod
        def _build_specs(preset):
            W, H = 1920.0, 1080.0
            seed_map = {
                "default_sky":   20041,
                "default_dust":  20042,
                "eclipse_sky":   20043,
                "eclipse_mid":   20044,
                "eclipse_front": 20045,
            }
            rng = _title_random.Random(seed_map.get(preset, 20044))
            specs = []
            meteors = []
            meteor_cycle = 0.0
            meteor_first_t = 0.0

            def add_star(x0, y0, sc, alpha_pk, phase=None):
                ph0 = rng.uniform(0.0, 6.283) if phase is None else (phase * 6.283)
                specs.append((
                    "glint", float(x0), float(y0), 0.0, 0.0, 0.0,
                    0.0, 0.0, rng.uniform(0.0, 6.283),
                    rng.uniform(0.62, 1.12), float(ph0),
                    rng.uniform(-2.2, 2.2), rng.uniform(-1.4, 1.4),
                    float(sc), float(alpha_pk),
                ))

            def add_dust(kind, x0, y_bot, y_span, vy, sc, alpha_pk, phase=None):
                ph0 = rng.uniform(0.0, 1.0) if phase is None else (phase % 1.0)
                specs.append((
                    kind, float(x0), float(y_bot), float(y_span), float(vy), float(ph0),
                    rng.uniform(5.0, 13.0), rng.uniform(0.22, 0.46), rng.uniform(0.0, 6.283),
                    rng.uniform(0.75, 1.45), rng.uniform(0.0, 6.283),
                    0.0, 0.0,
                    float(sc), float(alpha_pk),
                ))

            def build_meteors(kind, tracks, intervals, first_t, len_range=(0.86, 1.12), thk_range=(0.58, 0.72), alpha_range=(0.76, 0.90)):
                t_cur = 0.0
                out = []
                n_tr = len(tracks)
                for idx, gap in enumerate(intervals):
                    x0, y0, x1, y1 = tracks[(idx * 2 + (idx // n_tr)) % n_tr]
                    jx = rng.uniform(-18.0, 18.0)
                    jy = rng.uniform(-10.0, 10.0)
                    sx0, sy0 = x0 + jx, y0 + jy
                    sx1, sy1 = x1 + jx * 0.85, y1 + jy * 0.85
                    ang = _title_math.atan2(sy1 - sy0, sx1 - sx0)
                    dur = rng.uniform(0.76, 0.94)
                    len_sc = rng.uniform(len_range[0], len_range[1])
                    thk_sc = rng.uniform(thk_range[0], thk_range[1])
                    apk = rng.uniform(alpha_range[0], alpha_range[1])
                    out.append((kind, t_cur, dur, sx0, sy0, sx1, sy1, ang, len_sc, thk_sc, apk))
                    t_cur += float(gap)
                return out, t_cur, float(first_t)

            if preset == "default_sky":
                # 1. Clean high-altitude celestial starlight glints breathing in open midnight sky
                glint_slots = [
                    (585, 185), (735, 118), (870, 205), (635, 425),
                    (810, 395), (705, 690), (1795, 185), (1840, 475),
                    (1765, 715),
                ]
                for i, (gx, gy) in enumerate(glint_slots):
                    add_star(
                        gx + rng.uniform(-18.0, 18.0),
                        gy + rng.uniform(-14.0, 14.0),
                        rng.uniform(0.23, 0.36),
                        rng.uniform(0.62, 0.92),
                        phase=(i / float(len(glint_slots))) + rng.uniform(0.0, 0.08),
                    )

                # 2. Occasional slender silver-white shooting star along midnight sky edges (every 6.4-9.6s)
                default_tracks = [
                    (935.0,  62.0,  555.0, 255.0),
                    (1902.0, 52.0, 1708.0, 222.0),
                    (1145.0, 34.0,  775.0, 148.0),
                    (830.0, 255.0,  545.0, 465.0),
                    (1892.0, 250.0, 1776.0, 490.0),
                ]
                default_gaps = [7.4, 8.9, 6.4, 9.6, 7.1, 8.5, 6.8, 9.3, 7.8, 6.5]
                meteors, meteor_cycle, meteor_first_t = build_meteors("meteor_silver", default_tracks, default_gaps, first_t=3.0)

            elif preset == "default_dust":
                # Sparse rising ultra-fine silver-blue moonlight dust motes
                for i in range(14):
                    band_x = 510.0 + (i + rng.uniform(0.18, 0.82)) * ((W - 550.0) / 14.0)
                    y_bot = rng.uniform(660.0, H + 25.0)
                    y_span = rng.uniform(360.0, 620.0)
                    add_dust(
                        "dust", band_x, y_bot, y_span,
                        rng.uniform(9.0, 17.0),
                        rng.uniform(0.16, 0.28),
                        rng.uniform(0.36, 0.68),
                        phase=(i / 14.0) + rng.uniform(0.0, 0.06),
                    )

            elif preset == "eclipse_sky":
                # 1. High-altitude celestial star glints strictly in open upper cobalt sky
                glint_slots_e = [
                    (575, 190), (725, 128), (865, 225), (650, 385),
                    (845, 420), (1685, 118), (1790, 175), (1835, 395),
                ]
                for i, (gx, gy) in enumerate(glint_slots_e):
                    add_star(
                        gx + rng.uniform(-16.0, 16.0),
                        gy + rng.uniform(-12.0, 12.0),
                        rng.uniform(0.25, 0.39),
                        rng.uniform(0.68, 0.95),
                        phase=(i / float(len(glint_slots_e))) + rng.uniform(0.0, 0.08),
                    )

                # 2. Occasional slender pale-cyan shooting star across upper cobalt sky edges (every 6.3-9.7s)
                eclipse_tracks = [
                    (940.0,  56.0,  565.0, 248.0),
                    (1902.0, 56.0, 1705.0, 224.0),
                    (1140.0, 32.0,  770.0, 146.0),
                    (845.0, 220.0,  560.0, 415.0),
                    (1904.0, 155.0, 1768.0, 365.0),
                ]
                eclipse_gaps = [7.8, 6.6, 9.4, 7.2, 8.7, 6.3, 9.7, 7.5, 8.2, 6.9]
                meteors, meteor_cycle, meteor_first_t = build_meteors(
                    "meteor_cyan", eclipse_tracks, eclipse_gaps, first_t=3.2,
                    len_range=(0.94, 1.18), thk_range=(0.66, 0.78), alpha_range=(0.88, 0.98),
                )

            elif preset == "eclipse_mid":
                # Ultra-fine ice-blue & pale-violet light dust emerging gently from violet cloud sea crevices
                total_mid = 30
                for i in range(total_mid):
                    kind = "dust" if (i % 2 == 0) else "dust_violet"
                    x0 = 540.0 + (i + rng.uniform(0.16, 0.84)) * ((W - 580.0) / float(total_mid))
                    y_bot = rng.uniform(740.0, H + 30.0)
                    y_span = rng.uniform(220.0, 420.0)
                    add_dust(
                        kind, x0, y_bot, y_span,
                        rng.uniform(11.0, 22.0),
                        rng.uniform(0.18, 0.32),
                        rng.uniform(0.48, 0.84),
                        phase=(i / float(total_mid)) + rng.uniform(0.0, 0.04),
                    )

            else:  # eclipse_front
                # Sparse foreground ultra-fine ice-blue & pale-violet light dust gliding over near mist
                total_fg = 11
                for i in range(total_fg):
                    kind = "dust" if (i % 2 == 0) else "dust_violet"
                    x0 = 590.0 + (i + rng.uniform(0.18, 0.82)) * ((W - 650.0) / float(total_fg))
                    y_bot = rng.uniform(880.0, H + 35.0)
                    y_span = rng.uniform(180.0, 300.0)
                    add_dust(
                        kind, x0, y_bot, y_span,
                        rng.uniform(18.0, 30.0),
                        rng.uniform(0.18, 0.32),
                        rng.uniform(0.36, 0.64),
                        phase=(i / float(total_fg)) + rng.uniform(0.0, 0.07),
                    )

            return specs, meteors, meteor_cycle, meteor_first_t

        def _ensure_imgs(self):
            if getattr(self, "_img_cache", None) is not None:
                return
            img_cache = {}
            needed = set()
            for sp in self.specs:
                needed.add(sp[0])
            for mp in self.meteors:
                needed.add(mp[0])
            for k in needed:
                path = self._SPRITE_PATHS.get(k)
                if path and renpy.loadable(path):
                    img_cache[k] = Image(path)
            self._img_cache = img_cache
            self._visit_imgs = list(img_cache.values())

        def visit(self):
            self._ensure_imgs()
            return list(self._visit_imgs) if self._visit_imgs else []

        def render(self, width, height, st, at):
            self._ensure_imgs()
            rv = renpy.Render(width, height)
            img_cache = self._img_cache
            if not img_cache:
                return rv

            base_renders = {}
            for k, img in img_cache.items():
                cr = renpy.render(img, width, height, st, at)
                bw, bh = cr.get_size()
                base_renders[k] = (cr, bw, bh, bw * 0.5, bh * 0.5)

            sin = _title_math.sin
            cos = _title_math.cos
            hypot = _title_math.hypot
            radians = _title_math.radians
            Matrix2D = renpy.display.matrix.Matrix2D
            add_blend = config.gl_blend_func.get("add")
            mcx, mcy, mr = self._MCX, self._MCY, self._MR
            is_default = self.preset.startswith("default_")

            # 1. Breathing high-altitude star glints & ultra-fine rising moonlight / crevice dust
            _is_mob = bool(renpy.mobile or renpy.variant("mobile"))
            _active_specs = self.specs[::2] if _is_mob else self.specs
            for spec in _active_specs:
                (kind, x0, y_bot, y_span, vy, ph0, sw_amp, sw_f, sw_p,
                 tw_f, tw_p, rot0, rot_sp, sc, alpha_pk) = spec
                entry = base_renders.get(kind)
                if entry is None:
                    continue

                if kind == "glint":
                    x = x0
                    y = y_bot
                    env = 1.0
                else:
                    prog = (ph0 + (st * vy) / y_span) % 1.0
                    y = y_bot - prog * y_span
                    x = x0 + sin(st * sw_f + sw_p) * sw_amp + cos(st * sw_f * 0.43 + sw_p) * (sw_amp * 0.35)
                    fi = 1.0 if prog >= 0.22 else (prog / 0.22)
                    fo = 1.0 if prog <= 0.72 else ((1.0 - prog) / 0.28)
                    env = (fi * fi * (3.0 - 2.0 * fi)) * (fo * fo * (3.0 - 2.0 * fo))

                # Soft left-menu readability guard (x < 520 fades smoothly so left UI text is spotless)
                if x < 520.0:
                    lx_t = max(0.0, (x - 380.0) / 140.0)
                    env *= lx_t * lx_t * (3.0 - 2.0 * lx_t)

                # Continuous moon-disc & `月姫` calligraphy corridor protection at live (x, y)
                d_moon = hypot(x - mcx, y - mcy)
                if kind == "glint":
                    if d_moon <= mr + 68.0:
                        continue
                    if d_moon < mr + 112.0:
                        gt = (d_moon - (mr + 68.0)) / 44.0
                        env *= gt * gt * (3.0 - 2.0 * gt)
                elif is_default:
                    if 145.0 < y < 805.0:
                        dx_logo = abs(x - mcx)
                        if dx_logo < 112.0:
                            continue
                        if dx_logo < 152.0:
                            lt = (dx_logo - 112.0) / 40.0
                            env *= lt * lt * (3.0 - 2.0 * lt)
                    if d_moon <= mr + 24.0:
                        continue
                    if d_moon < mr + 72.0:
                        mt = (d_moon - (mr + 24.0)) / 48.0
                        env *= mt * mt * (3.0 - 2.0 * mt)
                else:
                    if 150.0 < y < 790.0:
                        dx_logo = abs(x - mcx)
                        if dx_logo < 104.0:
                            continue
                        if dx_logo < 142.0:
                            lt = (dx_logo - 104.0) / 38.0
                            env *= lt * lt * (3.0 - 2.0 * lt)
                    if y < 695.0:
                        cloud_lift = max(0.0, (y - 635.0) / 60.0)
                        cloud_lift = cloud_lift * cloud_lift * (3.0 - 2.0 * cloud_lift)
                        if d_moon < mr + 48.0:
                            mt = max(0.0, (d_moon - (mr + 12.0)) / 36.0)
                            mt = mt * mt * (3.0 - 2.0 * mt)
                            env *= max(mt, cloud_lift)

                tw_raw = 0.5 + 0.5 * sin(st * tw_f + tw_p)
                if kind == "glint":
                    tw = 0.16 + 0.84 * (tw_raw ** 2.1)
                    cur_sc = sc * (0.86 + 0.16 * tw_raw)
                else:
                    tw = 0.52 + 0.48 * tw_raw
                    cur_sc = sc

                a = alpha_pk * env * tw
                if a <= 0.012:
                    continue

                base_cr, bw, bh, cx, cy = entry
                pr = renpy.Render(bw, bh)
                if kind == "glint":
                    ang = radians(rot0 + sin(st * 0.28 + sw_p) * rot_sp)
                    ca, sa = cos(ang), sin(ang)
                    r00, r01 = ca * cur_sc, -sa * cur_sc
                    r10, r11 = sa * cur_sc, ca * cur_sc
                    pr.reverse = Matrix2D(r00, r01, r10, r11)
                    pr.forward = Matrix2D(ca / cur_sc, sa / cur_sc, -sa / cur_sc, ca / cur_sc)
                    ocx = cx * r00 + cy * r01
                    ocy = cx * r10 + cy * r11
                else:
                    pr.reverse = Matrix2D(cur_sc, 0.0, 0.0, cur_sc)
                    pr.forward = Matrix2D(1.0 / cur_sc, 0.0, 0.0, 1.0 / cur_sc)
                    ocx = cx * cur_sc
                    ocy = cy * cur_sc

                pr.add_shader("renpy.alpha")
                pr.add_uniform("u_renpy_alpha", a)
                pr.add_uniform("u_renpy_over", 1.0)
                if add_blend is not None:
                    pr.add_property("blend_func", add_blend)
                pr.blit(base_cr, (0, 0))
                rv.subpixel_blit(pr, (x - ocx, y - ocy))

            # 2. Occasional slender astronomical shooting star along night-sky margins
            if self.meteors and self.meteor_cycle > 0.0 and st >= self.meteor_first_t:
                t_mod = (st - self.meteor_first_t) % self.meteor_cycle
                for mspec in self.meteors:
                    mkind, t_start, dur, mx0, my0, mx1, my1, mang, len_sc, thk_sc, mapk = mspec
                    dt_m = t_mod - t_start
                    if dt_m < 0.0:
                        dt_m += self.meteor_cycle
                    if dt_m > dur:
                        continue
                    entry = base_renders.get(mkind)
                    if entry is None:
                        continue

                    u = dt_m / dur
                    hx = mx0 + (mx1 - mx0) * u
                    hy = my0 + (my1 - my0) * u

                    # Swift ignition -> crisp luminous peak -> smooth atmospheric burn-out
                    if u < 0.18:
                        t_in = u / 0.18
                        m_env = t_in * t_in * (3.0 - 2.0 * t_in)
                    elif u > 0.52:
                        m_env = ((1.0 - u) / 0.48) ** 1.65
                    else:
                        m_env = 1.0

                    # Tail elongates quickly on entry and gently contracts as it extinguishes
                    if u < 0.26:
                        l_env = 0.42 + 0.58 * (u / 0.26)
                    elif u > 0.68:
                        l_env = 1.0 - 0.35 * ((u - 0.68) / 0.32)
                    else:
                        l_env = 1.0

                    a_m = mapk * m_env
                    if a_m <= 0.012:
                        continue

                    base_cr, bw, bh, _, cy = entry
                    px = bw * 0.89
                    py = cy
                    sx = len_sc * l_env
                    sy = thk_sc
                    ca, sa = cos(mang), sin(mang)
                    r00, r01 = ca * sx, -sa * sy
                    r10, r11 = sa * sx, ca * sy

                    pr = renpy.Render(bw, bh)
                    pr.reverse = Matrix2D(r00, r01, r10, r11)
                    pr.forward = Matrix2D(ca / sx, sa / sx, -sa / sy, ca / sy)
                    ocx = px * r00 + py * r01
                    ocy = px * r10 + py * r11

                    pr.add_shader("renpy.alpha")
                    pr.add_uniform("u_renpy_alpha", a_m)
                    pr.add_uniform("u_renpy_over", 1.0)
                    if add_blend is not None:
                        pr.add_property("blend_func", add_blend)
                    pr.blit(base_cr, (0, 0))
                    rv.subpixel_blit(pr, (hx - ocx, hy - ocy))

            renpy.redraw(self, 0.033 if _is_mob else 0)
            return rv

    TITLE_PARTICLES_DEFAULT_SKY = TitleParticleField("default_sky")
    TITLE_PARTICLES_DEFAULT_DUST = TitleParticleField("default_dust")
    TITLE_PARTICLES_ECLIPSE_SKY = TitleParticleField("eclipse_sky")
    TITLE_PARTICLES_ECLIPSE_MID = TitleParticleField("eclipse_mid")
    TITLE_PARTICLES_ECLIPSE_FRONT = TitleParticleField("eclipse_front")


## ==============================================================================
## Soft Fluid Micro-Motion
## ==============================================================================
transform menu_item_reveal(delay_sec=0.0):
    alpha 0.0 xoffset -8
    pause delay_sec
    easein 0.28 alpha 1.0 xoffset 0

transform choice_fade_in(idx=0):
    alpha 0.0 yoffset 8
    pause (idx * 0.05)
    easein 0.26 alpha 1.0 yoffset 0

transform modal_backdrop_fade:
    alpha 0.0
    easein 0.18 alpha 1.0

transform modal_editorial_in:
    alpha 0.0 yoffset 10
    easein 0.22 alpha 1.0 yoffset 0

# Default & Eclipse (月蝕) Animated Title Screen GL2 Parallax, Cloud & Lunar Aura Transforms
transform title_parallax_bg(amp_x=4.5, amp_y=3.2, base_zoom=1.014):
    subpixel True
    xalign 0.5
    yalign 0.5
    zoom base_zoom
    function _TitleParallaxFn(amp_x, amp_y)

transform title_parallax_layer(amp_x=6.0, amp_y=4.0):
    subpixel True
    function _TitleParallaxFn(amp_x, amp_y)

transform title_cloud_loop_ltr(period=60.0, y_pos=520, alpha_val=1.0, y_zoom=1.0):
    subpixel True
    ypos y_pos
    yzoom y_zoom
    alpha alpha_val
    xpos -2880
    linear period xpos -960
    repeat

transform title_corona_breathe:
    subpixel True
    blend "add"
    xpos 850
    ypos 16
    alpha 0.32
    easein_quad 3.6 alpha 0.68
    easeout_quad 3.6 alpha 0.32
    repeat

transform title_default_aura_breathe:
    subpixel True
    blend "add"
    xpos 850
    ypos 16
    alpha 0.18
    easein_quad 4.4 alpha 0.46
    easeout_quad 4.4 alpha 0.18
    repeat


## ==============================================================================
## Base Styles - Slender DengXian UI & Smooth Rounded Circular-Thumb Sliders
## ==============================================================================
style default:
    properties gui.text_properties()
    language gui.language

style input:
    properties gui.text_properties("input", accent=True)
    adjust_spacing False

style hyperlink_text:
    properties gui.text_properties("hyperlink", accent=True)
    hover_underline True

style gui_text:
    properties gui.text_properties("interface")

style button:
    background None
    padding (0, 0)
    hover_sound "audio/ui_hover.wav"
    activate_sound "audio/ui_click.wav"

style button:
    variant "touch"
    hover_sound None

style button_text is gui_text:
    properties gui.text_properties("button")
    yalign 0.5

style label_text is gui_text:
    properties gui.text_properties("label", accent=True)

style prompt_text is gui_text:
    properties gui.text_properties("prompt")

style bar:
    ysize 22
    left_bar Frame("gui/slider/hairline_fill.png", 6, 0)
    right_bar Frame("gui/slider/hairline_track.png", 6, 0)
    thumb "gui/slider/hairline_thumb.png"
    hover_thumb "gui/slider/hairline_thumb_hover.png"
    left_gutter 11
    right_gutter 11
    thumb_offset 11

style bar:
    variant "touch"
    ysize 44
    thumb Transform("gui/slider/hairline_thumb.png", zoom=2.0)
    hover_thumb Transform("gui/slider/hairline_thumb_hover.png", zoom=2.0)
    left_gutter 22
    right_gutter 22
    thumb_offset 22

style vbar:
    xsize 6
    top_bar Solid("#dce8f524")
    bottom_bar Solid("#a2c6e6")

style scrollbar:
    ysize 6
    base_bar Solid("#dce8f514")
    thumb Solid("#8fa6be66")
    hover_thumb Solid("#a2c6e6cc")

style scrollbar:
    variant "touch"
    ysize 10

style vscrollbar:
    xsize 6
    base_bar Solid("#dce8f514")
    thumb Solid("#8fa6be66")
    hover_thumb Solid("#a2c6e6cc")

style vscrollbar:
    variant "touch"
    xsize 10

style slider:
    ysize 22
    left_bar Frame("gui/slider/hairline_fill.png", 6, 0)
    right_bar Frame("gui/slider/hairline_track.png", 6, 0)
    thumb "gui/slider/hairline_thumb.png"
    hover_thumb "gui/slider/hairline_thumb_hover.png"
    left_gutter 11
    right_gutter 11
    thumb_offset 11

style slider:
    variant "touch"
    ysize 44
    thumb Transform("gui/slider/hairline_thumb.png", zoom=2.0)
    hover_thumb Transform("gui/slider/hairline_thumb_hover.png", zoom=2.0)
    left_gutter 22
    right_gutter 22
    thumb_offset 22

style vslider:
    xsize 22
    base_bar Solid("#dce8f528")
    thumb "gui/slider/hairline_thumb.png"
    thumb_offset 11

style frame:
    padding (0, 0)
    background None


## ==============================================================================
## Full-Screen Type-Moon NVL Screen (Pure Literary Canvas)
## ==============================================================================
screen nvl(dialogue, items=None):
    $ is_4x3 = (persistent.aspect_mode != "16x9_full")
    $ is_small = renpy.variant("small")
    $ veil_w = 1440 if is_4x3 else 1920
    $ col_w = (1320 if is_4x3 else 1560) if is_small else (1180 if is_4x3 else 1280)
    $ cur_font = get_story_font()
    $ cur_size = int(persistent.nvl_font_size)
    $ has_content = bool(dialogue or items)

    if has_content:
        window:
            style "nvl_window"
            xsize veil_w
            ysize 1080
            xalign 0.5
            ypos 0
            background Transform(Solid("#060a12"), alpha=persistent.nvl_opacity)
            padding (0, 0)

            vbox:
                xalign 0.5
                ypos (44 if is_small else 74)
                xsize col_w
                spacing (10 if is_small else 14)

                for d in dialogue:
                    window:
                        style "nvl_entry"
                        id d.window_id
                        background None
                        padding (0, 0)
                        xfill True
                        ysize None

                        text d.what:
                            id d.what_id
                            font cur_font
                            size cur_size
                            color "#eef4fa"
                            line_spacing (12 if is_small else 15)
                            outlines [(1, "#000000cc", 0, 1)]
                            adjust_spacing False

                if items:
                    null height 20
                    for i in items:
                        textbutton i.caption:
                            action i.action
                            style "nvl_button"


style nvl_window is empty
style nvl_entry is empty
style nvl_label is default
style nvl_dialogue is default
style nvl_button is button
style nvl_button_text is button_text


## ==============================================================================
## Fallback ADV Say Screen & Input Screen
## ==============================================================================
screen say(who, what):
    window:
        id "window"
        if who is not None:
            window:
                style "namebox"
                text who id "who"
        text what id "what" font get_story_font() size int(persistent.nvl_font_size)

style window is default
style say_label is default
style say_dialogue is default
style say_thought is say_dialogue
style namebox is default
style namebox_label is say_label

style window:
    xalign 0.5
    xfill True
    yalign gui.textbox_yalign
    ysize gui.textbox_height
    background Solid("#090d16e6")

style namebox:
    xpos gui.name_xpos
    xanchor gui.name_xalign
    xsize gui.namebox_width
    ypos gui.name_ypos
    ysize gui.namebox_height
    background Frame("gui/mist/pill_idle.png", 20, 14)
    padding (18, 6)

style say_label:
    properties gui.text_properties("name", accent=True)
    xalign gui.name_xalign
    yalign 0.5

style say_dialogue:
    properties gui.text_properties("dialogue")
    xpos gui.dialogue_xpos
    xsize gui.dialogue_width
    ypos gui.dialogue_ypos
    outlines [(1, "#000000cc", 0, 1)]
    line_spacing 8
    adjust_spacing False

screen input(prompt):
    style_prefix "input"
    window:
        vbox:
            xanchor gui.dialogue_text_xalign
            xpos gui.dialogue_xpos
            xsize gui.dialogue_width
            ypos gui.dialogue_ypos
            text prompt style "input_prompt"
            input id "input"

style input_prompt is default
style input_prompt:
    xalign gui.dialogue_text_xalign
    properties gui.text_properties("input_prompt")
style input:
    xalign gui.dialogue_text_xalign
    xmaximum gui.dialogue_width


## ==============================================================================
## Choice Screen - Silky Frosted Rounded Glass Capsules
## ==============================================================================
screen choice(items):
    style_prefix "choice"
    $ is_small = renpy.variant("small")
    $ is_touch = renpy.variant("touch")

    add Solid("#070b147a")

    vbox:
        xalign 0.5
        yalign 0.45
        spacing (20 if is_small else 16)

        for idx, i in enumerate(items):
            $ was_chosen = bool(i.chosen)

            button:
                action i.action
                hover_sound (None if is_touch else "audio/ui_hover.wav")
                activate_sound "audio/ui_choice.wav"
                xsize (1280 if is_small else 1040)
                ysize (90 if is_small else 68)
                background Frame("gui/mist/choice_idle.png", 22, 20)
                hover_background Frame("gui/mist/choice_hover.png", 22, 20)
                padding (0, 0)
                at choice_fade_in(idx)

                fixed:
                    xfill True
                    yfill True

                    if was_chosen:
                        hbox:
                            xpos 28
                            yalign 0.5
                            spacing 6
                            add Transform("gui/icons/check.png", zoom=(0.58 if is_small else 0.46)) yalign 0.5
                            text ui_tr("已选", "Seen") size (17 if is_small else 13) color "#92cfb9" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    text i.caption:
                        xalign 0.5
                        yalign 0.5
                        size (30 if is_small else 25)
                        color ("#9fb3c8" if was_chosen else "#eef4fa")
                        hover_color "#ffffff"
                        font get_story_font()
                        outlines [(1, "#00000088", 0, 1)]


## ==============================================================================
## Floating Soft Frosted Quick Menu (Desktop Zero-4:3-Overlap + Touch Safe Dock)
## ==============================================================================
default quick_menu = True

screen quick_menu():
    zorder 100

    if quick_menu and not main_menu and not renpy.showing("phase_a") and not renpy.showing("phase_b"):
        $ is_touch = renpy.variant("touch")
        $ is_small = renpy.variant("small")

        if is_touch:
            # Touch devices (Android phones & tablets): bottom-center frosted dock inset well clear
            # of Android's left/right swipe-back edge zones and bottom gesture navigation bar!
            $ touch_qbuttons = [
                (ui_tr("回溯", "BACK"),  Rollback()),
                (ui_tr("履历", "LOG"),   ShowMenu("history")),
                (ui_tr("快进", "SKIP"),  Skip()),
                (ui_tr("自动", "AUTO"),  Preference("auto-forward", "toggle")),
                (ui_tr("快存", "Q.S"),   QuickSave()),
                (ui_tr("快读", "Q.L"),   QuickLoad()),
                (ui_tr("隐藏", "HIDE"),  HideInterface()),
                (ui_tr("菜单", "MENU"),  ShowMenu("save")),
            ]
            frame:
                xalign 0.5
                yalign (0.955 if is_small else 0.968)
                background Frame("gui/mist/quick_pill.png", 24, 18)
                padding ((18, 8) if is_small else (16, 6))

                hbox:
                    spacing (12 if is_small else 10)
                    for label_text, act in touch_qbuttons:
                        button:
                            action act
                            ysize (60 if is_small else 48)
                            background None
                            hover_background Frame("gui/mist/nav_hover.png", 14, 12)
                            selected_background Frame("gui/mist/pill_active.png", 14, 12)
                            padding ((20, 0) if is_small else (16, 0))
                            text label_text size (20 if is_small else 16) color "#c8d6e6" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5
        else:
            $ qbuttons = [
                ("Q.SAVE", QuickSave()),
                ("Q.LOAD", QuickLoad()),
                ("SAVE", ShowMenu("save")),
                ("LOAD", ShowMenu("load")),
                ("AUTO", Preference("auto-forward", "toggle")),
                ("SKIP", Skip()),
                ("TREE", ShowMenu("flowchart")),
                ("LOG", ShowMenu("history")),
                ("CONFIG", ShowMenu("preferences")),
            ]

            if persistent.aspect_mode != "16x9_full":
                # 4:3 mode: sleek dark-frosted vertical dock centered cleanly inside the right 240px pillar (x=1680..1920)
                # Uses quick_pill.png (dark translucent glass) so controls stay legible over bright white/daytime pillars!
                frame:
                    xpos 1800
                    xanchor 0.5
                    yalign 0.96
                    xsize 104
                    background Frame("gui/mist/quick_pill.png", 20, 16)
                    padding (10, 12)

                    vbox:
                        xalign 0.5
                        spacing 4
                        for label_text, act in qbuttons:
                            button:
                                action act
                                xsize 84
                                ysize 30
                                background None
                                hover_background Frame("gui/mist/nav_hover.png", 12, 10)
                                padding (0, 0)
                                text label_text size 12 color "#b2c4d8" hover_color "#ffffff" selected_color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
            else:
                # 16:9 widescreen mode: compact bottom-right floating capsule
                frame:
                    xalign 0.988
                    yalign 0.990
                    background Frame("gui/mist/quick_pill.png", 20, 16)
                    padding (16, 6)

                    hbox:
                        spacing 14
                        for label_text, act in qbuttons:
                            button:
                                action act
                                background None
                                hover_background None
                                padding (2, 1)
                                text label_text size 12 color "#92a5ba" hover_color "#ffffff" selected_color "#a2c6e6" font "fonts/lxgw_xihei.ttf"


init python:
    config.overlay_screens.append("quick_menu")


## ==============================================================================
## Main Menu - Option B Asymmetric Title Screen with Soft Frosted Hover Pills
## ==============================================================================
screen main_menu():
    tag menu

    if not is_byoa_assets_installed():
        use byoa_setup_required
    else:
        $ newest = renpy.newest_slot()
        $ tsuki_unlocked = is_tsukishoku_unlocked()
        $ cleared_cnt = get_cleared_endings_count()
        $ is_small = renpy.variant("small")
        $ is_mob_fx = bool(renpy.mobile or renpy.variant("mobile"))
        $ mm_btn_w = 430 if is_small else 344
        $ mm_btn_h = 60 if is_small else 46
        $ mm_en_sz = 24 if is_small else 20
        $ mm_zh_sz = 19 if is_small else 15
        $ mm_zh_x = 308 if is_small else 248

        if tsuki_unlocked and renpy.loadable("gui/title_eclipse_moon.png") and renpy.loadable("gui/title_eclipse_kanji.png"):
            # Post-5-Route Clear (Eclipse / 月蝕): Cobalt-Violet Starry Sky + Depth Micro-Parallax
            add "gui/main_menu_eclipse_sky.webp" at title_parallax_bg(amp_x=4.0, amp_y=2.8, base_zoom=1.014)
            add TITLE_PARTICLES_ECLIPSE_SKY at title_parallax_layer(amp_x=4.0, amp_y=2.8)

            # Layer 1: Upper-sky moonlit cotton wisps (skipped on mobile to cut full-screen overdraw)
            if not is_mob_fx:
                fixed at title_parallax_layer(amp_x=5.0, amp_y=3.5):
                    xsize 1920
                    ysize 1080
                    hbox at title_cloud_loop_ltr(period=94.0, y_pos=0, alpha_val=0.86):
                        spacing 0
                        add "gui/title_cloud_high.png"
                        add "gui/title_cloud_high.png"
                        add "gui/title_cloud_high.png"

            # Layer 2: Radiant Full Moon + Breathing Additive Ice-Cyan / Amethyst Corona
            fixed at title_parallax_layer(amp_x=6.0, amp_y=4.2):
                xsize 1920
                ysize 1080
                add "gui/title_eclipse_moon.png" xpos 850 ypos 16
                add "gui/title_eclipse_corona.png" at title_corona_breathe

            # Layer 3: Billowing moonlit violet-lavender cumulus sea (3 tiles + vertical bottom overscan)
            fixed at title_parallax_layer(amp_x=7.5, amp_y=5.0):
                xsize 1920
                ysize 1080
                hbox at title_cloud_loop_ltr(period=56.0, y_pos=520, alpha_val=0.96, y_zoom=1.024):
                    spacing 0
                    add "gui/title_cloud_far.png"
                    add "gui/title_cloud_far.png"
                    add "gui/title_cloud_far.png"

            # Layer 4: Ultra-fine ice-blue & pale-violet cloud-crevice dust + foreground amethyst mist (lightened on mobile)
            add TITLE_PARTICLES_ECLIPSE_MID at title_parallax_layer(amp_x=8.0, amp_y=5.2)
            if not is_mob_fx:
                fixed at title_parallax_layer(amp_x=8.2, amp_y=5.4):
                    xsize 1920
                    ysize 1080
                    hbox at title_cloud_loop_ltr(period=34.0, y_pos=650, alpha_val=0.82, y_zoom=1.032):
                        spacing 0
                        add "gui/title_cloud_near.png"
                        add "gui/title_cloud_near.png"
                        add "gui/title_cloud_near.png"
                    add TITLE_PARTICLES_ECLIPSE_FRONT

            # Layer 5: Luminous alabaster `月姫` calligraphy strictly ABOVE all cloud layers (never occluded!)
            fixed at title_parallax_layer(amp_x=9.0, amp_y=5.8):
                xsize 1920
                ysize 1080
                add "gui/title_eclipse_kanji.png" xpos 1150 ypos 160

            # Layer 6: Fixed velvet-indigo left spine readability gradient (anchored to UI plane, 0px shift)
            add "gui/title_eclipse_left_veil.png" xpos 0 ypos 0
        elif tsuki_unlocked:
            # Post-Clear Legacy Eclipse Fallback (only for old/custom packs missing title_eclipse_moon/kanji;
            # keeps mist strictly below y=815 so `月姫` at y=215..789 is NEVER occluded by purple clouds!)
            fixed at title_parallax_bg(amp_x=4.0, amp_y=2.8, base_zoom=1.014):
                xsize 1920
                ysize 1080
                add Transform("gui/main_menu.webp", matrixcolor=TintMatrix("#cdc6ff") * BrightnessMatrix(-0.02))
            add TITLE_PARTICLES_ECLIPSE_SKY at title_parallax_layer(amp_x=4.0, amp_y=2.8)
            fixed at title_parallax_layer(amp_x=6.0, amp_y=4.2):
                xsize 1920
                ysize 1080
                add "gui/title_eclipse_corona.png" at title_corona_breathe
            fixed at title_parallax_layer(amp_x=7.5, amp_y=5.0):
                xsize 1920
                ysize 1080
                hbox at title_cloud_loop_ltr(period=42.0, y_pos=750, alpha_val=0.62, y_zoom=1.024):
                    spacing 0
                    add "gui/title_cloud_near.png"
                    add "gui/title_cloud_near.png"
                    add "gui/title_cloud_near.png"
            add TITLE_PARTICLES_ECLIPSE_MID at title_parallax_layer(amp_x=8.0, amp_y=5.4)
            add "gui/title_eclipse_left_veil.png" xpos 0 ypos 0
        else:
            # Default Astronomical Night Title Screen + Depth Micro-Parallax
            fixed at title_parallax_bg(amp_x=4.5, amp_y=3.2, base_zoom=1.014):
                xsize 1920
                ysize 1080
                add "gui/main_menu.webp"
                if renpy.loadable("gui/title_default_aura.png"):
                    fixed at title_parallax_layer(amp_x=1.5, amp_y=1.0):
                        xsize 1920
                        ysize 1080
                        add "gui/title_default_aura.png" at title_default_aura_breathe
            add TITLE_PARTICLES_DEFAULT_SKY at title_parallax_layer(amp_x=5.5, amp_y=3.8)
            add TITLE_PARTICLES_DEFAULT_DUST at title_parallax_layer(amp_x=9.0, amp_y=6.0)

        # Editorial Epigraph & Edition Header (Top-Left Spine X=136)
        vbox:
            xpos 136
            ypos (100 if is_small else 148)
            spacing 12

            text "CLASSIC HD  ·  BYOA EDITION" size (15 if is_small else 12) color ("#bab4ec" if tsuki_unlocked else "#8398b0") font "fonts/lxgw_xihei.ttf" kerning 2

            vbox:
                spacing 4
                text "Blue Blue Glass Moon," size (34 if is_small else 30) color ("#f5f4ff" if tsuki_unlocked else "#eaf1f9") font "fonts/lora_italic.ttf"
                text "Under The Crimson Air." size (34 if is_small else 30) color ("#d0c4f8" if tsuki_unlocked else "#a4bdd6") font "fonts/lora_italic.ttf"

            fixed:
                xsize 280
                ysize 2
                add Solid(("#d8ccff38" if tsuki_unlocked else "#dce8f528"), xsize=280, ysize=1) yalign 0.5
                add Solid(("#c6a8ff" if tsuki_unlocked else "#a2c6e6"), xsize=44, ysize=2) yalign 0.5

        # Soft Rounded Frosted-Mist Hover Menu Column (Flush X=136 spine!)
        vbox:
            xpos 116
            ypos (288 if is_small else 360)
            spacing (6 if is_small else 4)

            $ cont_hov = Frame("gui/mist/nav_hover.png", 18, 16) if newest else None
            $ std_hov = Frame("gui/mist/nav_hover.png", 18, 16)
            $ quit_hov = Frame("gui/mist/nav_rose_hover.png", 18, 16)
            $ ecl_hov = Frame("gui/mist/nav_gold_hover.png", 18, 16)

            # 1. CONTINUE
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action (FileLoad(newest, confirm=False) if newest else None)
                background None
                hover_background cont_hov
                padding (0, 0)
                at menu_item_reveal(0.00)
                fixed:
                    xfill True
                    yfill True
                    text "CONTINUE" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color ("#dce6f2" if newest else "#485669") hover_color ("#ffffff" if newest else "#485669") insensitive_color "#485669"
                    if not is_ui_en():
                        text "继续" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color ("#8fa3ba" if newest else "#3a4656") hover_color ("#dce8f5" if newest else "#3a4656") insensitive_color "#3a4656"

            # 2. NEW GAME
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action Start()
                background None
                hover_background std_hov
                padding (0, 0)
                at menu_item_reveal(0.04)
                fixed:
                    xfill True
                    yfill True
                    text "NEW GAME" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color "#e8f0f9" hover_color "#ffffff"
                    if not is_ui_en():
                        text "初章" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#92a7be" hover_color "#eef4fa"

            # 3. LOAD GAME
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action ShowMenu("load")
                background None
                hover_background std_hov
                padding (0, 0)
                at menu_item_reveal(0.08)
                fixed:
                    xfill True
                    yfill True
                    text "LOAD GAME" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color "#dce6f2" hover_color "#ffffff"
                    if not is_ui_en():
                        text "读档" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#8fa3ba" hover_color "#dce8f5"

            # 4. FLOWCHART
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action ShowMenu("flowchart")
                background None
                hover_background std_hov
                padding (0, 0)
                at menu_item_reveal(0.12)
                fixed:
                    xfill True
                    yfill True
                    text "FLOWCHART" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color "#dce6f2" hover_color "#ffffff"
                    if not is_ui_en():
                        text "分支" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#8fa3ba" hover_color "#dce8f5"

            # 5. GALLERY
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action ShowMenu("cg_gallery")
                background None
                hover_background std_hov
                padding (0, 0)
                at menu_item_reveal(0.16)
                fixed:
                    xfill True
                    yfill True
                    text "GALLERY" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color "#dce6f2" hover_color "#ffffff"
                    if not is_ui_en():
                        text "画廊" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#8fa3ba" hover_color "#dce8f5"

            # 6. SOUND TEST
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action ShowMenu("music_room")
                background None
                hover_background std_hov
                padding (0, 0)
                at menu_item_reveal(0.20)
                fixed:
                    xfill True
                    yfill True
                    text "SOUND TEST" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color "#dce6f2" hover_color "#ffffff"
                    if not is_ui_en():
                        text "音乐" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#8fa3ba" hover_color "#dce8f5"

            # 7. CONFIG
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action ShowMenu("preferences")
                background None
                hover_background std_hov
                padding (0, 0)
                at menu_item_reveal(0.24)
                fixed:
                    xfill True
                    yfill True
                    text "CONFIG" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color "#dce6f2" hover_color "#ffffff"
                    if not is_ui_en():
                        text "设置" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#8fa3ba" hover_color "#dce8f5"

            # 8. QUIT
            button:
                xsize mm_btn_w
                ysize mm_btn_h
                action Quit(confirm=True)
                activate_sound "audio/ui_cancel.wav"
                background None
                hover_background quit_hov
                padding (0, 0)
                at menu_item_reveal(0.28)
                fixed:
                    xfill True
                    yfill True
                    text "QUIT" xpos 20 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3 color ("#d0ccf0" if tsuki_unlocked else "#b4c3d4") hover_color "#f0b4be"
                    if not is_ui_en():
                        text "退出" xpos mm_zh_x yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color ("#a49ed4" if tsuki_unlocked else "#798ca2") hover_color "#e2a2ad"

            # Special Epilogue Postscript: 「月蝕」ECLIPSE (Full 5-Route Climax Story!)
            if tsuki_unlocked:
                null height 10
                add Solid("#dec89448", xsize=280, ysize=1) xpos 20
                null height 6

                button:
                    xsize mm_btn_w
                    ysize (62 if is_small else 48)
                    action [SetVariable("flowchart_target_node_id", "ext_07"), Start("flowchart_jump_dispatcher")]
                    background None
                    hover_background ecl_hov
                    padding (0, 0)
                    at menu_item_reveal(0.32)
                    fixed:
                        xfill True
                        yfill True
                        add "gui/mist/dot_gold.png" xpos 4 yalign 0.5
                        text "ECLIPSE" xpos 24 yalign 0.5 size mm_en_sz font "fonts/lora_reg.ttf" kerning 3.5 color "#ebd49a" hover_color "#fff6dc"
                        if not is_ui_en():
                            text "「月蝕」" xpos (mm_zh_x - 10) yalign 0.52 size mm_zh_sz font "fonts/lxgw_xihei.ttf" color "#cbb378" hover_color "#fae7b8"

        hbox:
            xpos 136
            yalign (0.94 if is_small else 0.945)
            spacing 14

            $ _mm_ft_col = "#a8a0cf" if tsuki_unlocked else "#73879e"
            text f"ENDINGS  {cleared_cnt} / 9   ·   v{config.version}" size (16 if is_small else 12) color _mm_ft_col font "fonts/lxgw_xihei.ttf" kerning 1.5 yalign 0.5
            text "·" size (16 if is_small else 12) color _mm_ft_col font "fonts/lxgw_xihei.ttf" yalign 0.5
            button:
                action OpenURL(OFFICIAL_GITHUB_URL)
                background None
                hover_background None
                padding ((12, 8) if is_small else (0, 0))
                yalign 0.5
                text "GitHub" size (16 if is_small else 12) color _mm_ft_col hover_color "#eef4fa" font "fonts/lxgw_xihei.ttf" kerning 1.0
            text "·" size (16 if is_small else 12) color _mm_ft_col font "fonts/lxgw_xihei.ttf" yalign 0.5
            button:
                action OpenURL(OFFICIAL_BILIBILI_URL)
                background None
                hover_background None
                padding ((12, 8) if is_small else (0, 0))
                yalign 0.5
                text "Bilibili" size (16 if is_small else 12) color _mm_ft_col hover_color "#eef4fa" font "fonts/lxgw_xihei.ttf" kerning 1.0

        key "K_AC_BACK" action Quit(confirm=True)


## ==============================================================================
## Floating Rounded Frosted-Mist Navigation Rail & Game Menu Shell (Exact Plan A!)
## ==============================================================================
screen navigation():
    style_prefix "navigation"
    $ is_small = renpy.variant("small")
    # Floating Rounded Glass Sidebar Card (matching proposal_A_frosted_mist.jpg!)
    frame:
        xpos 28
        ypos 28
        xsize 306
        ysize 1024
        background Frame("gui/mist/rail.png", 26, 26)
        padding (0, 0)

        vbox:
            xpos 34
            ypos (32 if is_small else 38)
            spacing 6

            text "月 姫" size 36 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
            text f"CLASSIC HD  ·  v{config.version}" size (14 if is_small else 12) color "#7e92a8" font "fonts/lxgw_xihei.ttf" kerning 2.0

        if not main_menu:
            $ nav_buttons = [
                (ui_tr("返回物语", "Resume"),     Return(),                False, None),
                (ui_tr("保存进度", "Save"),       ShowMenu("save"),        False, "save"),
                (ui_tr("读取记录", "Load"),       ShowMenu("load"),        False, "load"),
                (ui_tr("快捷读档", "Quick Load"), QuickLoad(),             False, None),
                (ui_tr("物语图谱", "Flowchart"),  ShowMenu("flowchart"),   False, "flowchart"),
                (ui_tr("画廊鉴赏", "Gallery"),    ShowMenu("cg_gallery"),  False, "cg_gallery"),
                (ui_tr("音乐鉴赏", "Sound Test"), ShowMenu("music_room"),  False, "music_room"),
                (ui_tr("文本履历", "History"),    ShowMenu("history"),     False, "history"),
                (ui_tr("系统设置", "Config"),     ShowMenu("preferences"), False, "preferences"),
                (ui_tr("操作说明", "Controls"),   ShowMenu("help"),        False, "help"),
                (ui_tr("关于本作", "About"),      ShowMenu("about"),       False, "about"),
                (ui_tr("标题画面", "Main Menu"),  MainMenu(),              False, None),
                (ui_tr("退出游戏", "Quit"),       Quit(confirm=True),      True,  None),
            ]
        else:
            $ nav_buttons = [
                (ui_tr("返回标题", "Back"),       Return(),                False, None),
                (ui_tr("读取记录", "Load"),       ShowMenu("load"),        False, "load"),
                (ui_tr("物语图谱", "Flowchart"),  ShowMenu("flowchart"),   False, "flowchart"),
                (ui_tr("画廊鉴赏", "Gallery"),    ShowMenu("cg_gallery"),  False, "cg_gallery"),
                (ui_tr("音乐鉴赏", "Sound Test"), ShowMenu("music_room"),  False, "music_room"),
                (ui_tr("系统设置", "Config"),     ShowMenu("preferences"), False, "preferences"),
                (ui_tr("操作说明", "Controls"),   ShowMenu("help"),        False, "help"),
                (ui_tr("关于本作", "About"),      ShowMenu("about"),       False, "about"),
                (ui_tr("退出游戏", "Quit"),       Quit(confirm=True),      True,  None),
            ]

        $ nav_sel_bg = Frame("gui/mist/nav_sel.png", 18, 16)
        $ nav_hov_bg = Frame("gui/mist/nav_hover.png", 18, 16)
        $ nav_rose_bg = Frame("gui/mist/nav_rose_hover.png", 18, 16)

        if is_small:
            viewport:
                xpos 18
                ypos 140
                xsize 270
                ysize 854
                scrollbars "vertical"
                vscrollbar_unscrollable "hide"
                draggable True
                mousewheel True

                vbox:
                    spacing 8
                    for zh_lbl, nact, is_quit, scr_tag in nav_buttons:
                        $ is_cur_nav = bool(scr_tag and renpy.get_screen(scr_tag))
                        button:
                            action nact
                            xsize 254
                            ysize 64
                            background (nav_sel_bg if is_cur_nav else None)
                            hover_background (nav_rose_bg if is_quit else (nav_sel_bg if is_cur_nav else nav_hov_bg))
                            padding (0, 0)

                            fixed:
                                xfill True
                                yfill True
                                if is_cur_nav:
                                    add "gui/mist/dot_accent.png" xpos 16 yalign 0.5
                                text zh_lbl xpos (36 if is_cur_nav else 24) yalign 0.5 size 22 font "fonts/lxgw_xihei.ttf" color ("#ffffff" if is_cur_nav else ("#b0becf" if is_quit else "#c4d2e2")) hover_color ("#f2b6c0" if is_quit else "#ffffff")
        else:
            vbox:
                xpos 20
                ypos 156
                spacing 6

                for zh_lbl, nact, is_quit, scr_tag in nav_buttons:
                    $ is_cur_nav = bool(scr_tag and renpy.get_screen(scr_tag))
                    button:
                        action nact
                        xsize 266
                        ysize 48
                        background (nav_sel_bg if is_cur_nav else None)
                        hover_background (nav_rose_bg if is_quit else (nav_sel_bg if is_cur_nav else nav_hov_bg))
                        padding (0, 0)

                        fixed:
                            xfill True
                            yfill True
                            if is_cur_nav:
                                add "gui/mist/dot_accent.png" xpos 18 yalign 0.5
                            text zh_lbl xpos (38 if is_cur_nav else 28) yalign 0.5 size 17 font "fonts/lxgw_xihei.ttf" color ("#ffffff" if is_cur_nav else ("#b0becf" if is_quit else "#b2c1d3")) hover_color ("#f2b6c0" if is_quit else "#ffffff")


screen game_menu(title, scroll=None, subtitle=""):
    style_prefix "game_menu"

    # Pure Silky Frosted-Mist Ambient Backdrop (ZERO muddy blurred ghost!)
    add "gui/game_menu.webp"

    # Clean Airy Page Header (Right Canvas X=384)
    hbox:
        xpos 384
        ypos 50
        spacing 20
        text title size 32 color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
        if subtitle:
            text subtitle size (17 if renpy.variant("small") else 14) color "#7e92a8" font "fonts/lxgw_xihei.ttf" yalign 0.62

    frame:
        style "game_menu_outer_frame"

        hbox:
            frame:
                style "game_menu_navigation_frame"

            frame:
                style "game_menu_content_frame"

                if scroll == "viewport":
                    viewport:
                        scrollbars "vertical"
                        mousewheel True
                        draggable True
                        pagekeys True
                        side_yfill True
                        vbox:
                            transclude
                elif scroll == "viewport_bottom":
                    viewport:
                        yinitial 1.0
                        scrollbars "vertical"
                        mousewheel True
                        draggable True
                        pagekeys True
                        side_yfill True
                        vbox:
                            transclude
                elif scroll == "vpgrid":
                    vpgrid:
                        cols 1
                        yinitial 1.0
                        scrollbars "vertical"
                        mousewheel True
                        draggable True
                        pagekeys True
                        side_yfill True
                        transclude
                else:
                    transclude

    use navigation

    if main_menu:
        key "game_menu" action ShowMenu("main_menu")
        key "K_AC_BACK" action ShowMenu("main_menu")
    else:
        key "K_AC_BACK" action Return()


style navigation_frame is frame
style navigation_viewport is viewport
style navigation_side is side
style navigation_vscrollbar is vscrollbar
style navigation_button is button
style navigation_text is gui_text

style navigation_viewport:
    xsize 256

style navigation_side:
    spacing 4

style navigation_vscrollbar:
    unscrollable gui.unscrollable

style game_menu_outer_frame is empty
style game_menu_navigation_frame is empty
style game_menu_content_frame is empty
style game_menu_viewport is viewport
style game_menu_side is side
style game_menu_vscrollbar is vscrollbar

style game_menu_outer_frame:
    top_padding 114
    bottom_padding 32

style game_menu_navigation_frame:
    xsize 384
    yfill True

style game_menu_content_frame:
    xsize 1484
    yfill True

style game_menu_viewport:
    xsize 1462

style game_menu_vscrollbar:
    unscrollable gui.unscrollable

style game_menu_side:
    spacing 12


## ==============================================================================
## Save & Load Screens - 3x2 Rounded Frosted Glass Archive Cards
## ==============================================================================
screen save():
    tag menu
    use file_slots(ui_tr("保存进度", "Save"), ui_tr("选择栏位保存当前阅读进度", "Select a slot to save progress"))

screen load():
    tag menu
    use file_slots(ui_tr("读取记录", "Load"), ui_tr("选择存档继续物语旅程", "Select a save slot to resume"))

screen file_slots(title, subtitle=""):
    $ is_touch = renpy.variant("touch")
    $ is_small = renpy.variant("small")
    use game_menu(title, subtitle=subtitle):
        fixed:
            xsize 1484
            ysize 920

            grid 3 2:
                xalign 0.5
                ypos (4 if is_touch else 8)
                spacing (22 if is_touch else 28)

                for i in range(6):
                    $ slot = i + 1
                    $ slot_occupied = FileLoadable(slot)

                    if is_touch:
                        # Touch layout: Delete button sits in a dedicated non-overlapping bottom row!
                        frame:
                            xsize 452
                            ysize 346
                            background Frame("gui/mist/card.png", 24, 24)
                            padding (18, 12)

                            vbox:
                                spacing 8
                                xalign 0.5

                                button:
                                    action FileAction(slot)
                                    xsize 416
                                    ysize 270
                                    background None
                                    hover_background Frame("gui/mist/nav_hover.png", 16, 14)
                                    padding (6, 4)

                                    vbox:
                                        spacing 6
                                        xalign 0.5

                                        fixed:
                                            xsize 404
                                            ysize 229
                                            add Frame("gui/mist/thumb_bg.png", 16, 16) xsize 404 ysize 229
                                            text ui_tr("空栏位", "Empty") size 17 color "#526275" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                            if slot_occupied:
                                                add AlphaMask(FileScreenshot(slot), Frame("gui/mist/mask_rr12.png", 16, 16)) xalign 0.5 yalign 0.5

                                        hbox:
                                            xsize 404
                                            ysize 26
                                            text (f"Slot {slot:02d}" if is_ui_en() else f"存档 {slot:02d}") size 17 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5
                                            text FileTime(slot, format=_("{#file_time}%Y-%m-%d  %H:%M"), empty=ui_tr("尚未保存", "Empty")) size 15 color "#8b9db2" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5

                                hbox:
                                    xsize 416
                                    ysize 44
                                    spacing 10

                                    fixed:
                                        xsize (304 if slot_occupied else 416)
                                        ysize 44
                                        clipping True
                                        text FileSaveName(slot) size 15 color "#d2deec" font "fonts/lxgw_xihei.ttf" yalign 0.5

                                    if slot_occupied:
                                        button:
                                            action FileDelete(slot)
                                            activate_sound "audio/ui_cancel.wav"
                                            xsize 100
                                            ysize 42
                                            yalign 0.5
                                            background Frame("gui/mist/pill_idle.png", 14, 12)
                                            hover_background Frame("gui/mist/pill_rose.png", 14, 12)
                                            text ui_tr("删除", "Delete") size 16 color "#e8b4be" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                    else:
                        fixed:
                            xsize 452
                            ysize 336

                            button:
                                action FileAction(slot)
                                xfill True
                                yfill True
                                background Frame("gui/mist/card.png", 24, 24)
                                hover_background Frame("gui/mist/card_sel.png", 24, 24)
                                padding (24, 16)

                                vbox:
                                    spacing 8
                                    xalign 0.5

                                    fixed:
                                        xsize 404
                                        ysize 229
                                        add Frame("gui/mist/thumb_bg.png", 16, 16) xsize 404 ysize 229
                                        text ui_tr("空栏位", "Empty") size 15 color "#526275" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                        if slot_occupied:
                                            add AlphaMask(FileScreenshot(slot), Frame("gui/mist/mask_rr12.png", 16, 16)) xalign 0.5 yalign 0.5

                                    hbox:
                                        xsize 404
                                        ysize 22
                                        text (f"Slot {slot:02d}" if is_ui_en() else f"存档 {slot:02d}") size 15 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5
                                        text FileTime(slot, format=_("{#file_time}%Y-%m-%d  %H:%M"), empty=ui_tr("尚未保存", "Empty")) size 13 color "#8b9db2" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5

                                    fixed:
                                        xsize 340
                                        ysize 24
                                        clipping True
                                        text FileSaveName(slot) size 13 color "#d2deec" font "fonts/lxgw_xihei.ttf" yalign 0.5

                                key "save_delete" action FileDelete(slot)

                            if slot_occupied:
                                button:
                                    action FileDelete(slot)
                                    activate_sound "audio/ui_cancel.wav"
                                    xpos 428
                                    xanchor 1.0
                                    ypos 282
                                    xsize 54
                                    ysize 26
                                    background Frame("gui/mist/pill_idle.png", 12, 10)
                                    hover_background Frame("gui/mist/pill_rose.png", 12, 10)
                                    text ui_tr("删除", "Del") size 12 color "#a8b9cc" hover_color "#fae0e4" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

            # Soft Rounded Capsule Pagination Bar
            frame:
                xalign 0.5
                ypos (742 if is_touch else 748)
                background Frame("gui/mist/seg_track.png", 26, 22)
                padding ((12, 8) if is_touch else (10, 6))

                hbox:
                    spacing (8 if is_touch else 6)

                    button:
                        action FilePagePrevious()
                        ysize (54 if is_touch else 38)
                        background None
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        padding ((24, 0) if is_touch else (16, 0))
                        text ui_tr("上一页", "Prev") size (18 if is_touch else 14) color "#a8b9cc" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    if config.has_autosave:
                        button:
                            action FilePage("auto")
                            xsize (84 if is_touch else 68)
                            ysize (54 if is_touch else 38)
                            background None
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            selected_background Frame("gui/mist/pill_active.png", 20, 16)
                            text ui_tr("自动", "Auto") size (18 if is_touch else 14) color "#9fb0c4" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    if config.has_quicksave:
                        button:
                            action FilePage("quick")
                            xsize (84 if is_touch else 68)
                            ysize (54 if is_touch else 38)
                            background None
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            selected_background Frame("gui/mist/pill_active.png", 20, 16)
                            text ui_tr("快捷", "Quick") size (18 if is_touch else 14) color "#9fb0c4" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    for page in range(1, 10):
                        button:
                            action FilePage(page)
                            xsize (58 if is_touch else 44)
                            ysize (54 if is_touch else 38)
                            background None
                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                            selected_background Frame("gui/mist/pill_active.png", 20, 16)
                            text f"{page:02d}" size (17 if is_touch else 14) color "#9fb0c4" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action FilePageNext()
                        ysize (54 if is_touch else 38)
                        background None
                        hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                        padding ((24, 0) if is_touch else (16, 0))
                        text ui_tr("下一页", "Next") size (18 if is_touch else 14) color "#a8b9cc" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5


## ==============================================================================
## Preferences Screen - Exact Plan A "Frosted Mist" (1:1 to Proposal A!)
## Soft Segmented Capsule Tabs + Rounded Glass Cards + Pill Toggle Switches
## ==============================================================================
screen preferences():
    tag menu

    default pref_tab = "display"

    $ is_touch = renpy.variant("touch")
    $ is_small = renpy.variant("small")
    $ is_mobile_os = bool(renpy.android or renpy.mobile or renpy.variant("mobile"))
    $ main_pct = get_main_vol_pct()
    $ bgm_pct = get_bgm_vol_pct()
    $ sfx_pct = get_sfx_vol_pct()
    $ cleared_cnt = get_cleared_endings_count()
    $ tsuki_ok = is_tsukishoku_unlocked()

    if renpy.android:
        $ tab_defs = [
            ("display",  ui_tr("画面", "Display")),
            ("reading",  ui_tr("阅读", "Reading")),
            ("audio",    ui_tr("声音", "Audio")),
            ("heroines", ui_tr("好感", "Heroines")),
            ("storage",  ui_tr("数据管理", "Data")),
        ]
    else:
        $ tab_defs = [
            ("display",  ui_tr("画面与演出", "Display")),
            ("reading",  ui_tr("阅读与快进", "Reading & Skip")),
            ("audio",    ui_tr("声音设置",   "Audio")),
            ("heroines", ui_tr("人物好感",   "Heroines")),
        ]
    $ is_en = is_ui_en()
    $ tab_btn_w = (166 if renpy.android else 184)
    $ tab_bar_w = (len(tab_defs) * (tab_btn_w + 4) + 8)
    $ toggle_zoom = 1.45 if is_touch else 1.0

    use game_menu(ui_tr("系统设置", "Config"), scroll=("viewport" if is_small else None), subtitle=ui_tr("显示、阅读与声音", "Display, reading & audio")):
        vbox:
            xsize 1444
            spacing 24

            # ------------------------------------------------------------------
            # Floating Capsule Segmented Tab Bar + Reset Defaults + Bilingual Toggle
            # ------------------------------------------------------------------
            hbox:
                xsize 1444
                frame:
                    xsize tab_bar_w
                    ysize (64 if is_touch else 54)
                    background Frame("gui/mist/seg_track.png", 26, 22)
                    padding (6, 6)

                    hbox:
                        spacing 4
                        for tid, tlbl in tab_defs:
                            $ is_t = (pref_tab == tid)
                            button:
                                action [SetScreenVariable("pref_tab", tid), Function(tsuki_on_pref_tab_click, tid)]
                                xsize tab_btn_w
                                ysize (52 if is_touch else 42)
                                background (Frame("gui/mist/pill_active.png", 20, 16) if is_t else None)
                                hover_background (Frame("gui/mist/pill_active.png", 20, 16) if is_t else Frame("gui/mist/pill_hover.png", 20, 16))
                                text tlbl size (18 if is_touch else 16) color ("#ffffff" if is_t else "#a8b8cb") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                # Right-aligned Reset Defaults + UI Language Capsule Switcher (简体中文 | English)
                hbox:
                    xalign 1.0
                    yalign 0.5
                    spacing 14

                    button:
                        action Confirm(
                            ui_tr("确定要将所有画面、阅读、声音与快进设置恢复为默认值吗？", "Restore all display, reading, audio, and skip settings to defaults?"),
                            Function(tsuki_reset_default_preferences),
                        )
                        ysize (52 if is_touch else 40)
                        background Frame("gui/mist/pill_idle.png", 18, 14)
                        hover_background Frame("gui/mist/pill_rose.png", 18, 14)
                        padding ((20, 0) if is_touch else (16, 0))
                        yalign 0.5
                        text ui_tr("恢复默认", "Defaults") size (16 if is_touch else 13) color "#b8c7d8" hover_color "#fae0e4" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    if not renpy.android:
                        text ui_tr("界面语言", "UI Language") size 13 color "#8294aa" font "fonts/lxgw_xihei.ttf" yalign 0.5
                    frame:
                        xsize (216 if is_touch else 204)
                        ysize (56 if is_touch else 46)
                        background Frame("gui/mist/seg_track.png", 22, 18)
                        padding (4, 4)
                        hbox:
                            spacing 4
                            button:
                                action SetField(persistent, "ui_lang", "zh")
                                xsize (102 if is_touch else 96)
                                ysize (48 if is_touch else 38)
                                background (Frame("gui/mist/pill_active.png", 18, 14) if not is_en else None)
                                hover_background (Frame("gui/mist/pill_active.png", 18, 14) if not is_en else Frame("gui/mist/pill_hover.png", 18, 14))
                                text "简体中文" size (16 if is_touch else 13) color ("#ffffff" if not is_en else "#a4b5c8") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                            button:
                                action SetField(persistent, "ui_lang", "en")
                                xsize (102 if is_touch else 96)
                                ysize (48 if is_touch else 38)
                                background (Frame("gui/mist/pill_active.png", 18, 14) if is_en else None)
                                hover_background (Frame("gui/mist/pill_active.png", 18, 14) if is_en else Frame("gui/mist/pill_hover.png", 18, 14))
                                text "English" size (16 if is_touch else 13) color ("#ffffff" if is_en else "#a4b5c8") font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

            # ==================================================================
            # TAB 1: DISPLAY & STAGE FX (Desktop Display Mode / Mobile Rollback Side)
            # ==================================================================
            if pref_tab == "display":
                vbox:
                    xsize 1444
                    spacing 24

                    # Card 1: Desktop Window/Fullscreen OR Mobile Touch Rollback Side
                    if not is_mobile_os:
                        frame:
                            xsize 1444
                            ysize 98
                            background Frame("gui/mist/card.png", 24, 24)
                            padding (32, 0)

                            hbox:
                                xfill True
                                yalign 0.5
                                vbox:
                                    spacing 5
                                    text ui_tr("显示模式", "Display Mode") size 18 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                    text ui_tr("快捷键 Alt+Enter / F", "Shortcut: Alt+Enter / F") size 13 color "#8294aa" font "fonts/lxgw_xihei.ttf"

                                frame:
                                    xalign 1.0
                                    yalign 0.5
                                    xsize 312
                                    ysize 48
                                    background Frame("gui/mist/seg_track.png", 24, 20)
                                    padding (4, 4)

                                    hbox:
                                        spacing 4
                                        button:
                                            action Preference("display", "window")
                                            xsize 150
                                            ysize 40
                                            background None
                                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                            selected_background Frame("gui/mist/pill_active.png", 20, 16)
                                            text ui_tr("窗口模式", "Window") size 15 color "#a4b5c8" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                        button:
                                            action Preference("display", "fullscreen")
                                            xsize 150
                                            ysize 40
                                            background None
                                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                            selected_background Frame("gui/mist/pill_active.png", 20, 16)
                                            text ui_tr("全屏模式", "Fullscreen") size 15 color "#a4b5c8" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                    elif is_touch:
                        frame:
                            xsize 1444
                            ysize 110
                            background Frame("gui/mist/card.png", 24, 24)
                            padding (32, 0)

                            hbox:
                                xfill True
                                yalign 0.5
                                vbox:
                                    spacing 5
                                    text ui_tr("侧边点击回溯（Rollback Side）", "Touch Rollback Side") size 20 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                    text ui_tr("点击屏幕左侧或右侧快速回溯上一页（也支持向右滑动）", "Tap left or right screen edge to roll back (swipe right also works)") size 15 color "#8294aa" font "fonts/lxgw_xihei.ttf"

                                frame:
                                    xalign 1.0
                                    yalign 0.5
                                    xsize 432
                                    ysize 58
                                    background Frame("gui/mist/seg_track.png", 24, 20)
                                    padding (4, 4)

                                    hbox:
                                        spacing 4
                                        for rval, rzh, ren_lbl in [
                                            ("disable", "关闭", "Off"),
                                            ("left",    "左侧", "Left"),
                                            ("right",   "右侧", "Right"),
                                        ]:
                                            button:
                                                action Preference("rollback side", rval)
                                                xsize 138
                                                ysize 50
                                                background None
                                                hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                                selected_background Frame("gui/mist/pill_active.png", 20, 16)
                                                text ui_tr(rzh, ren_lbl) size 17 color "#a4b5c8" hover_color "#ffffff" selected_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    # Section 2: Aspect Ratio 3 Soft Rounded Schematic Cards
                    vbox:
                        spacing 14
                        hbox:
                            xpos 8
                            spacing 16
                            text ui_tr("画面比例", "Aspect Ratio") size (20 if is_touch else 18) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            text (
                                ui_tr("手机推荐 16:9 满屏，平板/桌面推荐 4:3 柔焦边", "16:9 Full recommended on phones; 4:3 Ambient on tablets/PC")
                                if is_mobile_os else
                                ui_tr("默认 4:3 柔焦边，完整保留原画", "Default 4:3 ambient framing preserves full artwork")
                            ) size (15 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf" yalign 0.55

                        hbox:
                            spacing 24
                            for amode, sch_key, albl, adesc in [
                                ("4x3_ambient", "ambient", ui_tr("4:3 · 柔焦边", "4:3 · Ambient"), ui_tr("完整原画，两侧柔焦填充", "Full art with blurred sidebars")),
                                ("4x3_black",   "black",   ui_tr("4:3 · 纯黑边", "4:3 · Pillar"),  ui_tr("完整原画，两侧纯黑遮幅", "Full art with black sidebars")),
                                ("16x9_full",   "full",    ui_tr("16:9 · 满屏",  "16:9 · Full"),   ui_tr("铺满宽屏，自动顶偏裁切", "Widescreen fill with top crop")),
                            ]:
                                $ is_a = (persistent.aspect_mode == amode)
                                $ sch_img = f"gui/mist/sch_{sch_key}_sel.png" if is_a else f"gui/mist/sch_{sch_key}.png"
                                button:
                                    action [SetField(persistent, "aspect_mode", amode), Function(tsuki_refresh_stage)]
                                    xsize 465
                                    ysize 220
                                    background (Frame("gui/mist/card_sel.png", 24, 24) if is_a else Frame("gui/mist/card.png", 24, 24))
                                    hover_background (Frame("gui/mist/card_sel.png", 24, 24) if is_a else Frame("gui/mist/card_hover.png", 24, 24))
                                    padding (0, 0)

                                    vbox:
                                        xalign 0.5
                                        yalign 0.5
                                        spacing 14

                                        add sch_img xalign 0.5
                                        text albl size (19 if is_touch else 17) color ("#ffffff" if is_a else "#c2d0e0") font "fonts/lxgw_xihei.ttf" xalign 0.5
                                        text adesc size (15 if is_touch else 13) color ("#a4bfd9" if is_a else "#7e90a6") font "fonts/lxgw_xihei.ttf" xalign 0.5

                    # Card 3: Grouped Frosted Panel for Stage FX Pill Toggle Switches
                    frame:
                        xsize 1444
                        ysize (220 if is_touch else 206)
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (32, 8)

                        vbox:
                            xfill True
                            yalign 0.5
                            spacing 0

                            fixed:
                                xfill True
                                ysize (100 if is_touch else 92)
                                hbox:
                                    xfill True
                                    yalign 0.5
                                    vbox:
                                        spacing 5
                                        text ui_tr("环境光调色", "Ambient Sprite Tint") size (20 if is_touch else 18) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("随场景时段调整立绘色调", "Adjust character tint to match scene time") size (15 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                    button:
                                        action [ToggleField(persistent, "enable_ambient_lighting"), Function(tsuki_refresh_stage)]
                                        xalign 1.0
                                        yalign 0.5
                                        background None
                                        padding ((12, 10) if is_touch else (4, 4))
                                        add Transform(("gui/mist/toggle_on.png" if persistent.enable_ambient_lighting else "gui/mist/toggle_off.png"), zoom=toggle_zoom)

                            add Solid("#dce8f51a", xsize=1380, ysize=1)

                            fixed:
                                xfill True
                                ysize (100 if is_touch else 92)
                                hbox:
                                    xfill True
                                    yalign 0.5
                                    vbox:
                                        spacing 5
                                        text ui_tr("镜头微动", "Subtle Camera Motion") size (20 if is_touch else 18) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("在 CG 与转场叠加微幅缓动", "Gentle camera drift on event CGs") size (15 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                    button:
                                        action [ToggleField(persistent, "enable_cinematic_motion"), Function(tsuki_refresh_stage)]
                                        xalign 1.0
                                        yalign 0.5
                                        background None
                                        padding ((12, 10) if is_touch else (4, 4))
                                        add Transform(("gui/mist/toggle_on.png" if persistent.enable_cinematic_motion else "gui/mist/toggle_off.png"), zoom=toggle_zoom)

            # ==================================================================
            # TAB 2: READING, TYPOGRAPHY & SKIPPING (Live Preview + Fonts + Sliders + Skip)
            # ==================================================================
            elif pref_tab == "reading":
                $ prev_outer_h = 244 if is_small else 276
                $ prev_inner_h = prev_outer_h - 24
                vbox:
                    xsize 1444
                    spacing (18 if is_small else 22)

                    # Rounded Frosted Frame around Live NVL Preview Stage
                    frame:
                        xsize 1444
                        ysize prev_outer_h
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (12, 12)

                        fixed:
                            xsize 1420
                            ysize prev_inner_h
                            clipping True
                            add Frame("gui/mist/thumb_bg.png", 16, 16) xsize 1420 ysize prev_inner_h
                            if renpy.loadable("images/bg/bg_40d.webp"):
                                add AlphaMask(Transform("images/bg/bg_40d.webp", crop=(0.0, 0.30, 1.0, 0.236), crop_relative=True, xysize=(1420, prev_inner_h)), Frame("gui/mist/mask_rr12.png", 16, 16))
                            add AlphaMask(Transform(Solid("#060a12"), alpha=persistent.nvl_opacity, xsize=1420, ysize=prev_inner_h), Frame("gui/mist/mask_rr12.png", 16, 16))

                            frame:
                                xpos 22
                                ypos 12
                                background Frame("gui/mist/quick_pill.png", 18, 12)
                                padding (14, 4)
                                text ui_tr("实时预览", "LIVE PREVIEW") size 12 color "#a2c6e6" font "fonts/lxgw_xihei.ttf"

                            if persistent.enable_nvl_ctc:
                                hbox:
                                    xalign 1.0
                                    xoffset -24
                                    ypos 16
                                    spacing 12
                                    hbox:
                                        spacing 4
                                        yalign 0.5
                                        add Transform("gui/mist/ctc_line.png", zoom=0.40) yalign 0.5
                                        text ui_tr("换行等待", "Line wait") size 12 color "#a8b8ca" font "fonts/lxgw_xihei.ttf" yalign 0.5
                                    text "·" size 12 color "#5f7288" font "fonts/lxgw_xihei.ttf" yalign 0.5
                                    hbox:
                                        spacing 4
                                        yalign 0.5
                                        add Transform("gui/mist/ctc_page.png", zoom=0.40) yalign 0.5
                                        text ui_tr("换页等待", "Page break") size 12 color "#a6cbe8" font "fonts/lxgw_xihei.ttf" yalign 0.5

                            $ _ctc_l_tag = "{image=tsuki_ctc_line_preview}" if persistent.enable_nvl_ctc else ""
                            $ _ctc_p_tag = "{image=tsuki_ctc_page_preview}" if persistent.enable_nvl_ctc else ""
                            vbox:
                                xpos 28
                                ypos (44 if is_small else 50)
                                xsize 1364
                                spacing (6 if is_small else 8)
                                text (ui_tr("——啊，今晚的月色，竟然如此动人。", "—Ah, the moon is so beautiful tonight.") + _ctc_l_tag):
                                    font get_story_font()
                                    size int(persistent.nvl_font_size)
                                    color "#eef4fa"
                                    line_spacing (6 if is_small else 8)
                                    outlines [(1, "#000000cc", 0, 1)]
                                text (ui_tr("推开坡道尽头洋馆的铁门，夜风轻轻拂过被苍蓝月光照亮的庭院。", "Pushing open the iron gate at the hilltop, a cool breeze drifts across the moonlit courtyard.") + _ctc_p_tag):
                                    font get_story_font()
                                    size int(persistent.nvl_font_size)
                                    color "#eef4fa"
                                    line_spacing (6 if is_small else 8)
                                    outlines [(1, "#000000cc", 0, 1)]

                    # Story Font Selector (3 Rounded Frosted Cards — graceful optional font support)
                    vbox:
                        spacing 12
                        text ui_tr("正文字体", "Story Font") xpos 8 size (20 if is_touch else 18) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                        hbox:
                            spacing 22
                            for fkey, flbl, fdesc in [
                                ("song", ui_tr("思源宋体", "Noto Serif"),   ui_tr("明朝体风格，默认推荐", "Classic print serif (Default)")),
                                ("kai",  ui_tr("霞鹜文楷", "LXGW WenKai"),  ui_tr("楷书风格，观感柔和",   "Soft calligraphic style")),
                                ("sans", ui_tr("思源黑体", "Noto Sans"),    ui_tr("无衬线体，清晰利落",   "Clean modern sans-serif")),
                            ]:
                                $ f_avail = is_story_font_available(fkey)
                                $ is_f = (f_avail and persistent.story_font == fkey) or (fkey == "song" and not is_story_font_available(persistent.story_font))
                                $ f_prev = get_story_font_preview(fkey)
                                button:
                                    action (SetField(persistent, "story_font", fkey) if f_avail else None)
                                    xsize 466
                                    ysize (102 if is_touch else 92)
                                    background (Frame("gui/mist/card_sel.png", 24, 24) if is_f else Frame("gui/mist/card.png", 24, 24))
                                    hover_background (Frame("gui/mist/card_sel.png", 24, 24) if is_f else (Frame("gui/mist/card_hover.png", 24, 24) if f_avail else Frame("gui/mist/card.png", 24, 24)))
                                    padding (26, 0)
                                    vbox:
                                        yalign 0.5
                                        spacing 5
                                        text flbl size (21 if is_touch else 19) color ("#ffffff" if is_f else ("#ccd8e6" if f_avail else "#66788e")) font f_prev
                                        text (fdesc if f_avail else ui_tr("未包含在当前数据包中（可选扩展字库）", "Optional font (not in current pack)")) size (14 if is_touch else 13) color ("#a4bfd9" if is_f else ("#7e90a6" if f_avail else "#5b6d82")) font "fonts/lxgw_xihei.ttf"

                    # Grouped Rounded Glass Card for 2x2 Smooth Circular-Thumb Sliders
                    frame:
                        xsize 1444
                        ysize (276 if is_touch else 236)
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (34, (22 if is_touch else 24))

                        hbox:
                            xfill True
                            yalign 0.5
                            spacing 76

                            vbox:
                                xsize 650
                                spacing (26 if is_touch else 34)

                                vbox:
                                    spacing 10
                                    hbox:
                                        xfill True
                                        text ui_tr("正文字号", "Font Size") size (18 if is_touch else 16) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text f"{int(persistent.nvl_font_size)} px" size (18 if is_touch else 16) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0
                                    bar value FieldValue(persistent, "nvl_font_size", range=(22 if is_small else 14), offset=26, step=1) xfill True

                                vbox:
                                    spacing 10
                                    hbox:
                                        xfill True
                                        text ui_tr("NVL 暗幕浓度", "NVL Veil Opacity") size (18 if is_touch else 16) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text f"{int(round(persistent.nvl_opacity * 100))}%" size (18 if is_touch else 16) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" xalign 1.0
                                    bar value FieldValue(persistent, "nvl_opacity", range=0.55, offset=0.35, step=0.02) xfill True

                            vbox:
                                xsize 650
                                spacing (26 if is_touch else 34)

                                vbox:
                                    spacing 10
                                    hbox:
                                        xfill True
                                        text ui_tr("文字显示速度", "Text Speed") size (18 if is_touch else 16) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("最右侧即瞬间全显", "Rightmost = instant") size (15 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5
                                    bar value Preference("text speed") xfill True

                                vbox:
                                    spacing 10
                                    hbox:
                                        xfill True
                                        text ui_tr("自动阅读等待", "Auto-Forward Delay") size (18 if is_touch else 16) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("控制 AUTO 翻页停顿", "Controls AUTO advance pace") size (15 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5
                                    bar value Preference("auto-forward time") xfill True

                    # 3-Column Reading & Skipping Pill Switches Card (CTC + Skip Unseen + Skip After Choices)
                    frame:
                        xsize 1444
                        ysize (112 if is_touch else 96)
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (34, 0)

                        hbox:
                            xfill True
                            yalign 0.5
                            spacing 24

                            hbox:
                                xsize 426
                                yalign 0.5
                                vbox:
                                    spacing 4
                                    yalign 0.5
                                    text ui_tr("换行 / 换页提示符", "Line / Page Indicators") size (18 if is_touch else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                    text ui_tr("句末区分换行与换页等待", "Distinguish line vs. page wait") size (14 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                button:
                                    action ToggleField(persistent, "enable_nvl_ctc")
                                    xalign 1.0
                                    yalign 0.5
                                    background None
                                    padding ((10, 10) if is_touch else (4, 4))
                                    add Transform(("gui/mist/toggle_on.png" if persistent.enable_nvl_ctc else "gui/mist/toggle_off.png"), zoom=toggle_zoom)

                            add Solid("#dce8f51a", xsize=1, ysize=(58 if is_touch else 48)) yalign 0.5

                            hbox:
                                xsize 426
                                yalign 0.5
                                vbox:
                                    spacing 4
                                    yalign 0.5
                                    text ui_tr("允许快进未读文本", "Skip Unseen Text") size (18 if is_touch else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                    text (
                                        ui_tr("点击底栏「快进」快进未读", "Allow SKIP on unread lines")
                                        if is_touch else
                                        ui_tr("按住 Ctrl 或 SKIP 快进未读", "Allow Ctrl / SKIP on unread lines")
                                    ) size (14 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                button:
                                    action Preference("skip", "toggle")
                                    xalign 1.0
                                    yalign 0.5
                                    background None
                                    padding ((10, 10) if is_touch else (4, 4))
                                    add Transform(("gui/mist/toggle_on.png" if _preferences.skip_unseen else "gui/mist/toggle_off.png"), zoom=toggle_zoom)

                            add Solid("#dce8f51a", xsize=1, ysize=(58 if is_touch else 48)) yalign 0.5

                            hbox:
                                xsize 426
                                yalign 0.5
                                vbox:
                                    spacing 4
                                    yalign 0.5
                                    text ui_tr("选择后继续快进", "Skip After Choices") size (18 if is_touch else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                    text ui_tr("做出选择后保持快进状态", "Keep skipping after choices") size (14 if is_touch else 13) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                button:
                                    action Preference("after choices", "toggle")
                                    xalign 1.0
                                    yalign 0.5
                                    background None
                                    padding ((10, 10) if is_touch else (4, 4))
                                    add Transform(("gui/mist/toggle_on.png" if _preferences.skip_after_choices else "gui/mist/toggle_off.png"), zoom=toggle_zoom)

            # ==================================================================
            # TAB 3: AUDIO MIXER (Master + BGM + SFX with Mute & Test)
            # ==================================================================
            elif pref_tab == "audio":
                vbox:
                    xsize 1444
                    spacing 22

                    # Card 1: Audio Mixer (Master + BGM + SFX with Mute & Test)
                    frame:
                        xsize 1444
                        ysize (450 if is_touch else 380)
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (34, 20)

                        vbox:
                            xfill True
                            yalign 0.5
                            spacing 18

                            vbox:
                                spacing 10
                                hbox:
                                    xfill True
                                    vbox:
                                        spacing 3
                                        text ui_tr("总音量（Master）", "Master Volume") size (19 if is_touch else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("统一缩放全部音乐与音效通道", "Global scale for all audio channels") size (14 if is_touch else 12) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                    hbox:
                                        xalign 1.0
                                        yalign 0.5
                                        spacing 14
                                        text f"{main_pct}%" size (21 if is_touch else 19) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5 min_width 64
                                        button:
                                            action Preference("all mute", "toggle")
                                            xsize (136 if is_touch else 116)
                                            ysize (50 if is_touch else 36)
                                            background Frame("gui/mist/pill_idle.png", 20, 16)
                                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                            selected_background Frame("gui/mist/pill_rose.png", 20, 16)
                                            text ui_tr("全部静音", "Mute All") size (16 if is_touch else 13) color "#b8c7d8" hover_color "#ffffff" selected_color "#fae0e4" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                bar value Preference("main volume") xfill True

                            add Solid("#dce8f51a", xsize=1376, ysize=1)

                            vbox:
                                spacing 10
                                hbox:
                                    xfill True
                                    vbox:
                                        spacing 3
                                        text ui_tr("背景音乐（BGM）", "Music Volume (BGM)") size (19 if is_touch else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("2000 原版原声带", "2000 Original Soundtrack") size (14 if is_touch else 12) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                    hbox:
                                        xalign 1.0
                                        yalign 0.5
                                        spacing 14
                                        text f"{bgm_pct}%" size (21 if is_touch else 19) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5 min_width 64
                                        button:
                                            action Preference("music mute", "toggle")
                                            xsize (136 if is_touch else 116)
                                            ysize (50 if is_touch else 36)
                                            background Frame("gui/mist/pill_idle.png", 20, 16)
                                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                            selected_background Frame("gui/mist/pill_rose.png", 20, 16)
                                            text ui_tr("静音", "Mute") size (16 if is_touch else 13) color "#b8c7d8" hover_color "#ffffff" selected_color "#fae0e4" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                bar value Preference("music volume") xfill True

                            add Solid("#dce8f51a", xsize=1376, ysize=1)

                            vbox:
                                spacing 10
                                hbox:
                                    xfill True
                                    vbox:
                                        spacing 3
                                        text ui_tr("音效音量（SFX）", "Sound Volume (SFX)") size (19 if is_touch else 17) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text ui_tr("环境音效与界面按键音", "Ambient & UI sound effects") size (14 if is_touch else 12) color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                    hbox:
                                        xalign 1.0
                                        yalign 0.5
                                        spacing 12
                                        text f"{sfx_pct}%" size (21 if is_touch else 19) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5 min_width 64
                                        button:
                                            action Preference("sound mute", "toggle")
                                            xsize (112 if is_touch else 92)
                                            ysize (50 if is_touch else 36)
                                            background Frame("gui/mist/pill_idle.png", 20, 16)
                                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                            selected_background Frame("gui/mist/pill_rose.png", 20, 16)
                                            text ui_tr("静音", "Mute") size (16 if is_touch else 13) color "#b8c7d8" hover_color "#ffffff" selected_color "#fae0e4" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                        button:
                                            action Play("sound", "audio/ui_choice.wav")
                                            xsize (126 if is_touch else 104)
                                            ysize (50 if is_touch else 36)
                                            background Frame("gui/mist/pill_active.png", 20, 16)
                                            hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                                            text ui_tr("试听音效", "Test SFX") size (16 if is_touch else 13) color "#eef4fa" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                                bar value Preference("sound volume") xfill True

            # ==================================================================
            # TAB 5: ANDROID DATA & STORAGE MANAGER (renpy.android only)
            # ==================================================================
            elif pref_tab == "storage" and renpy.android:
                $ pack_info = get_installed_pack_info()
                $ byoa_st_cur = get_byoa_status()
                $ free_space = bghd_get_available_storage_bytes()

                vbox:
                    xsize 1444
                    spacing 24

                    frame:
                        xsize 1444
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (34, 28)

                        vbox:
                            xfill True
                            spacing 18

                            hbox:
                                xfill True
                                vbox:
                                    spacing 4
                                    text ui_tr("已导入安卓数据包状态", "Installed Mobile Pack Status") size 22 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                    text ui_tr("所有原版图像、音频与剧本均保存在应用私有目录，与个人存档完全隔离", "Imported assets are stored in app-private storage, completely separate from your saves") size 15 color "#8294aa" font "fonts/lxgw_xihei.ttf"
                                frame:
                                    xalign 1.0
                                    yalign 0.5
                                    background Frame("gui/mist/pill_idle.png", 20, 16)
                                    padding (18, 10)
                                    text (f"Free {bghd_format_bytes(free_space)}" if is_en else f"剩余可用 {bghd_format_bytes(free_space)}") size 16 color "#a2c6e6" font "fonts/lxgw_xihei.ttf"

                            add Solid("#dce8f51a", xsize=1376, ysize=1)

                            if pack_info:
                                $ p_counts = pack_info.get("counts") or {}
                                $ p_fonts = pack_info.get("optional_fonts") or []
                                $ p_mode = pack_info.get("source_mode") or "pc_pack"
                                $ p_mode_lbl = (ui_tr("手机原版直导 (Raw ZIP)", "On-Device Raw ZIP") if p_mode == "raw_zip" else ui_tr("PC 预处理包 (.bghd.zip)", "PC Mobile Pack (.bghd.zip)"))
                                hbox:
                                    xfill True
                                    spacing 48
                                    vbox:
                                        spacing 10
                                        text bghd_escape_tags(f"Import Mode: {p_mode_lbl}" if is_en else f"导入方式：{p_mode_lbl}") substitute False size 18 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                        text bghd_escape_tags(f"Scale: {pack_info.get('scale_tier', '1x')}  ·  Audio: {pack_info.get('audio_format', 'ogg').upper()}" if is_en else f"画质规格：{pack_info.get('scale_tier', '1x')}  ·  音频：{pack_info.get('audio_format', 'ogg').upper()}") substitute False size 18 color "#d2deec" font "fonts/lxgw_xihei.ttf"
                                        text bghd_escape_tags(f"Imported Size: {bghd_format_bytes(pack_info.get('disk_bytes', 0))}" if is_en else f"当前占用：{bghd_format_bytes(pack_info.get('disk_bytes', 0))}") substitute False size 18 color "#a2c6e6" font "fonts/lxgw_xihei.ttf"
                                    vbox:
                                        spacing 10
                                        text bghd_escape_tags(f"Import Date: {pack_info.get('created_utc') or '—'}" if is_en else f"导入时间：{pack_info.get('created_utc') or '—'}") substitute False size 17 color "#c4d2e2" font "fonts/lxgw_xihei.ttf"
                                        text bghd_escape_tags(
                                            f"Images: {p_counts.get('images', '—')}  ·  Thumbs: {p_counts.get('thumbs', '—')}  ·  Audio: {p_counts.get('audio', '—')}  ·  Shards: {p_counts.get('story_shards', '—')}"
                                            if is_en else
                                            f"图像：{p_counts.get('images', '—')}  ·  缩略图：{p_counts.get('thumbs', '—')}  ·  音频：{p_counts.get('audio', '—')}  ·  剧本分片：{p_counts.get('story_shards', '—')}"
                                        ) substitute False size 17 color "#b4c5d8" font "fonts/lxgw_xihei.ttf"
                                        text bghd_escape_tags(
                                            f"Optional Fonts: {', '.join(p_fonts) if p_fonts else 'None (Core fonts only)'}"
                                            if is_en else
                                            f"扩展字库：{', '.join(p_fonts) if p_fonts else '未安装（仅核心字库）'}"
                                        ) substitute False size 17 color "#9ec4e8" font "fonts/lxgw_xihei.ttf"
                            else:
                                text ui_tr("未检测到 byoa_manifest.json 清单（可能为旧版或手动放入的资源）。", "No byoa_manifest.json found (legacy or manual install).") size 17 color "#9eb2c6" font "fonts/lxgw_xihei.ttf"

                            # 5-category BYOA health strip
                            frame:
                                xfill True
                                background Frame("gui/mist/seg_track.png", 20, 16)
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
                                        $ ok = byoa_st_cur.get(k, False)
                                        hbox:
                                            spacing 10
                                            yalign 0.5
                                            add ("gui/mist/dot_mint.png" if ok else "gui/mist/dot_dim.png") yalign 0.5
                                            text ui_tr(lbl_zh, lbl_en) size 17 color ("#e8f8f0" if ok else "#9cb0c6") font "fonts/lxgw_xihei.ttf" yalign 0.5
                                            text (ui_tr("正常", "OK") if ok else ui_tr("缺失", "Missing")) size 15 color ("#8ee6c6" if ok else "#e0a2ac") font "fonts/lxgw_xihei.ttf" yalign 0.5

                    # Action Buttons Card
                    frame:
                        xsize 1444
                        background Frame("gui/mist/card.png", 24, 24)
                        padding (34, 26)

                        vbox:
                            xfill True
                            spacing 16

                            hbox:
                                spacing 20
                                button:
                                    action [Function(bghd_importer_reset), Show("byoa_android_reimport_modal")]
                                    ysize 68
                                    background Frame("gui/mist/pill_active.png", 22, 18)
                                    hover_background Frame("gui/mist/pill_hover.png", 22, 18)
                                    padding (34, 0)
                                    text ui_tr("重新导入 / 更换数据包", "Re-import / Replace Pack") size 20 color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                                button:
                                    action Confirm(
                                        ui_tr("确定要清除已导入的游戏资源吗？\n您的所有存档记录、已读进度与结局解锁将被完整保留。", "Clear all imported game assets?\nYour saves, read progress, and ending unlocks will be preserved."),
                                        Function(clear_imported_assets),
                                    )
                                    activate_sound "audio/ui_cancel.wav"
                                    ysize 68
                                    background Frame("gui/mist/pill_idle.png", 22, 18)
                                    hover_background Frame("gui/mist/pill_rose.png", 22, 18)
                                    padding (34, 0)
                                    text ui_tr("清除已导入资源", "Clear Imported Data") size 20 color "#f0b4be" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                            text ui_tr("提示：可随时重新导入 PC 数据包（.bghd.zip，体积更小、支持 2x 高清 / OGG 音频与可选扩展字库）或原版 .zip 覆盖资源，无需卸载，存档完全保留。", "Tip: Re-import a PC .bghd.zip (smaller OGG audio, 2x HD, optional extra fonts) or raw .zip anytime — your saves stay intact.") size 15 color "#8294aa" font "fonts/lxgw_xihei.ttf"

            # ==================================================================
            # TAB 4: HEROINE PORTRAITS & LIVE AFFECTION (Plan 3: Near 2 + Far 3)
            # ==================================================================
            else:
                vbox:
                    xsize 1444
                    spacing 22

                    # Top Tier: Near Side (2 Wide Frosted Portrait Cards)
                    vbox:
                        spacing 12
                        hbox:
                            xpos 6
                            xsize 1432
                            text ui_tr("表线 · 近月篇（Near Side）", "Near Side of the Moon") size 16 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            text (ui_tr("当前周目好感度", "Current playthrough affection") if not main_menu else ui_tr("进入游戏后显示当前周目好感度", "Start or load a game to view live affection")) size 12 color "#7e90a6" font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5

                        hbox:
                            spacing 28
                            for hkey, hzh, hen, hvar, hcol, hends in NEAR_HEROINE_PROFILES:
                                $ hval = 0 if main_menu else get_heroine_affection(hvar)
                                $ hmax, hwarm = HEROINE_AFFECTION_SPEC.get(hvar, (15, 6))
                                $ any_clr = bool(persistent.unlock_all_routes or any(is_ending_cleared(pv, sl) for pv, sl, _, _ in hends))
                                $ p_img = f"gui/portraits/{hkey}_warm.png" if (hval >= hwarm or any_clr) else f"gui/portraits/{hkey}_norm.png"
                                $ bar_w = int(round(396 * min(1.0, hval / float(hmax))))

                                frame:
                                    xsize 708
                                    ysize 332
                                    background Frame("gui/mist/card.png", 24, 24)
                                    padding (18, 18)

                                    hbox:
                                        spacing 26
                                        yalign 0.5

                                        frame:
                                            xsize 240
                                            ysize 292
                                            background Frame(f"gui/mist/pbox_{hkey}.png", 22, 22)
                                            padding (2, 2)
                                            if renpy.loadable(p_img):
                                                add p_img xalign 0.5 yalign 0.5
                                            else:
                                                vbox:
                                                    xalign 0.5
                                                    yalign 0.5
                                                    spacing 6
                                                    text (hen[0] if is_en else hzh[0]) size 44 color hcol font "fonts/lora_reg.ttf" xalign 0.5
                                                    text ui_tr("未导入立绘", "No Portrait") size 12 color "#72869c" font "fonts/lxgw_xihei.ttf" xalign 0.5

                                        vbox:
                                            xsize 404
                                            yalign 0.5
                                            spacing 18

                                            hbox:
                                                xfill True
                                                vbox:
                                                    spacing 3
                                                    text (hen.title() if is_en else hzh) size 26 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                                    text (hzh if is_en else hen) size 12 color hcol font "fonts/lxgw_xihei.ttf" kerning 2
                                                text (f"{hval:02d}" if not main_menu else "—") size 42 color hcol font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5

                                            vbox:
                                                spacing 10
                                                hbox:
                                                    xfill True
                                                    text ui_tr("当前好感度", "Affection") size 13 color "#8b9db2" font "fonts/lxgw_xihei.ttf"
                                                    text (f"{hval} / {hmax}" if not main_menu else ui_tr("未入周目", "In Menu")) size 12 color "#76899e" font "fonts/lxgw_xihei.ttf" xalign 1.0
                                                fixed:
                                                    xsize 396
                                                    ysize 10
                                                    add Frame("gui/mist/prog_track.png", 5, 0) xsize 396 ysize 10
                                                    if bar_w > 0:
                                                        add Frame(f"gui/mist/prog_{hkey}.png", 5, 0) xsize max(10, bar_w) ysize 10

                                            hbox:
                                                spacing 12
                                                for p_var, seen_lbl, elbl_zh, elbl_en in hends:
                                                    $ ok = bool(persistent.unlock_all_routes or is_ending_cleared(p_var, seen_lbl))
                                                    frame:
                                                        xsize 192
                                                        ysize 36
                                                        background (Frame(f"gui/mist/epill_{hkey}.png", 18, 14) if ok else Frame("gui/mist/pill_idle.png", 18, 14))
                                                        text ui_tr(elbl_zh, elbl_en) size 13 color ("#ffffff" if ok else "#7f92a8") font ("fonts/lxgw_xihei.ttf" if ok else "fonts/lxgw_xihei.ttf") xalign 0.5 yalign 0.5

                    # Bottom Tier: Far Side (3 Balanced Frosted Portrait Cards)
                    vbox:
                        spacing 12
                        hbox:
                            xpos 6
                            xsize 1432
                            text ui_tr("里线 · 远月篇（Far Side）", "Far Side of the Moon") size 16 color "#d698a3" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            hbox:
                                xalign 1.0
                                yalign 0.5
                                spacing 18
                                if persistent.unlock_all_routes:
                                    text ui_tr("全解锁彩蛋开启（连点标签 7 次可还原）", "All Unlocked (7x tab click to revert)") size 12 color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5
                                text (f"Endings {cleared_cnt} / 9" if is_en else f"已达成结局 {cleared_cnt} / 9") size 13 color "#dec894" font "fonts/lxgw_xihei.ttf" yalign 0.5
                                if tsuki_ok:
                                    text ui_tr("「月蝕」终章已解锁", "ECLIPSE Unlocked") size 13 color "#f5e4b4" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        hbox:
                            spacing 23
                            for hkey, hzh, hen, hvar, hcol, hends in FAR_HEROINE_PROFILES:
                                $ hval = 0 if main_menu else get_heroine_affection(hvar)
                                $ hmax, hwarm = HEROINE_AFFECTION_SPEC.get(hvar, (15, 6))
                                $ any_clr = bool(persistent.unlock_all_routes or any(is_ending_cleared(pv, sl) for pv, sl, _, _ in hends))
                                $ p_img = f"gui/portraits/{hkey}_warm.png" if (hval >= hwarm or any_clr) else f"gui/portraits/{hkey}_norm.png"
                                $ bar_w = int(round(234 * min(1.0, hval / float(hmax))))

                                frame:
                                    xsize 466
                                    ysize 356
                                    background Frame("gui/mist/card.png", 24, 24)
                                    padding (16, 18)

                                    hbox:
                                        spacing 18
                                        yalign 0.5

                                        frame:
                                            xsize 180
                                            ysize 316
                                            background Frame(f"gui/mist/pbox_{hkey}.png", 22, 22)
                                            padding (2, 6)
                                            if renpy.loadable(p_img):
                                                add p_img xalign 0.5 yalign 0.5
                                            else:
                                                vbox:
                                                    xalign 0.5
                                                    yalign 0.5
                                                    spacing 6
                                                    text (hen[0] if is_en else hzh[0]) size 38 color hcol font "fonts/lora_reg.ttf" xalign 0.5
                                                    text ui_tr("未导入", "Missing") size 12 color "#72869c" font "fonts/lxgw_xihei.ttf" xalign 0.5

                                        vbox:
                                            xsize 236
                                            yalign 0.5
                                            spacing 16

                                            vbox:
                                                spacing 2
                                                text (hen.title() if is_en else hzh) size 23 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                                                text (hzh if is_en else hen) size 11 color hcol font "fonts/lxgw_xihei.ttf" kerning 2

                                            vbox:
                                                spacing 8
                                                hbox:
                                                    xfill True
                                                    text ui_tr(f"好感度 /{hmax}", f"Affection /{hmax}") size 13 color "#8b9db2" font "fonts/lxgw_xihei.ttf" yalign 0.65
                                                    text (f"{hval:02d}" if not main_menu else "—") size 36 color hcol font "fonts/lxgw_xihei.ttf" xalign 1.0 yalign 0.5
                                                fixed:
                                                    xsize 234
                                                    ysize 10
                                                    add Frame("gui/mist/prog_track.png", 5, 0) xsize 234 ysize 10
                                                    if bar_w > 0:
                                                        add Frame(f"gui/mist/prog_{hkey}.png", 5, 0) xsize max(10, bar_w) ysize 10

                                            vbox:
                                                spacing 10
                                                for p_var, seen_lbl, elbl_zh, elbl_en in hends:
                                                    $ ok = bool(persistent.unlock_all_routes or is_ending_cleared(p_var, seen_lbl))
                                                    frame:
                                                        xsize 234
                                                        ysize 36
                                                        background (Frame(f"gui/mist/epill_{hkey}.png", 18, 14) if ok else Frame("gui/mist/pill_idle.png", 18, 14))
                                                        text ui_tr(elbl_zh, elbl_en) size 13 color ("#ffffff" if ok else "#7f92a8") font ("fonts/lxgw_xihei.ttf" if ok else "fonts/lxgw_xihei.ttf") xalign 0.5 yalign 0.5
                                                if len(hends) == 1:
                                                    null height 36


## ==============================================================================
## History, Help & About Screens (Soft Rounded Frosted Mist Cards)
## ==============================================================================
screen history():
    tag menu
    predict False

    $ is_small = renpy.variant("small")
    $ clean_hist = [(h, renpy.filter_text_tags(h.what, allow=gui.history_allow_tags)) for h in _history_list]
    $ clean_hist = [(h, w) for h, w in clean_hist if w and w.strip()]

    use game_menu(ui_tr("文本履历", "History"), scroll="viewport_bottom", subtitle=ui_tr("回溯已阅读的剧情文本 · 点击任意条目可直跳回放", "Review recent dialogue · Tap an entry to roll back")):
        if clean_hist:
            frame:
                xsize 1420
                background Frame("gui/mist/card.png", 24, 24)
                padding (28, 22)

                vbox:
                    xsize 1364
                    spacing 0

                    for hi, (h_entry, what) in enumerate(clean_hist):
                        if hi > 0:
                            add Solid("#dce8f516", xsize=1364, ysize=1)
                        $ rb_id = getattr(h_entry, "rollback_identifier", None)
                        $ rb_act = RollbackToIdentifier(rb_id) if (not main_menu and rb_id is not None) else None
                        button:
                            action rb_act
                            xfill True
                            background None
                            hover_background Frame("gui/mist/nav_hover.png", 14, 12)
                            padding ((18, 20) if is_small else (14, 15))
                            text what:
                                substitute False
                                font get_story_font()
                                size (28 if is_small else 24)
                                color "#e4edf7"
                                hover_color "#ffffff"
                                insensitive_color "#8b9cb0"
                                line_spacing 10
        else:
            text ui_tr("尚无阅读履历记录。", "No dialogue history yet.") size (22 if is_small else 18) color "#7f92a8" font "fonts/lxgw_xihei.ttf" xalign 0.5 yoffset 80

define gui.history_allow_tags = { "alt", "noalt", "rt", "rb", "art", "color" }


screen help():
    tag menu
    $ is_touch = renpy.variant("touch")
    use game_menu(
        ui_tr("操作说明", "Controls"),
        scroll="viewport",
        subtitle=(ui_tr("触控与手势快捷交互", "Touch & gesture controls") if is_touch else ui_tr("键盘与鼠标快捷交互", "Keyboard & mouse shortcuts")),
    ):
        frame:
            xsize 1420
            background Frame("gui/mist/card.png", 24, 24)
            padding (36, 20)

            vbox:
                xfill True
                spacing 0

                if is_touch:
                    $ bindings = [
                        (ui_tr("轻点画面", "Tap Screen"), ui_tr("推进剧情、确认当前选择支", "Advance dialogue or confirm choice")),
                        (ui_tr("底部快捷栏", "Bottom Quick Bar"), ui_tr("一键回溯、履历、快进、自动、快存、快读、隐藏与菜单", "One-tap Back, Log, Skip, Auto, Quick Save/Load, Hide & Menu")),
                        (ui_tr("向右滑动", "Swipe Right"), ui_tr("NVL 分页回溯历史对话（Rollback）", "Rollback previous NVL pages")),
                        (ui_tr("向左滑动", "Swipe Left"), ui_tr("向前回放已回溯文本", "Roll forward rolled-back text")),
                        (ui_tr("向下滑动", "Swipe Down"), ui_tr("隐藏全部文字界面，纯享原画与立绘（轻点恢复）", "Hide text UI to view artwork (tap to restore)")),
                        (ui_tr("向上滑动 / 返回键", "Swipe Up / Android Back"), ui_tr("唤出游戏菜单 / 返回上一级界面", "Open game menu / go back one level")),
                        (ui_tr("画廊全屏", "Gallery Viewer"), ui_tr("轻点画面切换显示/隐藏控制栏，按钮切换差分或上下张", "Tap image to toggle HUD; use bar buttons for prev/next/variants")),
                        (ui_tr("侧边点击回溯", "Edge Tap Rollback"), ui_tr("可在「系统设置 → 画面」开启左/右边缘轻点回溯", "Optional left/right edge tap rollback in Config -> Display")),
                        (ui_tr("数据包与存储", "Data & Storage"), ui_tr("可在「系统设置 → 数据管理」重新导入或清理资源（存档保留）", "Re-import or clear packs in Config -> Data (saves preserved)")),
                    ]
                else:
                    $ bindings = [
                        (ui_tr("左键 / Enter / Space", "Left Click / Enter / Space"), ui_tr("推进剧情、确认当前选择", "Advance dialogue or confirm")),
                        (ui_tr("右键 / Esc", "Right Click / Esc"), ui_tr("唤出游戏菜单 / 返回上一级界面", "Open game menu / go back")),
                        (ui_tr("滚轮向上 / PageUp", "Scroll Up / PageUp"), ui_tr("NVL 分页回溯历史对话（Rollback）", "Rollback previous NVL pages")),
                        (ui_tr("滚轮向下 / PageDown", "Scroll Down / PageDown"), ui_tr("向前回放已回溯文本", "Roll forward rolled-back text")),
                        (ui_tr("按住 Ctrl / Tab", "Hold Ctrl / Tab"), ui_tr("高速快进已读（或全部）文本", "Fast-forward read (or all) text")),
                        (ui_tr("H / 鼠标中键", "H / Middle Click"), ui_tr("隐藏全部文字界面，纯享原画与立绘", "Hide text UI to view artwork")),
                        (ui_tr("F / Alt + Enter", "F / Alt + Enter"), ui_tr("快速切换全屏 / 窗口模式", "Toggle Fullscreen / Windowed")),
                        ("S", ui_tr("保存当前画面高清截图", "Save screenshot")),
                        (ui_tr("画廊全屏：← / → / H", "Gallery Viewer: ← / → / H"), ui_tr("切换差分或上下张 CG，H 隐藏控制栏，Esc 关闭", "Switch variant/CG, H hides HUD, Esc closes")),
                        (ui_tr("音乐鉴赏：Space / ← / →", "Sound Test: Space / ← / →"), ui_tr("播放或暂停当前曲目，左右键切换上下曲", "Play/pause track, Left/Right switch tracks")),
                    ]

                for bi, (kname, kdesc) in enumerate(bindings):
                    if bi > 0:
                        add Solid("#dce8f518", xsize=1348, ysize=1)
                    fixed:
                        xfill True
                        ysize (76 if is_touch else 66)
                        hbox:
                            yalign 0.5
                            spacing 36
                            text kname size (18 if is_touch else 15) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" min_width (300 if is_touch else 280) yalign 0.5
                            text kdesc size (18 if is_touch else 16) color "#e2ecf7" font "fonts/lxgw_xihei.ttf" yalign 0.5


screen about():
    tag menu

    if _update_check_state["status"] == "checking":
        timer 0.25 repeat True action Function(renpy.restart_interaction)

    $ is_touch = renpy.variant("touch")
    $ _upd_st = _update_check_state["status"]
    $ _upd_ver = _update_check_state["latest"]
    $ _upd_url = _update_check_state["url"]
    $ _android_pack = get_installed_pack_info() if renpy.android else None

    use game_menu(ui_tr("关于本作", "About"), scroll="viewport", subtitle=ui_tr("版本与开源许可", "Version & open-source licenses")):
        frame:
            xsize 1420
            background Frame("gui/mist/card.png", 24, 24)
            padding (40, 32)

            vbox:
                xfill True
                spacing 22

                vbox:
                    spacing 6
                    text (f"TSUKIHIME  ~Classic HD~  v{config.version}" if is_ui_en() else f"月姬  ～Classic HD～  v{config.version}") size 30 color "#eef4fa" font "fonts/notoserif_sc.otf"
                    text "Blue Blue Glass Moon, Under The Crimson Air." size 17 color "#a2c6e6" font "fonts/lora_italic.ttf"

                add Solid("#dce8f51c", xsize=1340, ysize=1)

                vbox:
                    xfill True
                    spacing 0
                    $ credits_rows = [
                        (ui_tr("原作", "Original Work"), ui_tr("TYPE-MOON (2000) · 剧本：奈须蘑菇 / 原画：武内崇 / 音乐：KATE", "TYPE-MOON (2000) · Scenario: Kinoko Nasu / Art: Takashi Takeuchi / Music: KATE")),
                        (ui_tr("运行引擎", "Engine"), ui_tr(f"Ren'Py {renpy.version_only} · 非官方开源 BYOA 兼容层（MIT）", f"Ren'Py {renpy.version_only} · Unofficial Open-Source BYOA Engine (MIT)")),
                        (ui_tr("开源字库", "Open Fonts"), ui_tr("霞鹜新晰黑（IPA v1.0）、思源宋体 / 霞鹜文楷 / 思源黑体 / Lora（SIL OFL 1.1）", "LXGW Neo XiHei (IPA v1.0), Noto Serif / LXGW WenKai / Noto Sans / Lora (SIL OFL 1.1)")),
                        (ui_tr("资源来源", "Asset Source"), ui_tr("游戏图像、音频与剧本均由用户本地正版原盘导入", "All game art, audio, and scripts are imported locally from your own copy")),
                    ]
                    if renpy.android and _android_pack:
                        $ _ap_str = (
                            f"{_android_pack.get('scale_tier', '1x')} · {_android_pack.get('audio_format', 'ogg').upper()} · {bghd_format_bytes(_android_pack.get('disk_bytes', 0))}"
                        )
                        $ credits_rows.append((ui_tr("安卓数据包", "Mobile Pack"), _ap_str))

                    for ci, (role, val) in enumerate(credits_rows):
                        if ci > 0:
                            add Solid("#dce8f514", xsize=1340, ysize=1)
                        fixed:
                            xfill True
                            ysize (64 if is_touch else 56)
                            hbox:
                                yalign 0.5
                                spacing 36
                                text role size (17 if is_touch else 15) color "#8ea2b8" font "fonts/lxgw_xihei.ttf" min_width 160 yalign 0.5
                                text bghd_escape_tags(val) substitute False size (17 if is_touch else 15) color "#e4eef9" font "fonts/lxgw_xihei.ttf" yalign 0.5

                add Solid("#dce8f51c", xsize=1340, ysize=1)

                # Official Origin Links & Manual Update Check (Zero Background Telemetry)
                vbox:
                    xfill True
                    spacing 14

                    hbox:
                        spacing 14
                        yalign 0.5

                        button:
                            action OpenURL(OFFICIAL_GITHUB_URL)
                            ysize (54 if is_touch else 40)
                            background Frame("gui/mist/pill_active.png", 18, 14)
                            hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                            padding ((24, 0) if is_touch else (20, 0))
                            text ui_tr("GitHub 开源仓库", "GitHub Repository") size (17 if is_touch else 14) color "#eef4fa" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        button:
                            action OpenURL(OFFICIAL_BILIBILI_URL)
                            ysize (54 if is_touch else 40)
                            background Frame("gui/mist/pill_idle.png", 18, 14)
                            hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                            padding ((24, 0) if is_touch else (20, 0))
                            text ui_tr("作者 B 站主页", "Author Bilibili") size (17 if is_touch else 14) color "#dce6f2" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        button:
                            action Function(tsuki_trigger_manual_update_check)
                            ysize (54 if is_touch else 40)
                            background Frame("gui/mist/pill_idle.png", 18, 14)
                            hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                            padding ((24, 0) if is_touch else (20, 0))
                            text (ui_tr("检查中...", "Checking...") if _upd_st == "checking" else ui_tr("手动检查更新", "Check Updates")) size (17 if is_touch else 14) color ("#a2c6e6" if _upd_st == "checking" else "#dce6f2") hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        if renpy.android:
                            button:
                                action [Function(bghd_importer_reset), Show("byoa_android_reimport_modal")]
                                ysize 54
                                background Frame("gui/mist/pill_idle.png", 18, 14)
                                hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                                padding (24, 0)
                                text ui_tr("更换数据包", "Re-import Pack") size 17 color "#a2c6e6" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

                        if not renpy.android:
                            if _upd_st == "available":
                                button:
                                    action OpenURL(_upd_url)
                                    ysize (54 if is_touch else 40)
                                    background Frame("gui/mist/pill_gold.png", 18, 14)
                                    hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                                    padding (18, 0)
                                    text (f"New Release {_upd_ver} · Download" if is_ui_en() else f"发现新版本 {_upd_ver} · 点击前往") size (16 if is_touch else 14) color "#fff5d8" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "latest":
                                text (f"Up to date ({_upd_ver})" if is_ui_en() else f"当前已是最新版本（{_upd_ver}）") size (15 if is_touch else 13) color "#8ee6c6" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "unavailable":
                                text ui_tr("暂未检测到公开发行版本，可直接访问 GitHub 查看", "No public release detected yet; check GitHub directly") size (15 if is_touch else 13) color "#93a5bc" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "error":
                                text ui_tr("检查失败或超时，请直接点击左侧 GitHub 按钮访问", "Update check failed; open GitHub directly") size (15 if is_touch else 13) color "#e0a2ac" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "idle":
                                text ui_tr(f"当前版本 v{config.version}（仅手动触发，启动不自动联网）", f"v{config.version} (manual check only; never connects automatically)") size 13 color "#7e90a6" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    if renpy.android and _upd_st in ("available", "latest", "unavailable", "error"):
                        hbox:
                            spacing 14
                            yalign 0.5
                            if _upd_st == "available":
                                button:
                                    action OpenURL(_upd_url)
                                    ysize 50
                                    background Frame("gui/mist/pill_gold.png", 18, 14)
                                    hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                                    padding (22, 0)
                                    text (f"New Release {_upd_ver} · Download" if is_ui_en() else f"发现新版本 {_upd_ver} · 点击前往") size 16 color "#fff5d8" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "latest":
                                text (f"Up to date ({_upd_ver})" if is_ui_en() else f"当前已是最新版本（{_upd_ver}）") size 16 color "#8ee6c6" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "unavailable":
                                text ui_tr("暂未检测到公开发行版本，可直接访问 GitHub 查看", "No public release detected yet; check GitHub directly") size 16 color "#93a5bc" font "fonts/lxgw_xihei.ttf" yalign 0.5
                            elif _upd_st == "error":
                                text ui_tr("检查失败或超时，请直接点击上方 GitHub 按钮访问", "Update check failed; open GitHub directly") size 16 color "#e0a2ac" font "fonts/lxgw_xihei.ttf" yalign 0.5

                    text ui_tr(
                        "永久免费开源，谨防付费倒卖与过期搬运；获取最新版与反馈问题请访问上方官方主页。",
                        "Free and open-source forever. Beware of paid resellers or outdated reposts; visit the official pages above for updates and feedback."
                    ) size (15 if is_touch else 13) color "#9db2c8" font "fonts/lxgw_xihei.ttf"

                text ui_tr(
                    "本项目为非官方开源兼容引擎，与 TYPE-MOON 无关联；所有原作版权归 TYPE-MOON / Notes Co., Ltd. 所有。",
                    "Unofficial open-source compatibility engine unaffiliated with TYPE-MOON. All original work copyrights belong to TYPE-MOON / Notes Co., Ltd."
                ) size (15 if is_touch else 13) color "#788aa0" font "fonts/lxgw_xihei.ttf"


## ==============================================================================
## Safe Confirm Modal - Soft Rounded Frosted Glass Dialog (NO Space/Enter Confirm!)
## ==============================================================================
init -1 python:
    CONFIRM_PROMPT_TRANSLATIONS = {
        "Are you sure you want to quit?": "确定要退出《月姬》吗？",
        "Are you sure you want to return to the main menu?\nThis will lose unsaved progress.": "确定要返回标题画面吗？\n未保存的游玩进度将会丢失。",
        "Are you sure you want to return to the main menu? This will lose unsaved progress.": "确定要返回标题画面吗？\n未保存的游玩进度将会丢失。",
        "Are you sure you want to return to the main menu?": "确定要返回标题画面吗？\n未保存的游玩进度将会丢失。",
        "Are you sure you want to overwrite your save?": "确定要覆盖当前存档记录吗？",
        "Loading will lose unsaved progress.\nAre you sure you want to do this?": "读取记录将丢失当前未保存进度，确定继续吗？",
        "Are you sure you want to delete this save?": "确定要永久删除这条存档记录吗？",
        "Are you sure you want to end the replay?": "确定要结束当前回放吗？",
    }

screen confirm(message, yes_action, no_action):
    modal True
    zorder 300
    $ is_small = renpy.variant("small")

    add Solid("#070a12d6") at modal_backdrop_fade

    frame:
        xalign 0.5
        yalign 0.5
        xsize (840 if is_small else 660)
        yminimum (340 if is_small else 276)
        background Frame("gui/mist/modal.png", 28, 28)
        padding (40, 34)
        at modal_editorial_in

        vbox:
            xalign 0.5
            yalign 0.5
            spacing 26

            hbox:
                xalign 0.5
                spacing 8
                add "gui/mist/dot_accent.png" yalign 0.5
                text ui_tr("操作确认", "Confirm") size (18 if is_small else 14) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5

            $ confirm_text = message if is_ui_en() else CONFIRM_PROMPT_TRANSLATIONS.get(message, _(message))
            text confirm_text:
                size (25 if is_small else 20)
                color "#eef4fa"
                font "fonts/lxgw_xihei.ttf"
                textalign 0.5
                xalign 0.5
                line_spacing 9

            hbox:
                xalign 0.5
                spacing 28

                button:
                    action yes_action
                    xsize (240 if is_small else 184)
                    ysize (66 if is_small else 46)
                    background Frame("gui/mist/pill_active.png", 20, 16)
                    hover_background Frame("gui/mist/pill_rose.png", 20, 16)
                    text ui_tr("确认", "Confirm") size (21 if is_small else 16) color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                button:
                    action no_action
                    activate_sound "audio/ui_cancel.wav"
                    xsize (240 if is_small else 184)
                    ysize (66 if is_small else 46)
                    background Frame("gui/mist/pill_idle.png", 20, 16)
                    hover_background Frame("gui/mist/pill_hover.png", 20, 16)
                    text ui_tr("取消", "Cancel") size (21 if is_small else 16) color "#c8d6e6" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

    key "game_menu" action no_action
    key "K_ESCAPE" action no_action
    key "K_AC_BACK" action no_action


## ==============================================================================
## Soft Floating Skip Indicator & Notify Toast
## ==============================================================================
screen skip_indicator():
    zorder 100
    $ is_mob = bool(renpy.mobile or renpy.variant("mobile"))
    frame:
        xpos (52 if is_mob else 24)
        ypos (30 if is_mob else gui.skip_ypos)
        background Frame("gui/mist/quick_pill.png", 20, 16)
        padding (18, 7)
        hbox:
            spacing 8
            yalign 0.5
            add "gui/mist/dot_accent.png" yalign 0.5
            text ui_tr("快进中", "Skipping") size (18 if is_mob else 14) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
            text "▶" at delayed_blink(0.0, 0.9) size (14 if is_mob else 10) color "#a2c6e6" font "fonts/lxgw_xihei.ttf" yalign 0.5
            text "▶" at delayed_blink(0.2, 0.9) size (14 if is_mob else 10) color "#c4dcf2" font "fonts/lxgw_xihei.ttf" yalign 0.5
            text "▶" at delayed_blink(0.4, 0.9) size (14 if is_mob else 10) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5

transform delayed_blink(delay, cycle):
    alpha 0.30
    pause delay
    block:
        linear 0.18 alpha 1.0
        pause 0.18
        linear 0.18 alpha 0.30
        pause (cycle - 0.36)
        repeat

screen notify(message):
    zorder 100
    $ is_mob = bool(renpy.mobile or renpy.variant("mobile"))
    frame at notify_appear:
        xpos (52 if is_mob else 24)
        ypos (84 if is_mob else gui.notify_ypos)
        background Frame("gui/mist/quick_pill.png", 20, 16)
        padding (18, 8)
        hbox:
            spacing 10
            add "gui/mist/dot_accent.png" yalign 0.5
            text "[message!tq]" size (18 if is_mob else 14) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
    timer 3.0 action Hide("notify")

transform notify_appear:
    on show:
        alpha 0
        linear 0.2 alpha 1.0
    on hide:
        linear 0.4 alpha 0.0
