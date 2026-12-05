# -*- coding: utf-8 -*-
"""
Build Flat Zero-Asset Player BYOA Distribution Package (Windows)
================================================================
Produces a flat, ready-to-unzip player release directory & ZIP under release/:
  release/BlueGlassHD-2.2.0-win/
    ├── BlueGlassHD.exe          (Ren'Py 8.6.2 runtime executable, custom Blue Glass Moon icon)
    ├── BYOA_Importer.exe        (Standalone zero-Python GUI importer + Android .bghd.zip exporter)
    ├── game/                    (100% open-source engine + UI + procedural transitions + OFL/IPA fonts)
    ├── lib/ & renpy/
    ├── LICENSE
    ├── THIRD_PARTY_LICENSES.md
    └── README_使用说明.txt
"""

import os
import re
import sys
import glob
import shutil
import zipfile
import hashlib
import argparse
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "Tsukihime_HD")


def find_renpy_sdk():
    """Discover Ren'Py SDK (preferring RENPY_SDK env var, then 8.6.x in A:\\tools or tools/renpy_sdk)."""
    env_sdk = os.environ.get("RENPY_SDK", "").strip()
    if env_sdk and os.path.isfile(os.path.join(env_sdk, "renpy.py")):
        return os.path.abspath(env_sdk)

    def _ver_key(path):
        m = re.search(r"renpy-(\d+)\.(\d+)\.(\d+)-sdk", os.path.basename(path))
        return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)

    search_roots = [os.path.join("A:\\", "tools"), os.path.join(ROOT, "tools", "renpy_sdk")]
    for pat in ("renpy-8.6.*-sdk", "renpy-8.*-sdk"):
        matches = []
        for sr in search_roots:
            if not os.path.isdir(sr):
                continue
            for cand in glob.glob(os.path.join(sr, pat)):
                if os.path.isfile(os.path.join(cand, "renpy.py")):
                    matches.append(os.path.abspath(cand))
        if matches:
            matches.sort(key=_ver_key, reverse=True)
            return matches[0]
    return os.path.join(ROOT, "tools", "renpy_sdk", "renpy-8.6.2-sdk")


RENPY_SDK = find_renpy_sdk()
RENPY_PY = os.path.join(RENPY_SDK, "lib", "py3-windows-x86_64", "python.exe")
RENPY_SCRIPT = os.path.join(RENPY_SDK, "renpy.py")
LAUNCHER_DIR = os.path.join(RENPY_SDK, "launcher")
RELEASE_DIR = os.path.join(ROOT, "release")
IMPORTER_EXE = os.path.join(ROOT, "BYOA_Importer.exe")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_zero_copyright_leaks(pkg_root):
    """Hard assertion: zero copyrighted original, derived, or bytecode-cached assets inside player release."""
    forbidden_rel = [
        "game/images",
        "game/story",
        "game/saves",
        "game/gui/portraits",
        "game/gui/main_menu.webp",
        "game/gui/title_eclipse_moon.png",
        "game/gui/title_eclipse_kanji.png",
        "game/core/story_variables.rpy",
        "game/core/story_variables.rpyc",
        "game/core/image_definitions.rpy",
        "game/core/image_definitions.rpyc",
        "game/core/byoa_meta.rpy",
        "game/core/byoa_meta.rpyc",
        "game/byoa_manifest.json",
        "game/byoa_assets.rpa",
        "game/images/thumbs",
    ]
    leaks = []
    for rel in forbidden_rel:
        if os.path.exists(os.path.join(pkg_root, rel)):
            leaks.append(rel)
    audio_dir = os.path.join(pkg_root, "game", "audio")
    if os.path.isdir(audio_dir):
        for fn in os.listdir(audio_dir):
            if not fn.lower().startswith("ui_"):
                leaks.append(f"game/audio/{fn}")
    # Only Ren'Py's harmless 107B build_info.json may appear in game/cache/; zero .rpyb or other cache files!
    cache_dir = os.path.join(pkg_root, "game", "cache")
    if os.path.isdir(cache_dir):
        for r_dir, _, fnames in os.walk(cache_dir):
            for fn in fnames:
                rel_c = os.path.relpath(os.path.join(r_dir, fn), pkg_root).replace("\\", "/")
                if rel_c != "game/cache/build_info.json":
                    leaks.append(rel_c)
    for r_dir, dnames, fnames in os.walk(os.path.join(pkg_root, "game")):
        if "__pycache__" in dnames:
            leaks.append(os.path.relpath(os.path.join(r_dir, "__pycache__"), pkg_root).replace("\\", "/"))
        for fn in fnames:
            if fn.lower().endswith(".pyc"):
                leaks.append(os.path.relpath(os.path.join(r_dir, fn), pkg_root).replace("\\", "/"))
    for r_dir, _, fnames in os.walk(pkg_root):
        for fn in fnames:
            if fn.lower().endswith(".rpyb"):
                leaks.append(os.path.relpath(os.path.join(r_dir, fn), pkg_root).replace("\\", "/"))
    if leaks:
        raise RuntimeError(f"BYOA COMPLIANCE FAILURE - copyrighted/derived/bytecode files leaked into release: {leaks}")
    print("[OK] Release compliance audit passed: ZERO original, derived, or .rpyb bytecode files inside package.")


def main():
    ap = argparse.ArgumentParser(description="Build Flat Zero-Asset Player BYOA Distribution Package (Windows).")
    ap.add_argument(
        "--skip-importer",
        action="store_true",
        help="Reuse existing BYOA_Importer.exe instead of rebuilding it (not recommended for release builds).",
    )
    args = ap.parse_args()

    # 1. Verify open-source repo compliance & version sync (options.rpy / byoa_gui.py / READMEs) first
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "verify_project.py"), "--compliance-audit"], encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(r.returncode)

    # 2. Always rebuild BYOA_Importer.exe by default so release never bundles a stale binary
    if not args.skip_importer or not os.path.isfile(IMPORTER_EXE):
        r2 = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_importer_exe.py")], encoding="utf-8", errors="replace")
        if r2.returncode != 0:
            sys.exit(r2.returncode)

    # 3. Clean only previous Windows BlueGlassHD build outputs inside release/ (preserve Android APKs & unrelated user folders!)
    os.makedirs(RELEASE_DIR, exist_ok=True)
    for entry in os.listdir(RELEASE_DIR):
        if entry.startswith(("BlueGlassHD-", "Tsukihime_HD-")) and "-android-" not in entry and not entry.endswith((".apk", ".apk.sha256", ".aab")):
            full_entry = os.path.join(RELEASE_DIR, entry)
            if os.path.isdir(full_entry):
                shutil.rmtree(full_entry, ignore_errors=True)
            else:
                try:
                    os.remove(full_entry)
                except OSError:
                    pass

    print(f"[1/3] Running official Ren'Py Windows distribution builder ({os.path.basename(RENPY_SDK)})...")
    cmd = [
        RENPY_PY, RENPY_SCRIPT, LAUNCHER_DIR,
        "distribute", PROJ,
        "--destination", RELEASE_DIR,
        "--package", "win",
        "--no-update",
    ]
    res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    if res.stdout:
        print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr)
        sys.exit(res.returncode)

    # Locate generated Ren'Py win zip
    zips = [f for f in os.listdir(RELEASE_DIR) if f.endswith("-win.zip")]
    if not zips:
        raise FileNotFoundError(f"Expected *-win.zip in {RELEASE_DIR}, found: {os.listdir(RELEASE_DIR)}")
    raw_zip = os.path.join(RELEASE_DIR, zips[0])
    pkg_name = zips[0][:-4]  # e.g. BlueGlassHD-2.0.0-win
    pkg_dir = os.path.join(RELEASE_DIR, pkg_name)

    print(f"[2/3] Assembling flat BYOA player folder: {pkg_dir} ...")
    with zipfile.ZipFile(raw_zip, "r") as zf:
        zf.extractall(RELEASE_DIR)
    os.remove(raw_zip)

    # Strip any local __pycache__ / .pyc under game/ (which embed developer machine paths)
    for r_dir, dnames, fnames in os.walk(os.path.join(pkg_dir, "game")):
        if "__pycache__" in dnames:
            shutil.rmtree(os.path.join(r_dir, "__pycache__"), ignore_errors=True)
            dnames.remove("__pycache__")
        for fn in fnames:
            if fn.lower().endswith(".pyc"):
                try:
                    os.remove(os.path.join(r_dir, fn))
                except OSError:
                    pass

    # Drop BYOA_Importer.exe, licenses, and concise Chinese usage guide directly into flat root!
    shutil.copy2(IMPORTER_EXE, os.path.join(pkg_dir, "BYOA_Importer.exe"))
    for doc in ("LICENSE", "THIRD_PARTY_LICENSES.md"):
        shutil.copy2(os.path.join(ROOT, doc), os.path.join(pkg_dir, doc))

    guide_txt = (
        "月姬 Classic HD（Blue Glass Engine v2.2.0 BYOA 发行版 · Ren'Py 8.6.2）使用说明\n"
        "=========================================================================\n\n"
        "本发行包为非官方开源兼容引擎，不包含任何 TYPE-MOON 原版图像、音频或剧本。\n\n"
        "【Windows 端使用步骤（免装 Python / Ren'Py）】\n"
        "1. 准备好本地合法持有的《月姬 (2000)》原版目录（支持日文原盘 / 月箱 / 汉化版 / 英化版）。\n"
        "2. 双击本目录下的 BYOA_Importer.exe（若 Windows 弹出 SmartScreen 提示，点「更多信息 → 仍要运行」）。\n"
        "3. 点击「浏览...」选中原版目录，确认检测通过后点击右下角「开始导入」（极速模式约 10 秒）。\n"
        "4. 导入完成后点击「启动游戏」（或直接双击 BlueGlassHD.exe），默认全屏启动（F / Alt+Enter 可切换窗口）。\n"
        "5. 游戏界面与导入器均支持中文 / English 实时切换。\n\n"
        "【Android 端导入方式】\n"
        "1. 在手机安装同版本的 BlueGlassHD-2.2.0-android-shell.apk。\n"
        "2. 方式一（推荐，PC 导出轻量包）：打开本目录的 BYOA_Importer.exe，切换至「导出安卓数据包（.bghd.zip）」模式，选择原版目录与清晰度（1× 约 60 MB / 2× 约 90–110 MB，含 OGG 音频与可选扩展字库），将生成的 .bghd.zip 拷贝到手机「下载」目录并在应用内选中导入。\n"
        "3. 方式二（无电脑直导原版 ZIP）：直接将原版《月姬》目录打包为无密码 .zip 拷贝到手机「下载」目录并在应用内选中，手机端会自动完成解包与转换（WAV 原声版需预留约 385 MB 内部存储空间）。\n"
        "4. 两种方式的存档均独立保存在 Android/data/.../saves，重新导入或覆盖升级 APK 均不丢档。\n\n"
        "官方发布与反馈（永久免费开源，谨防付费倒卖与过期搬运）：\n"
        "- GitHub 仓库：https://github.com/En-nagakiro/BlueGlassHD\n"
        "- 作者 B 站主页：https://space.bilibili.com/1601243445\n\n"
        "-------------------------------------------------------------------------\n"
        "Tsukihime Classic HD (Blue Glass Engine v2.2.0 BYOA · Ren'Py 8.6.2)\n"
        "-------------------------------------------------------------------------\n\n"
        "Unofficial open-source compatibility engine. Contains NO copyrighted TYPE-MOON art, audio, or scripts.\n\n"
        "[Windows Quick Start (No Python or Ren'Py required)]\n"
        "1. Locate your legally owned Tsukihime (2000) directory (JP / Tsukibako / CN / EN editions supported).\n"
        "2. Run BYOA_Importer.exe in this folder (if SmartScreen appears, click 'More info -> Run anyway').\n"
        "3. Click 'Browse...' to select your Tsukihime folder, then click 'Start Import' (~10s in Fast Mode).\n"
        "4. Click 'Launch Game' (or run BlueGlassHD.exe). Launches fullscreen by default (F / Alt+Enter toggles).\n"
        "5. Both the importer and in-game UI support live Chinese / English switching.\n\n"
        "[Android Import Options]\n"
        "1. Install BlueGlassHD-2.2.0-android-shell.apk on your Android device.\n"
        "2. Mode 1 (Recommended — PC .bghd.zip pack): In BYOA_Importer.exe, switch to 'Export Android Pack (.bghd.zip)', pick your Tsukihime folder and scale tier (1x ~60 MB / 2x ~90-110 MB with OGG audio & optional extra fonts), copy the .bghd.zip to phone Downloads, and select it in the Android app.\n"
        "3. Mode 2 (No-PC raw .zip import): Compress your Tsukihime folder into a standard unencrypted .zip on your phone, place it in Downloads, and pick it directly in the Android app for on-device conversion (~385 MB free space needed for WAV audio editions).\n"
        "4. Saves are stored separately from game assets and preserved across re-imports or APK upgrades.\n\n"
        "Official Links (Free & open-source forever; beware of paid resellers):\n"
        "- GitHub : https://github.com/En-nagakiro/BlueGlassHD\n"
        "- Author : https://space.bilibili.com/1601243445\n\n"
        "Open-source licenses: LICENSE, THIRD_PARTY_LICENSES.md, and game/fonts/LICENSES.txt.\n"
    )
    with open(os.path.join(pkg_dir, "README_使用说明.txt"), "w", encoding="utf-8-sig", newline="\r\n") as gf:
        gf.write(guide_txt)

    # Hard compliance assertion on final unzipped folder!
    verify_zero_copyright_leaks(pkg_dir)

    # Repack clean flat BYOA distribution ZIP (max deflate level=9 to stay comfortably under 100 MB) + SHA-256
    final_zip = os.path.join(RELEASE_DIR, f"{pkg_name}-BYOA.zip")
    print(f"[3/3] Packing distributable archive: {final_zip} ...")
    with zipfile.ZipFile(final_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for r_dir, _, fnames in os.walk(pkg_dir):
            for fn in fnames:
                full = os.path.join(r_dir, fn)
                arc = os.path.relpath(full, RELEASE_DIR)
                zout.write(full, arc)

    digest = sha256_file(final_zip)
    with open(final_zip + ".sha256", "w", encoding="ascii") as sf:
        sf.write(f"{digest}  {os.path.basename(final_zip)}\n")

    zip_mb = os.path.getsize(final_zip) / (1024 * 1024)
    print(f"\n[DONE] Player BYOA Release Ready!")
    print(f"  Flat folder : {pkg_dir}")
    print(f"  Release ZIP : {final_zip} ({zip_mb:.2f} MB)")
    print(f"  SHA-256     : {digest}")


if __name__ == "__main__":
    main()
