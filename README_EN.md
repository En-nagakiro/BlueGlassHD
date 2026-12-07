# Blue Glass Engine — Tsukihime Classic HD (Unofficial Open-Source BYOA Engine)

[简体中文](README.md) | [English](README_EN.md) · [Releases](https://github.com/En-nagakiro/BlueGlassHD/releases) · [Release Notes](RELEASE_NOTES.md) · [Showcase Video (Bilibili)](https://www.bilibili.com/video/BV1qb14zTECv/) · [Author Bilibili](https://space.bilibili.com/1601243445)

An unofficial open-source Ren'Py 8.6.2 compatibility engine for playing legally owned copies of the original 2000 visual novel *Tsukihime* on modern Windows displays and Android devices.

> **Copyright & BYOA Notice**
> This repository and its release packages contain only original engine code, procedural UI textures, synthesized UI chimes, and open-source fonts. **No copyrighted TYPE-MOON artwork, audio, scripts, or proprietary fonts are included.** You must supply your own legally owned copy of *Tsukihime (2000)* using the built-in BYOA (Bring Your Own Assets) importer.

---

## UI Preview

All screenshots below are captured directly from the un-imported open-source engine and `BYOA_Importer.exe`, containing zero copyrighted original assets. For live in-game gameplay, flowchart, and title screen footage, watch the [Showcase Video (Bilibili)](https://www.bilibili.com/video/BV1qb14zTECv/).

![BYOA Importer Bilingual UI](docs/images/byoa_importer_bilingual.png)

| First-Run BYOA Setup & Asset Verification | Display & Aspect Ratio Settings (4:3 Ambient / 16:9) |
| :---: | :---: |
| ![BYOA Setup Gate](docs/images/byoa_gate_en.png) | ![Display Preferences](docs/images/pref_display_en.png) |

| Open-Source Reading Fonts & Live NVL Preview | Version, Licenses & Manual Update Check |
| :---: | :---: |
| ![Reading & Font Preferences](docs/images/pref_fonts_en.png) | ![About Screen](docs/images/about_en.png) |

---

## Key Features

- **Standalone GUI Importer (`BYOA_Importer.exe`)**: Windows users unzip the release archive, launch `BYOA_Importer.exe`, and pick their local *Tsukihime (2000)* directory — no Python or Ren'Py installation required. Also includes an **Android Pack (`.bghd.zip`)** mode for offline Android import.
- **Multi-Edition Compatibility**: Reads `arc.nsa`, `arc.sar`, or unpacked `image/` folders; decodes plain `0.txt` and XOR-encrypted `nscript.dat` across Shift-JIS / CP932 / GB18030 / Big5 / UTF-8 (JP original, Tsukibako, CN, and EN patch editions); resolves WAV / FLAC / OGG / MP3 soundtrack files automatically.
- **Bilingual UI (Chinese / English)**: Both `BYOA_Importer.exe`, the first-run BYOA gate, and all in-game menus support instant live switching between Chinese and English (auto-detecting OS locale on first launch).
- **1080p NVL Reading & NScripter Transitions**: Launches fullscreen by default (`F` / `Alt+Enter` toggles windowed mode); defaults to uncropped 4:3 artwork with blurred ambient sidebars, with live switching to 4:3 pillarbox or 16:9 widescreen fill; reproduces NScripter multi-slat Venetian shutter and cascading curtain transitions via procedural grayscale masks; displays distinct line-wait and page-break NVL prompts (toggleable in Reading Preferences); bundles open-source Noto Serif, LXGW WenKai, and Noto Sans reading fonts.
- **Android Shell APK & Dual-Mode Import**: Ships a zero-asset Android shell APK (~72 MB, `arm64-v8a` / `armeabi-v7a` / `x86_64`) using Android's Storage Access Framework (SAF, no broad storage permission) with two offline import paths: PC-exported `.bghd.zip` packs (per-file SHA-256 verified) or phone-only direct raw *Tsukihime* `.zip` conversion on device. Includes enlarged touch targets, bottom quick-action bar, swipe gestures, and a dedicated Storage Manager tab with saves isolated from game assets.
- **Rebuilt Companion Systems**: 54-node 5-route chronological Flowchart with direct branch jumping, live 5-heroine affection portrait cards, auto-unlocking 4:3 uncropped CG Gallery, 10-track Sound Test (persists cleanly when returning to the main menu), and an animated post-clear **Eclipse** title screen.
- **Zero Background Network Calls**: Offline by default on startup; network requests occur only when manually clicking **Check Updates** in the About screen or importer footer.

---

## Windows Player Quick Start (Recommended)

Download and extract `BlueGlassHD-2.2.1-win-BYOA.zip` (with `.sha256` checksum) from [Latest Release](https://github.com/En-nagakiro/BlueGlassHD/releases/latest):

```text
BlueGlassHD-2.2.1-win/
├── BlueGlassHD.exe          # Game executable
├── BYOA_Importer.exe        # Bilingual GUI importer & Android pack exporter
├── game/                    # Open-source engine, procedural transition masks & OFL/IPA fonts
├── lib/ & renpy/            # Ren'Py 8.6.2 runtime
├── LICENSE
├── THIRD_PARTY_LICENSES.md
└── README_使用说明.txt
```

1. Launch `BYOA_Importer.exe`. Because this open-source utility is not signed with a paid EV certificate, Windows SmartScreen may show a prompt — choose *More info → Run anyway*.
   > **Build Transparency**: Full source code for the importer ([byoa_gui.py](scripts/byoa_gui.py), [byoa_import.py](scripts/byoa_import.py)) and PyInstaller build script ([build_importer_exe.py](scripts/build_importer_exe.py)) are in this repository. If you prefer not to run prebuilt `.exe` binaries, you can audit the code or import directly from source using `import_assets.ps1`.
2. Click **Browse** and select your local *Tsukihime (2000)* folder; confirm the archive, script, and BGM checks pass.
3. Click **Start Import** at the bottom right (~10 seconds in CPU Fast Mode; optional 4× Vulkan AI upscaling if `realesrgan-ncnn-vulkan` is installed).
4. Click **Launch Game** (or run `BlueGlassHD.exe`).

### Optional: Enable 4× AI Upscaling (Vulkan GPU)

The release archive omits the upscaler binary to stay compact and work out of the box on systems without Vulkan GPUs. To enable 4× AI upscaling (`realesrgan-x4plus-anime`):

1. Download `realesrgan-ncnn-vulkan-20220424-windows.zip` from the official [xinntao/Real-ESRGAN v0.2.5.0](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) release.
2. Extract `realesrgan-ncnn-vulkan.exe` and its `models/` folder into `tools/realesrgan/` next to `BYOA_Importer.exe`:
   ```text
   BlueGlassHD-2.2.1-win/
   ├── BYOA_Importer.exe
   └── tools/
       └── realesrgan/
           ├── realesrgan-ncnn-vulkan.exe
           └── models/
   ```
3. Relaunch `BYOA_Importer.exe` to unlock the **AI 4× Upscale** option (or place `realesrgan-ncnn-vulkan` on your system `PATH`).

---

## Android Shell APK & Import Guide

The Android build follows the same zero-asset BYOA model: the APK contains only the Ren'Py 8.6.2 runtime and open-source UI. Download and install `BlueGlassHD-2.2.1-android-shell.apk` (Android 6.0+, universal `arm64-v8a` / `armeabi-v7a` / `x86_64`, `.sha256` provided) from [Latest Release](https://github.com/En-nagakiro/BlueGlassHD/releases/latest), then import your legally owned *Tsukihime (2000)* copy offline using **either** method:

### Mode 1: PC-Exported `.bghd.zip` Pack (Recommended — Compact Size, 2× HD & Optional Fonts)

1. Launch `BYOA_Importer.exe` from the Windows release folder and switch the top mode selector to **Android Pack**.
2. Select your local *Tsukihime (2000)* folder and output path, then pick a quality tier:
   - **1× Standard (~60 MB)**: native-resolution WebP images + OGG Vorbis audio; fastest export.
   - **2× HD (~90–110 MB)**: 2× WebP images + OGG Vorbis audio (uses Real-ESRGAN 4×→2× downscaling when installed locally).
   - **Optional Extra Fonts**: the shell APK includes Noto Serif SC, LXGW Neo XiHei, and Lora by default; check LXGW WenKai or Noto Sans SC before exporting if you want them bundled in the pack.
3. Copy the single `.bghd.zip` file to local device `Download` storage, open *Tsukihime Classic HD* on Android, tap **Select .bghd.zip or Raw .zip**, and pick the file in Android's system file picker (SAF — no broad storage permission required). Validation, SHA-256 verification, and atomic swap finish in ~2–4 seconds.

### Mode 2: Phone-Only Direct Raw *Tsukihime* `.zip` Import (No PC Required)

1. Place a standard unencrypted `.zip` of your *Tsukihime (2000)* folder in local device `Download` storage (must contain `arc.nsa` / `arc.sar` or loose `image/`, plus `0.txt` / `00.txt` / `nscript.dat`; if you have a loose folder on your phone, compress it into a `.zip` first using your file manager).
2. Open *Tsukihime Classic HD* on Android, tap **Select .bghd.zip or Raw .zip**, and pick the raw `.zip` directly. The app auto-detects the raw copy and converts scripts, images, portraits, full default & Eclipse title art, and RPA assets on device (~30–60 seconds).
3. **Storage Note**: Raw copies with uncompressed WAV music need ~**385 MB** free internal storage before import (~315 MB installed; OGG/MP3 copies take ~65–85 MB). You can re-import a PC `.bghd.zip` later under **Config → Data** to shrink WAV audio to OGG or upgrade to 2× HD.

### Launch & Save Isolation

- Tap **Launch Game** when import finishes. First launch compiles sharded scripts (a few seconds); subsequent launches open directly.
- Saves are stored in `/Android/data/org.blueglass.tsukihimehd/files/saves`, separate from imported game assets in app-private storage. Re-importing a pack, clearing assets under **Config → Data**, or upgrading the APK in place preserves existing saves.

---

## Developer Build & Verification

Requirements: Python 3.10+ (`pillow`, `numpy`, `soundfile`) and Ren'Py 8.6.2 SDK (via `RENPY_SDK` env var or under `tools/renpy_sdk/renpy-8.6.2-sdk/`). Building the Android APK additionally requires Ren'Py 8.6.2 RAPT, JDK 21, and Android SDK (Platform 36 / Build-Tools 36.0.0).

```powershell
# 1. Import assets from your local copy into Tsukihime_HD/
pwsh -File import_assets.ps1 -Source "C:\Games\Tsukihime"

# 2. Run all 8 integrity checks (including official Ren'Py 8.6.2 lint)
python scripts/verify_project.py

# 3. Run open-source compliance audit (.gitignore, font licenses, zero local-path leaks)
python scripts/verify_project.py --compliance-audit

# 4. Launch development preview
pwsh -File launch_tsukihime.ps1

# 5. Build standalone BYOA_Importer.exe & flat zero-asset Windows release ZIP
python scripts/build_importer_exe.py
python scripts/build_release_package.py

# 6. Build zero-asset Android Shell APK (patches RAPT SAF bridge & runs compliance/DEX audit)
python scripts/build_android_apk.py --output release/BlueGlassHD-2.2.1-android-shell.apk
```

---

## Licenses

- Engine & importer source code: [MIT License](LICENSE)
- Third-party components & open-source fonts: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) and [game/fonts/LICENSES.txt](Tsukihime_HD/game/fonts/LICENSES.txt)
- *Tsukihime* and all original assets are copyright TYPE-MOON / Notes Co., Ltd. This project is an independent, unofficial open-source compatibility layer and is not affiliated with TYPE-MOON.
