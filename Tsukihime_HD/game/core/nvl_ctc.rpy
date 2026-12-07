## ==============================================================================
## core/nvl_ctc.rpy - NVL Dual Line-Wait (@) & Page-Break (\) CTC Markers
## Zero re-import required · 100% old-save compatible (define constant)
## ==============================================================================

init -2:
    # Subtle, calm Frosted Mist breathing pulse for inline nestled-close CTC icons
    transform tsuki_ctc_line_anim(scale=0.56, yoff=14):
        zoom scale
        yoffset yoff
        alpha 0.0
        easein 0.14 alpha 0.88
        block:
            easein_quad 0.85 alpha 0.38
            easeout_quad 0.85 alpha 0.90
            repeat

    transform tsuki_ctc_page_anim(scale=0.56, yoff=14):
        zoom scale
        yoffset yoff
        alpha 0.0
        easein 0.14 alpha 0.96
        block:
            easein_quad 0.72 alpha 0.46
            easeout_quad 0.72 alpha 1.00
            repeat


init -2 python:
    _NVL_LOOKAHEAD_STOP_TYPES = (
        renpy.ast.Say,
        renpy.ast.Menu,
        renpy.ast.If,
        renpy.ast.While,
        renpy.ast.Jump,
        renpy.ast.Call,
        renpy.ast.Return,
    )

    def tsuki_ctc_scale(font_size=None):
        """Scale 2x-retina CTC icons proportionally with NVL story font size."""
        try:
            fs = float(font_size if font_size is not None else getattr(persistent, "nvl_font_size", 33))
        except Exception:
            fs = 33.0
        return max(0.42, min(0.84, (fs / 33.0) * 0.56))

    def tsuki_ctc_yoffset(font_size=None):
        """Optically center top-aligned inline CTC icons against the CJK glyph midline/baseline."""
        try:
            fs = float(font_size if font_size is not None else getattr(persistent, "nvl_font_size", 33))
        except Exception:
            fs = 33.0
        return int(round(fs * 0.42))

    def _tsuki_ctc_preview_fn(st, at, kind="line"):
        img = "gui/mist/ctc_page.png" if kind == "page" else "gui/mist/ctc_line.png"
        if not renpy.loadable(img):
            return Null(), None
        return Transform(img, zoom=tsuki_ctc_scale(), yoffset=tsuki_ctc_yoffset()), None

    def _tsuki_is_nvl_clear_node(node):
        if isinstance(node, renpy.ast.UserStatement):
            line = (getattr(node, "line", None) or "").strip()
            if line == "nvl clear":
                return True
            try:
                if node.get_name() == ("nvl", "clear"):
                    return True
            except Exception:
                pass
        elif isinstance(node, renpy.ast.Python):
            try:
                src = getattr(getattr(node, "code", None), "source", "") or ""
                if "nvl_clear()" in src:
                    return True
            except Exception:
                pass
        return False

    def tsuki_nvl_is_page_break(start_node=None, max_steps=24):
        """
        Walk compiled Ren'Py AST nodes forward from the current Say node to
        determine whether an `nvl clear` executes before the next dialogue,
        choice, or control-flow boundary.

        Stock Ren'Py `nvl_clear_next()` stops on every `$ ...` Python statement
        because `renpy.ast.Python.scry()` sets `rv.interacts = True`, mislabeling
        300+ page-ends in Tsukihime where `$ tsuki_*` or `$ renpy.pause(...)`
        sits immediately before `nvl clear`.
        """
        try:
            if start_node is None:
                cur_name = renpy.game.context().current
                if cur_name is None:
                    return False
                start_node = renpy.game.script.lookup(cur_name)
            if start_node is None:
                return False

            cur = getattr(start_node, "next", None)
            seen = set()
            steps = 0

            while cur is not None and steps < max_steps:
                nid = id(cur)
                if nid in seen:
                    return False
                seen.add(nid)
                steps += 1

                if _tsuki_is_nvl_clear_node(cur):
                    return True

                if isinstance(cur, _NVL_LOOKAHEAD_STOP_TYPES):
                    return False

                if isinstance(cur, renpy.ast.Translate):
                    nxt = None
                    try:
                        nxt = cur.lookup()
                    except Exception:
                        nxt = None
                    if nxt is not None and nxt is not cur:
                        cur = nxt
                        continue
                    cur = getattr(cur, "next", None)
                    continue

                if isinstance(cur, renpy.ast.UserStatement):
                    line = (getattr(cur, "line", None) or "").strip()
                    if line.startswith(("call ", "call\t")):
                        return False
                    try:
                        cur = cur.get_next()
                    except Exception:
                        cur = getattr(cur, "next", None)
                    continue

                cur = getattr(cur, "next", None)
        except Exception:
            return False

        return False

    @renpy.pure
    class TsukiNVLCharacter(NVLCharacter):
        """
        NVLCharacter subclass providing distinct Frosted Mist line-wait (@)
        and page-break (\\) nestled-close CTC indicators via AST lookahead.
        """

        def do_display(self, who, what, multiple=None, retain=None, **display_args):
            if renpy.is_warping():
                return

            renpy.translation.check_language()

            page = self.clear or tsuki_nvl_is_page_break()

            if getattr(persistent, "enable_nvl_ctc", True):
                img = "gui/mist/ctc_page.png" if page else "gui/mist/ctc_line.png"
                if renpy.loadable(img):
                    sc = tsuki_ctc_scale()
                    yo = tsuki_ctc_yoffset()
                    tr = tsuki_ctc_page_anim(scale=sc, yoff=yo) if page else tsuki_ctc_line_anim(scale=sc, yoff=yo)
                    display_args["ctc"] = At(img, tr)
                    display_args["ctc_position"] = "nestled-close"
                else:
                    display_args["ctc"] = None
            else:
                display_args["ctc"] = None

            # Never show click markers during inline timed pauses ({w=sec}).
            display_args["ctc_pause"] = None
            display_args["ctc_timedpause"] = None

            if config.nvl_paged_rollback:
                if page:
                    checkpoint = True
                else:
                    rfi = renpy.roll_forward_info()

                    if rfi is not None:
                        renpy.checkpoint(rfi, keep_rollback=True, hard=False)
                        return

                    checkpoint = False
            else:
                checkpoint = True

            if multiple is not None:
                self.push_nvl_list(who, what, multiple=multiple)
            else:
                self.push_nvl_list(who, what)

            renpy.display_say(
                who,
                what,
                nvl_show_core,
                checkpoint=checkpoint,
                multiple=multiple,
                **display_args)

            self.pop_nvl_list()


init -1:
    image tsuki_ctc_line_preview = DynamicDisplayable(_tsuki_ctc_preview_fn, kind="line")
    image tsuki_ctc_page_preview = DynamicDisplayable(_tsuki_ctc_preview_fn, kind="page")
