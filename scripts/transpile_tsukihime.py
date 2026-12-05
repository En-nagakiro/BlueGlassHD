# -*- coding: utf-8 -*-
r"""
Tsukihime Classic HD - AST NScripter -> Ren'Py 8.6.x NVL Transpiler (PC CLI Shim)
=================================================================================
Thin CLI & compatibility wrapper over the shared pure-stdlib package:
  Tsukihime_HD/game/python-packages/bghd_importer/transpiler.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_0TXT = os.environ.get("TSUKIHIME_SCRIPT", "")
FALLBACK_0TXT = ""
OUT_GAME = os.path.join(ROOT, "Tsukihime_HD", "game")

if not getattr(sys, "frozen", False):
    _PKG_ROOT = os.path.join(ROOT, "Tsukihime_HD", "game", "python-packages")
    if _PKG_ROOT not in sys.path:
        sys.path.insert(0, _PKG_ROOT)

from bghd_importer.transpiler import (  # noqa: E402, F401
    AUDIO_MAP,
    BUILTIN_STAGE_VARS,
    COMMENTARY_PATTERNS,
    DEAD_SYSTEM_LABELS,
    ENGINE_COMMANDS_TO_IGNORE,
    ENGINE_LOCAL_VARS,
    ENGINE_REQUIRED_LOCAL_VARS,
    PERSISTENT_VARS,
    TERMINOLOGY_REPLACEMENTS,
    TsukihimeASTTranspiler as _CoreTranspiler,
    decode_nscripter_bytes,
    map_var,
)


class TsukihimeASTTranspiler(_CoreTranspiler):
    """PC wrapper providing default out_game_dir=Tsukihime_HD/game."""

    def __init__(self, script_path=None, out_game_dir=None, script_text=None,
                 edition_lang=None, audio_ext_map=None, quiet=False):
        super().__init__(
            script_path=script_path,
            out_game_dir=out_game_dir or OUT_GAME,
            script_text=script_text,
            edition_lang=edition_lang,
            audio_ext_map=audio_ext_map,
            quiet=quiet,
        )


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Transpile NScripter Tsukihime script (0.txt / nscript.dat) to Ren'Py NVL.")
    ap.add_argument("--source", default="", help="Path to 0.txt or nscript.dat")
    ap.add_argument("--out", default=OUT_GAME, help="Target Ren'Py game/ directory")
    args = ap.parse_args()
    src = args.source or (SRC_0TXT if os.path.exists(SRC_0TXT) else FALLBACK_0TXT)
    if not os.path.exists(src):
        print(f"[ERROR] Source script not found at {src}")
        sys.exit(1)
    t = TsukihimeASTTranspiler(script_path=src, out_game_dir=args.out)
    t.transpile_all()


if __name__ == "__main__":
    main()
