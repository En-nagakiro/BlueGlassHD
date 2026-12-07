# Blue Glass Engine — 月姬 Classic HD（非官方开源 BYOA 兼容引擎）

[简体中文](README.md) | [English](README_EN.md) · [Releases 下载](https://github.com/En-nagakiro/BlueGlassHD/releases) · [更新日志](RELEASE_NOTES.md) · [B站实机演示](https://www.bilibili.com/video/BV1qb14zTECv/) · [作者 B站主页](https://space.bilibili.com/1601243445)

基于 Ren'Py 8.6.2 编写的非官方开源兼容引擎，用于在现代 Windows 显示器与 Android 设备上运行用户本地合法持有的 2000 年版《月姬（Tsukihime）》。

> **版权与合规声明**
> 本仓库及发行包仅包含自研引擎代码、程序化 UI 贴图、程序合成界面音效与开源字库，**不包含任何 TYPE-MOON 原版图像、音频、剧本或商业字体**。游玩前须通过内置 BYOA（Bring Your Own Assets）导入工具读取你本地合法持有的原版游戏文件。

---

## 界面预览

以下截图均直接截取自未导入原盘的纯开源引擎与 `BYOA_Importer.exe`，不含任何原作素材。实机剧情、图谱与标题演出可观看 [B站实机演示视频](https://www.bilibili.com/video/BV1qb14zTECv/)。

![BYOA 图形导入器双语界面](docs/images/byoa_importer_bilingual.png)

| 首次运行 BYOA 引导与资源检测 | 4:3 原画柔焦 / 黑边 / 16:9 显示设置 |
| :---: | :---: |
| ![首次运行 BYOA 引导页](docs/images/byoa_gate_zh.png) | ![画面与演出设置页](docs/images/pref_display_zh.png) |

| 三套开源字库与 NVL 实时排版预览 | 版本信息、开源声明与手动检查更新 |
| :---: | :---: |
| ![阅读与字体设置页](docs/images/pref_fonts_zh.png) | ![关于本作页面](docs/images/about_zh.png) |

---

## 主要特性

- **零依赖图形导入器（`BYOA_Importer.exe`）**：Windows 玩家下载解压发行包后，双击同目录下的 `BYOA_Importer.exe` 选中原版目录即可完成解包、剧本转译与标题合成，无需安装 Python 或 Ren'Py；内置「导出安卓包（`.bghd.zip`）」模式供 Android 端离线导入。
- **多版本原盘兼容**：支持 `arc.nsa` / `arc.sar` 及散装 `image/` 目录，支持明文 `0.txt` 与 XOR 加密 `nscript.dat` 自动解码（Shift-JIS / CP932 / GB18030 / Big5 / UTF-8），自动兼容 WAV / FLAC / OGG / MP3 原声音乐。
- **中英双语界面**：导入器、首次运行引导页与游戏内全部菜单均内置「简体中文 / English」实时切换（首次启动自动跟随系统语言）。
- **全高清 NVL 与原作过场还原**：默认全屏启动（`F` / `Alt+Enter` 切换窗口）；默认 4:3 完整无裁切原画 + 两侧柔焦氛围边，支持设置页实时切换 4:3 纯黑边或 16:9 满屏；以程序化遮罩还原 NScripter 原版百叶窗（shutter）与波浪窗帘（cartain）过场；支持行末等待与换页双提示符（可在阅读偏好开关）；内置思源宋体 / 霞鹜文楷 / 思源黑体三套开源正文字体。
- **Android 触屏适配与双模式壳包导入**：提供独立零版权 Android 壳 APK（约 72 MB，支持 `arm64-v8a` / `armeabi-v7a` / `x86_64`），通过系统文件选择器（SAF，无需全盘存储权限）支持两种离线导入方式：PC 端导出的轻量 `.bghd.zip` 数据包（SHA-256 逐项校验）或手机端直接导入原版《月姬》`.zip`（免电脑、机内自动解包转译）；适配移动端大触控热区、底部快捷操作栏、单指滑屏手势与独立存储管理页，存档与游戏资产分离保存。
- **重构附加系统**：54 节点五线物语分支图谱（支持直跳续玩）、五女主磨砂好感卡片、自动收录 4:3 无裁切 CG 画廊、10 曲音乐鉴赏室（返回主菜单不打断播放）与全五线通关后的动态「月蝕」标题画面。
- **克制联网边界**：默认离线运行，启动不产生后台联网请求；仅在「关于本作」或导入器页脚点击「检查更新」时才会访问 GitHub Releases。

---

## Windows 玩家使用方式（推荐）

从 [Releases 最新版](https://github.com/En-nagakiro/BlueGlassHD/releases/latest) 下载 `BlueGlassHD-2.2.1-win-BYOA.zip`（提供 `.sha256` 校验文件）并解压，根目录结构如下：

```text
BlueGlassHD-2.2.1-win/
├── BlueGlassHD.exe          # 游戏主程序
├── BYOA_Importer.exe        # 图形资源导入与安卓数据包导出工具（中/英双语）
├── game/                    # 开源引擎、程序化过场遮罩与 OFL/IPA 字库
├── lib/ & renpy/            # Ren'Py 8.6.2 运行时
├── LICENSE
├── THIRD_PARTY_LICENSES.md
└── README_使用说明.txt
```

1. 双击 `BYOA_Importer.exe`。因独立可运行工具未购买商业代码签名证书，Windows SmartScreen 可能会弹出提示，选择「更多信息 → 仍要运行」即可。
   > **源码透明说明**：导入器全部源码（[byoa_gui.py](scripts/byoa_gui.py)、[byoa_import.py](scripts/byoa_import.py)）与打包脚本（[build_importer_exe.py](scripts/build_importer_exe.py)）均已完整开源；如果你不希望运行预编译 `.exe`，也可以直接审阅源码或使用下方 `import_assets.ps1` 从源码本地导入。
2. 点击「浏览」选中本地原版《月姬 (2000)》目录，确认封包、剧本、原声三项检测通过。
3. 点击右下角「开始导入」（极速模式约 10 秒完成；若本地配有 Vulkan `realesrgan-ncnn-vulkan`，可选 AI 4× 超分模式）。
4. 导入完成后点击「启动游戏」（或直接双击 `BlueGlassHD.exe`）。

### 可选：启用 AI 4× 超分（需支持 Vulkan 的显卡）

为控制发行包体积并保证无独立显卡设备开箱即用，发行包默认未内置超分工具。如需开启 AI 4× 超分（`realesrgan-x4plus-anime`）：

1. 前往官方页面 [xinntao/Real-ESRGAN v0.2.5.0](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) 下载 `realesrgan-ncnn-vulkan-20220424-windows.zip`。
2. 将压缩包内的 `realesrgan-ncnn-vulkan.exe` 与 `models/` 目录放入解压后的 `tools/realesrgan/` 路径（即 `BYOA_Importer.exe` 同级的 `tools\realesrgan\`）：
   ```text
   BlueGlassHD-2.2.1-win/
   ├── BYOA_Importer.exe
   └── tools/
       └── realesrgan/
           ├── realesrgan-ncnn-vulkan.exe
           └── models/
   ```
3. 重新打开 `BYOA_Importer.exe`，画质栏中的「AI 4× 超分」即可勾选使用（也可以将工具目录加入系统 `PATH`）。

---

## Android 版安装与导入说明

Android 版采用零版权 BYOA 架构：APK 仅包含 Ren'Py 8.6.2 引擎与开源 UI。从 [Releases 最新版](https://github.com/En-nagakiro/BlueGlassHD/releases/latest) 下载安装 `BlueGlassHD-2.2.1-android-shell.apk`（Android 6.0+，`arm64-v8a` / `armeabi-v7a` / `x86_64`，附 `.sha256`）后，可通过以下**任一方式**离线导入你合法持有的原版《月姬 (2000)》资产：

### 方式一：PC 导出 `.bghd.zip` 数据包（推荐，体积小、支持 2× 高清与扩展字库）

1. 在电脑打开 Windows 发行包内的 `BYOA_Importer.exe`，将顶部模式切换为「导出安卓包」。
2. 选中本地原版《月姬 (2000)》目录与输出路径，并选择清晰度档位：
   - **1× 标准（约 60 MB）**：原始分辨率 WebP + OGG Vorbis 音频，导出最快。
   - **2× 高清（约 90–110 MB）**：2× WebP + OGG Vorbis 音频（若本地配有 Real-ESRGAN 则自动执行 4×→2× 降采样）。
   - **可选扩展字库**：壳 APK 默认内置思源宋体、霞鹜新晰黑与 Lora；如需在手机使用「霞鹜文楷」或「思源黑体」，可在导出前勾选一并打入 `.bghd.zip`。
3. 将单个 `.bghd.zip` 拷贝至手机本地「下载 / Download」目录，在手机端应用点击「选择 .bghd.zip 或原版 .zip」，于系统文件选择器（SAF，无需全盘存储权限）中选中该文件即可完成 SHA-256 校验并原子导入（约 2–4 秒）。

### 方式二：无电脑手机直导原版 `.zip`（免 PC）

1. 将你持有的原版《月姬 (2000)》压缩为标准无密码 `.zip` 文件并放在手机本地「下载 / Download」目录（压缩包内须包含 `arc.nsa` / `arc.sar` 或散装 `image/`，以及 `0.txt` / `00.txt` / `nscript.dat`；若当前为散装文件夹，请先在手机文件管理器中将其打包为 `.zip`）。
2. 打开手机端应用点击「选择 .bghd.zip 或原版 .zip」，在系统文件选择器中直接选中该原版 `.zip`，应用会自动识别并在手机本地完成解包、剧本分片转译、图像/肖像/完整默认与「月蝕」标题素材合成及 RPA 打包（约 30–60 秒）。
3. **空间提示**：若原版压缩包内含未压缩 WAV 原声音乐，导入前手机内部存储需预留约 **385 MB** 可用空间（安装后占用约 315 MB；若为 OGG/MP3 原声版则约 65–85 MB）。日后随时可在「系统设置 → 数据管理」中导入 PC 端 `.bghd.zip` 以缩减音频体积或升级 2× 画质。

### 启动与存档隔离

- 导入完成后点击「立即启动游戏」。首次启动会编译分片剧本（耗时数秒），之后直接进入主菜单。
- 存档保存在 `/Android/data/org.blueglass.tsukihimehd/files/saves`，与应用内部的游戏资产目录互相隔离；重新导入数据包、在「系统设置 → 数据管理」清空已导入资产或覆盖升级新版 APK 均会保留现有存档。

---

## 开发者构建与校验

环境要求：Python 3.10+（`pillow`、`numpy`、`soundfile`）与 Ren'Py 8.6.2 SDK（设置环境变量 `RENPY_SDK`，或置于 `tools/renpy_sdk/renpy-8.6.2-sdk/`）；构建 Android APK 另需 Ren'Py 8.6.2 RAPT、JDK 21 与 Android SDK（Platform 36 / Build-Tools 36.0.0）。

```powershell
# 1. 从本地原版目录导入资产至开发目录 Tsukihime_HD/
pwsh -File import_assets.ps1 -Source "C:\Games\Tsukihime"

# 2. 运行 8 项完整性检查（含 Ren'Py 8.6.2 官方 lint）
python scripts/verify_project.py

# 3. 开源合规审计（验证 .gitignore、字库许可、零本机路径泄漏）
python scripts/verify_project.py --compliance-audit

# 4. 启动开发预览
pwsh -File launch_tsukihime.ps1

# 5. 构建独立 BYOA_Importer.exe 与扁平零版权 Windows 玩家发行包
python scripts/build_importer_exe.py
python scripts/build_release_package.py

# 6. 构建零版权 Android 壳 APK（自动注入 SAF 桥接并执行合规与 DEX 审计）
python scripts/build_android_apk.py --output release/BlueGlassHD-2.2.1-android-shell.apk
```

---

## 开源许可

- 引擎与工具源码：[MIT License](LICENSE)
- 第三方依赖与开源字库声明：[THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) 与 [game/fonts/LICENSES.txt](Tsukihime_HD/game/fonts/LICENSES.txt)
- 《月姬（Tsukihime）》原作版权归 TYPE-MOON / Notes Co., Ltd. 所有，本项目为非官方粉丝开源兼容层，与版权方无关联。
