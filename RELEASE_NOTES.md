# Release Notes / 更新日志

## v2.2.1

- **全新「薄雾琉璃」重构版 `BYOA_Importer.exe`**：与游戏内 UI 统一为低饱和薄雾琉璃视觉，采用 Windows 深色原生标题栏、单面精简布局与可折叠日志抽屉，支持桌面端导入与安卓 `.bghd.zip` 导出实时中英切换。
- **全屏 NVL 行末等待与换页双提示符**：阅读正文时清晰区分「行末停顿等待」与「清屏换页」提示符，并在「阅读偏好」中提供实时双行预览与开关；无需重新导入原版资源，完全兼容现有存档。
- **优化安卓端 BYOA 引导界面排版**：精简视觉层级，与游戏内磨砂界面风格保持一致。

**English Summary**
- **Redesigned `BYOA_Importer.exe`**: Rebuilt in the calibrated Frosted Mist theme matching the in-game UI, with a native dark Windows title bar, single-sheet layout, and collapsible log drawer.
- **NVL Line-Wait & Page-Break Indicators**: Added distinct click-to-continue indicators for inline pauses vs. page clears with a live toggle in Reading Preferences; works without re-importing assets and preserves existing saves.
- **Android BYOA Setup Polish**: Streamlined card hierarchy and typography on the Android first-run import screen.

---

## v2.2.0

- **Android 壳包与双模式离线导入**：新增零版权 Android 壳 APK（Ren'Py 8.6.2，支持 `arm64-v8a` / `armeabi-v7a` / `x86_64`），支持系统文件选择器（SAF）免全盘权限导入 PC 端导出的 `.bghd.zip` 轻量包或手机端直接导入原版《月姬》`.zip`，并实现存档与游戏资源分离管理。
- **原作过场动画还原**：以程序化遮罩还原 NScripter 原版百叶窗（shutter）与波浪窗帘（cartain）过场效果。
- **音乐鉴赏室进度条与移动端触控适配**：为音乐鉴赏室加入可拖拽进度条与时长显示；优化手机端底部快捷栏、大触控热区、单指滑屏手势及图谱/画廊布局。

---

## v2.1.0

- **标题画面与图谱重构**：更新星空月下标题视差与通关后动态「月蝕」标题演出；重构 54 节点五线物语分支图谱与五女主好感卡片。
- **多版本原盘与导入修复**：改进明文 `0.txt` 与加密 `nscript.dat` 自动编码识别及原声曲目映射。
