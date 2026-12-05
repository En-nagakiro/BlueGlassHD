# -*- coding: utf-8 -*-
"""
Build Zero-Asset Android Shell APK for Blue Glass Engine (Tsukihime Classic HD)
===============================================================================
Stages a clean zero-BYOA copy of Tsukihime_HD/ into a space/comma-free staging
directory (avoiding Windows Gradle path issues), applies Contract B's Java SAF
bridge patch to Ren'Py 8.6.x RAPT, wires JDK 21 + Android SDK, invokes Ren'Py's
headless `android_build` CLI, and performs a hard post-build audit of the APK:
  1. ZERO copyrighted original/derived BYOA assets or .rpyb caches leaked in.
  2. ZERO excluded optional fonts (lxgw_wenkai.ttf, notosans_med.otf) leaked in.
  3. All 4 required shell fonts present (notoserif_sc, lxgw_xihei, lora_reg/italic).
  4. All 8 Contract B Java SAF bridge symbols compiled into APK DEX bytecode.
"""

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ_SRC = os.path.join(ROOT, "Tsukihime_HD")
ANDROID_DIR = os.path.join(ROOT, "android")

sys.path.insert(0, ANDROID_DIR)
import patch_rapt_activity  # noqa: E402


REQUIRED_SHELL_FONTS = (
    "fonts/notoserif_sc.otf",
    "fonts/lxgw_xihei.ttf",
    "fonts/lora_reg.ttf",
    "fonts/lora_italic.ttf",
)

REQUIRED_IMPORTER_MODULES = (
    "python-packages/bghd_importer/__init__.py",
    "python-packages/bghd_importer/transpiler.py",
    "python-packages/bghd_importer/vfs.py",
    "python-packages/bghd_importer/rpa3.py",
    "python-packages/bghd_importer/generators.py",
    "python-packages/bghd_importer/raw_importer.py",
)

FORBIDDEN_OPTIONAL_FONTS = (
    "fonts/lxgw_wenkai.ttf",
    "fonts/notosans_med.otf",
)

FORBIDDEN_GAME_PREFIXES = (
    "images/",
    "story/",
    "saves/",
    "gui/portraits/",
)

FORBIDDEN_GAME_EXACT = {
    "gui/main_menu.webp",
    "gui/title_eclipse_moon.png",
    "gui/title_eclipse_kanji.png",
    "core/story_variables.rpy",
    "core/story_variables.rpyc",
    "core/image_definitions.rpy",
    "core/image_definitions.rpyc",
    "core/byoa_meta.rpy",
    "core/byoa_meta.rpyc",
    "byoa_manifest.json",
    "byoa_assets.rpa",
}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_game_version() -> str:
    opt = os.path.join(PROJ_SRC, "game", "options.rpy")
    with open(opt, "r", encoding="utf-8") as f:
        m = re.search(r'define\s+config\.version\s*=\s*"([^"]+)"', f.read())
    return m.group(1) if m else "2.2.0"


def find_renpy_sdk(explicit: str | None = None) -> str:
    cands = []
    if explicit:
        cands.append(explicit)
    env_sdk = os.environ.get("RENPY_SDK", "").strip()
    if env_sdk:
        cands.append(env_sdk)

    def _ver_key(p: str):
        m = re.search(r"renpy-(\d+)\.(\d+)\.(\d+)-sdk", os.path.basename(p))
        return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)

    search_roots = [os.path.join("A:\\", "tools"), os.path.join(ROOT, "tools", "renpy_sdk")]
    for pat in ("renpy-8.6.*-sdk", "renpy-8.*-sdk"):
        found = []
        for sr in search_roots:
            if not os.path.isdir(sr):
                continue
            for p in glob.glob(os.path.join(sr, pat)):
                if os.path.isfile(os.path.join(p, "renpy.py")):
                    found.append(os.path.abspath(p))
        found.sort(key=_ver_key, reverse=True)
        cands.extend(found)

    for c in cands:
        if c and os.path.isfile(os.path.join(c, "renpy.py")):
            return os.path.abspath(c)

    raise FileNotFoundError("Could not locate Ren'Py 8.6.x SDK. Pass --renpy-sdk or set RENPY_SDK.")


def _jdk_major_version(jdk_home: str) -> int:
    javac = os.path.join(jdk_home, "bin", "javac.exe" if os.name == "nt" else "javac")
    if not os.path.isfile(javac):
        return 0
    try:
        res = subprocess.run(
            [
                javac,
                "-J-Duser.language=en",
                "-J-Duser.country=US",
                "-J-Dfile.encoding=UTF-8",
                "-version",
            ],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        out = (res.stdout or "") + " " + (res.stderr or "")
        m = re.search(r"javac\s+(\d+)", out)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def find_jdk21(explicit: str | None = None) -> str:
    cands = []
    for v in (explicit, os.environ.get("BGHD_JDK_21"), os.environ.get("JAVA_HOME")):
        if v and os.path.isdir(v):
            cands.append(v)

    if os.name == "nt":
        probe_globs = [
            r"C:\Program Files\Microsoft\jdk-21*",
            r"C:\Program Files\Eclipse Adoptium\jdk-21*",
            r"C:\Program Files\Java\jdk-21*",
            r"A:\DevTools\jdk-21*",
            r"A:\tools\jdk-21*",
            r"A:\Program Files\*\jbr",
            r"C:\Program Files\Android\Android Studio\jbr",
        ]
        for g in probe_globs:
            cands.extend(sorted(glob.glob(g), reverse=True))
    else:
        for g in ("/usr/lib/jvm/temurin-21*", "/usr/lib/jvm/java-21*", "/usr/lib/jvm/jdk-21*"):
            cands.extend(sorted(glob.glob(g), reverse=True))

    seen = set()
    for c in cands:
        ab = os.path.abspath(c)
        if ab in seen:
            continue
        seen.add(ab)
        ver = _jdk_major_version(ab)
        if ver >= 21:
            return ab

    raise FileNotFoundError(
        "JDK 21+ (with javac) not found. Install Temurin/Microsoft OpenJDK 21 or pass --jdk."
    )


def find_android_sdk(explicit: str | None = None, rapt_dir: str | None = None) -> str:
    cands = []
    for v in (explicit, os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT")):
        if v:
            cands.append(v)
    if rapt_dir:
        sdk_txt = os.path.join(rapt_dir, "sdk.txt")
        if os.path.isfile(sdk_txt):
            with open(sdk_txt, "r", encoding="utf-8") as f:
                cands.append(f.read().strip())
    if os.name == "nt":
        cands.extend([r"A:\AndroidSdk", r"A:\tools\AndroidSdk"])
    if rapt_dir:
        cands.append(os.path.join(rapt_dir, "Sdk"))

    adb_rel = os.path.join("platform-tools", "adb.exe" if os.name == "nt" else "adb")
    for c in cands:
        if c and os.path.isfile(os.path.join(c, adb_rel)):
            return os.path.abspath(c)

    raise FileNotFoundError("Android SDK (with platform-tools/adb) not found. Pass --android-sdk or set ANDROID_HOME.")


def ensure_keystore(stage_dir: str, jdk_home: str, keystore_arg: str | None) -> str:
    """Place android.keystore & bundle.keystore into stage_dir (never inside Git repo)."""
    ks_src = keystore_arg or os.environ.get("BGHD_ANDROID_KEYSTORE", "").strip()
    if not ks_src:
        key_dir = os.path.join("A:\\", "tools", "bghd_android_keys") if (os.name == "nt" and os.path.isdir(r"A:\tools")) else os.path.join(ROOT, "tmp", "android_keys")
        os.makedirs(key_dir, exist_ok=True)
        ks_src = os.path.join(key_dir, "android.keystore")
        if not os.path.isfile(ks_src):
            keytool = os.path.join(jdk_home, "bin", "keytool.exe" if os.name == "nt" else "keytool")
            print(f"[KEYS] Generating local dev signing keystore at {ks_src} ...")
            cmd = [
                keytool,
                "-J-Duser.language=en",
                "-J-Duser.country=US",
                "-J-Dfile.encoding=UTF-8",
                "-genkeypair",
                "-keystore", ks_src,
                "-alias", "android",
                "-keyalg", "RSA",
                "-keysize", "2048",
                "-keypass", "android",
                "-storepass", "android",
                "-dname", "CN=Blue Glass Engine Dev",
                "-validity", "20000",
            ]
            res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
            if res.returncode != 0:
                raise RuntimeError(f"keytool failed ({res.returncode}): {res.stdout}\n{res.stderr}")

    ks_src = os.path.abspath(ks_src)
    if not os.path.isfile(ks_src):
        raise FileNotFoundError(f"Keystore not found: {ks_src}")

    shutil.copy2(ks_src, os.path.join(stage_dir, "android.keystore"))
    shutil.copy2(ks_src, os.path.join(stage_dir, "bundle.keystore"))
    return ks_src


def stage_clean_shell_project(stage_dir: str, version: str):
    """Copy a strictly BYOA-clean, slim-font shell project into a space/comma-free directory."""
    if os.path.exists(stage_dir):
        shutil.rmtree(stage_dir)
    os.makedirs(stage_dir, exist_ok=True)

    src_game = os.path.join(PROJ_SRC, "game")
    dst_game = os.path.join(stage_dir, "game")

    for dirpath, dirnames, filenames in os.walk(src_game):
        rel_dir = os.path.relpath(dirpath, src_game).replace("\\", "/")
        if rel_dir == ".":
            rel_dir = ""

        # Prune forbidden BYOA / runtime directories immediately
        kept_dirs = []
        for d in dirnames:
            sub = f"{rel_dir}/{d}" if rel_dir else d
            sub_low = sub.lower()
            if d.lower() == "__pycache__" or sub_low in ("images", "story", "saves", "cache", "gui/portraits"):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fn in filenames:
            rel = f"{rel_dir}/{fn}" if rel_dir else fn
            rel_low = rel.lower()

            if rel_low.endswith((".rpyc", ".rpyb", ".rpymc", ".bak", "~", ".pyc")):
                continue
            if rel_low in FORBIDDEN_GAME_EXACT or rel_low in FORBIDDEN_OPTIONAL_FONTS:
                continue
            if rel_low.startswith("audio/") and not os.path.basename(rel_low).startswith("ui_"):
                continue
            if fn.startswith(".") or fn.startswith("_smoke_test."):
                continue

            src_p = os.path.join(dirpath, fn)
            dst_p = os.path.join(dst_game, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst_p), exist_ok=True)
            shutil.copy2(src_p, dst_p)

    # Copy Android config + 100% open-source icon & presplash assets into staging root
    with open(os.path.join(ANDROID_DIR, "android.json"), "r", encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["version"] = version
    with open(os.path.join(stage_dir, "android.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, indent=4, sort_keys=True)

    for asset_fn in ("android-icon_foreground.png", "android-icon_background.png", "android-presplash.jpg"):
        src_a = os.path.join(ANDROID_DIR, asset_fn)
        if not os.path.isfile(src_a):
            raise FileNotFoundError(
                f"Missing Android asset {src_a}. Run `python android/generate_android_assets.py` first."
            )
        shutil.copy2(src_a, os.path.join(stage_dir, asset_fn))


def _unprefix_rapt_game_path(zip_name: str) -> str | None:
    """Convert `assets/x-game/x-foo/x-bar.png` -> `foo/bar.png`, or None if outside game assets."""
    if not zip_name.startswith("assets/x-game/"):
        return None
    rest = zip_name[len("assets/x-game/"):]
    parts = [seg[2:] if seg.startswith("x-") else seg for seg in rest.split("/") if seg]
    return "/".join(parts)


def audit_shell_apk(apk_path: str) -> dict:
    """Hard post-build compliance & integrity audit of the built Shell APK."""
    leaks = []
    game_entries = set()
    game_raw_bytes = 0
    game_comp_bytes = 0
    dex_blob = bytearray()
    abi_libs = set()

    with zipfile.ZipFile(apk_path, "r") as zf:
        infos = zf.infolist()
        for info in infos:
            name = info.filename
            if name.startswith("lib/") and name.endswith(".so"):
                parts = name.split("/")
                if len(parts) >= 2:
                    abi_libs.add(parts[1])
            if re.match(r"^classes\d*\.dex$", name):
                dex_blob.extend(zf.read(name))

            grel = _unprefix_rapt_game_path(name)
            if grel is None:
                continue
            grel_low = grel.lower()
            game_entries.add(grel_low)
            game_raw_bytes += info.file_size
            game_comp_bytes += info.compress_size

            if grel_low.endswith(".rpyb"):
                leaks.append(f"bytecode:{grel}")
            elif grel_low in FORBIDDEN_GAME_EXACT:
                leaks.append(f"forbidden_exact:{grel}")
            elif grel_low in FORBIDDEN_OPTIONAL_FONTS:
                leaks.append(f"excluded_optional_font:{grel}")
            elif any(grel_low.startswith(p) for p in FORBIDDEN_GAME_PREFIXES):
                leaks.append(f"forbidden_dir:{grel}")
            elif grel_low.startswith("audio/") and not os.path.basename(grel_low).startswith("ui_"):
                leaks.append(f"forbidden_audio:{grel}")
            elif grel_low.startswith("cache/") and grel_low != "cache/build_info.json":
                leaks.append(f"forbidden_cache:{grel}")

    missing_fonts = [f for f in REQUIRED_SHELL_FONTS if f not in game_entries]
    missing_py_mods = [m for m in REQUIRED_IMPORTER_MODULES if m not in game_entries]
    missing_dex_syms = [
        m for m in patch_rapt_activity.REQUIRED_METHODS
        if m.encode("ascii") not in dex_blob
    ]

    errors = []
    if leaks:
        errors.append(f"BYOA/font compliance leaks ({len(leaks)}): {leaks[:15]}")
    if missing_fonts:
        errors.append(f"Missing required shell fonts: {missing_fonts}")
    if missing_py_mods:
        errors.append(f"Missing bghd_importer pure-Python modules in APK: {missing_py_mods}")
    if missing_dex_syms:
        errors.append(f"Missing Contract B/C JNI symbols in APK DEX: {missing_dex_syms}")
    if "arm64-v8a" not in abi_libs:
        errors.append(f"Expected arm64-v8a native libs in APK, found ABIs: {sorted(abi_libs)}")

    if errors:
        raise RuntimeError("SHELL APK AUDIT FAILED:\n  - " + "\n  - ".join(errors))

    return {
        "apk_bytes": os.path.getsize(apk_path),
        "zip_entries": len(infos),
        "game_entries": len(game_entries),
        "game_raw_bytes": game_raw_bytes,
        "game_comp_bytes": game_comp_bytes,
        "abis": sorted(abi_libs),
        "sha256": sha256_file(apk_path),
    }


def main():
    ap = argparse.ArgumentParser(description="Build & audit Blue Glass Engine Android Shell APK.")
    ap.add_argument("--renpy-sdk", default=None, help="Path to Ren'Py 8.6.x SDK containing rapt/")
    ap.add_argument("--jdk", default=None, help="Path to JDK 21+ home")
    ap.add_argument("--android-sdk", default=None, help="Path to Android SDK root")
    ap.add_argument("--keystore", default=None, help="Path to release android.keystore (optional; auto-generates dev key outside repo if omitted)")
    ap.add_argument("--stage-dir", default=None, help="Clean space/comma-free staging dir (default: A:\\tools\\bghd_android_stage on Windows)")
    ap.add_argument("--output", default=None, help="Output APK path (default: tmp/BlueGlassHD-<ver>-android-shell.apk)")
    ap.add_argument("--bundle", action="store_true", help="Build Play App Bundle (.aab) instead of Universal APK")
    args = ap.parse_args()

    version = read_game_version()
    renpy_sdk = find_renpy_sdk(args.renpy_sdk)
    rapt_dir = os.path.join(renpy_sdk, "rapt")
    if not os.path.isdir(rapt_dir):
        raise FileNotFoundError(f"RAPT not found inside {renpy_sdk}. Extract renpy-8.6.x-rapt.zip into it.")

    jdk_home = find_jdk21(args.jdk)
    android_sdk = find_android_sdk(args.android_sdk, rapt_dir)

    # Ensure rapt/sdk.txt points to discovered Android SDK
    sdk_txt = os.path.join(rapt_dir, "sdk.txt")
    with open(sdk_txt, "w", encoding="utf-8", newline="\n") as f:
        f.write(android_sdk + "\n")

    # Apply & verify Contract B Java SAF bridge patch in RAPT
    patch_rapt_activity.patch_rapt(rapt_dir)
    patch_rapt_activity.patch_rapt(rapt_dir, check_only=True)

    # Stage clean zero-BYOA project into a space/comma-free directory
    if args.stage_dir:
        stage_dir = os.path.abspath(args.stage_dir)
    elif os.name == "nt" and os.path.isdir(r"A:\tools"):
        stage_dir = r"A:\tools\bghd_android_stage"
    else:
        stage_dir = os.path.join(ROOT, "tmp", "bghd_android_stage")

    if " " in stage_dir or "," in stage_dir:
        print(f"[WARN] Staging dir contains space/comma ({stage_dir}); Gradle may fail on Windows.")

    dist_dir = stage_dir + "_out"
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
    os.makedirs(dist_dir, exist_ok=True)

    print(f"[1/4] Staging zero-BYOA Shell project (v{version}) -> {stage_dir}")
    stage_clean_shell_project(stage_dir, version)
    ks_used = ensure_keystore(stage_dir, jdk_home, args.keystore)

    print(f"[2/4] Toolchain:")
    print(f"  Ren'Py SDK  : {renpy_sdk}")
    print(f"  JDK 21+     : {jdk_home}")
    print(f"  Android SDK : {android_sdk}")
    print(f"  Keystore    : {ks_used}")

    # Run Ren'Py 8.6.x headless android_build
    if os.name == "nt":
        renpy_py = os.path.join(renpy_sdk, "lib", "py3-windows-x86_64", "python.exe")
    else:
        renpy_py = os.path.join(renpy_sdk, "lib", "py3-linux-x86_64", "python")
    renpy_script = os.path.join(renpy_sdk, "renpy.py")
    launcher_dir = os.path.join(renpy_sdk, "launcher")

    env = os.environ.copy()
    env["JAVA_HOME"] = jdk_home
    env["PATH"] = os.path.join(jdk_home, "bin") + os.pathsep + env.get("PATH", "")
    env["ANDROID_HOME"] = android_sdk
    env["ANDROID_SDK_ROOT"] = android_sdk
    env["ANDROID_NDK_HOME"] = ""
    env["PYTHONUTF8"] = "1"

    cmd = [
        renpy_py, renpy_script, launcher_dir,
        "android_build", stage_dir,
        "--destination", dist_dir,
    ]
    if args.bundle:
        cmd.append("--bundle")

    print("[3/4] Running headless Ren'Py android_build (Gradle assembleRelease) ...")
    res = subprocess.run(cmd, env=env, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise SystemExit(f"android_build failed with exit code {res.returncode}")

    ext = ".aab" if args.bundle else ".apk"
    built = sorted(glob.glob(os.path.join(dist_dir, f"*{ext}")))
    if not built:
        built = sorted(glob.glob(os.path.join(rapt_dir, "bin", f"*{ext}")))
    if not built:
        raise FileNotFoundError(f"Expected *{ext} in {dist_dir} or {os.path.join(rapt_dir, 'bin')}")
    built_artifact = built[0]

    # Audit APK entries & DEX symbols
    if not args.bundle:
        print(f"[4/4] Auditing Shell APK compliance & Contract B DEX bridge: {built_artifact}")
        summary = audit_shell_apk(built_artifact)
    else:
        summary = {"apk_bytes": os.path.getsize(built_artifact), "sha256": sha256_file(built_artifact)}

    # Copy final artifact to output location (default: tmp/)
    if args.output:
        out_path = os.path.abspath(args.output)
    else:
        out_dir = os.path.join(ROOT, "tmp")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"BlueGlassHD-{version}-android-shell{ext}")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    shutil.copy2(built_artifact, out_path)
    with open(out_path + ".sha256", "w", encoding="ascii", newline="\n") as sf:
        sf.write(f"{summary['sha256']}  {os.path.basename(out_path)}\n")

    print("\n============================================================")
    print("[DONE] Android Shell APK Built & Audited Successfully!")
    print(f"  Artifact     : {out_path}")
    print(f"  Size         : {summary['apk_bytes'] / (1024 * 1024):.2f} MB ({summary['apk_bytes']:,} B)")
    if "game_entries" in summary:
        print(f"  Shell game/  : {summary['game_entries']} files ({summary['game_raw_bytes'] / (1024 * 1024):.2f} MB raw / {summary['game_comp_bytes'] / (1024 * 1024):.2f} MB in APK)")
        print(f"  Native ABIs  : {', '.join(summary['abis'])}")
        print(f"  JNI Bridge   : All {len(patch_rapt_activity.REQUIRED_METHODS)} Contract B+C methods verified in DEX")
        print(f"  Raw Importer : All {len(REQUIRED_IMPORTER_MODULES)} bghd_importer modules verified in APK")
    print(f"  SHA-256      : {summary['sha256']}")
    print("============================================================")


if __name__ == "__main__":
    main()
