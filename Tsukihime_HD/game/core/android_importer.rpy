## ==============================================================================
## core/android_importer.rpy - Android SAF Bridge & Hybrid BYOA Pack/Raw-ZIP Importer
## Implements Contract A (strictly whitelisted .bghd.zip + SHA-256 verify),
## Contract B (PythonSDLActivity pyjnius SAF bridge), and Contract C (on-device
## raw Tsukihime .zip conversion via shared bghd_importer + Java image/SPB bridge).
## Desktop-safe: all JNI calls are lazily guarded behind renpy.android.
## ==============================================================================

init -2 python in _bghd_rt:
    # Mark substore constant so Ren'Py RollbackLog/StoreDict NEVER tracks, snapshots,
    # or pickles pyjnius JavaClass proxies, threading locks/events, or importer state on Save/QuickSave.
    _constant = True

    import builtins as _builtins
    import hashlib as hashlib_mod
    import importlib as importlib_mod
    import json as json_mod
    import os as os_mod
    import re as re_mod
    import shutil as shutil_mod
    import stat as stat_mod
    import sys as sys_mod
    import threading as threading_mod
    import zipfile as zipfile_mod

    # Always use real CPython builtins rather than Ren'Py minstore Revertable* shadows:
    # 1) isinstance(json.loads(...), RevertableDict) is False at runtime in Ren'Py!
    # 2) Background worker threads must never allocate/mutate Revertable* (touches renpy.game.log.mutated).
    DICT = _builtins.dict
    LIST = _builtins.list
    SET = _builtins.set
    SORTED = _builtins.sorted

    jni_activity = None
    jni_checked = False
    lock = threading_mod.Lock()
    cancel_event = threading_mod.Event()
    state = DICT(
        state="idle",        # "idle" | "picking" | "validating" | "importing" | "done" | "error"
        stage_zh="",
        stage_en="",
        current_file="",
        files_done=0,
        files_total=0,
        bytes_done=0,
        bytes_total=0,
        progress=0.0,
        picked_name="",
        picked_size=-1,
        error_code="",
        error_zh="",
        error_en="",
        error_detail="",
        summary=None,
        dirty=False,
    )

    REQUIRED_IMAGE_BRIDGE_METHODS = (
        "bghdConvertImageToWebp",
        "bghdSplitNscripterAlphaToWebp",
        "bghdMakePortraitPng",
        "bghdMakeSimpleTitleWebp",
    )

    class AndroidImageBackend(object):
        """Contract C Java android.graphics.* image/SPB helper wrapper on PythonSDLActivity."""

        def __init__(self, activity):
            self._act = activity

        def convert_to_webp(self, in_path, out_path, max_w, max_h, quality, lossless):
            return int(
                self._act.bghdConvertImageToWebp(
                    str(in_path),
                    str(out_path),
                    int(max_w),
                    int(max_h),
                    int(quality),
                    bool(lossless),
                )
            )

        def split_alpha_to_webp(self, in_path, out_path, quality, lossless):
            return int(
                self._act.bghdSplitNscripterAlphaToWebp(
                    str(in_path),
                    str(out_path),
                    int(quality),
                    bool(lossless),
                )
            )

        def make_portrait_png(self, in_path, out_path, tw, th, height_zoom):
            return int(
                self._act.bghdMakePortraitPng(
                    str(in_path),
                    str(out_path),
                    int(tw),
                    int(th),
                    float(height_zoom),
                )
            )

        def make_simple_title_webp(self, in_path, out_path, quality):
            return int(
                self._act.bghdMakeSimpleTitleWebp(
                    str(in_path),
                    str(out_path),
                    int(quality),
                )
            )

        def make_title_art_set(self, in_path, out_main_webp, out_eclipse_moon_png, out_eclipse_kanji_png, quality):
            if hasattr(self._act, "bghdMakeTitleArtSet"):
                return int(
                    self._act.bghdMakeTitleArtSet(
                        str(in_path),
                        str(out_main_webp or ""),
                        str(out_eclipse_moon_png or ""),
                        str(out_eclipse_kanji_png or ""),
                        int(quality),
                    )
                )
            return self.make_simple_title_webp(in_path, out_main_webp, quality)

        def decompress_spb(self, in_path, out_path):
            if not hasattr(self._act, "bghdDecompressSpb"):
                return -1
            return int(self._act.bghdDecompressSpb(str(in_path), str(out_path)))

    def load_raw_importer(gamedir=""):
        """Dynamically load shared pure-stdlib bghd_importer.raw_importer (APK or desktop)."""
        try:
            return importlib_mod.import_module("bghd_importer.raw_importer")
        except ImportError:
            if gamedir:
                pkg_dir = os_mod.path.join(gamedir, "python-packages")
                if os_mod.path.isdir(pkg_dir) and pkg_dir not in sys_mod.path:
                    sys_mod.path.insert(0, pkg_dir)
                    return importlib_mod.import_module("bghd_importer.raw_importer")
            raise

init -2 python:
    def bghd_escape_tags(text_val):
        """Escape Ren'Py text tags ('{') for dynamic UI strings paired with `substitute False`."""
        return str(text_val or "").replace("{", "{{")

    BGHD_PACK_FORMAT = "blueglass-mobile-pack"
    BGHD_PACK_SCHEMA_VERSION = 1
    # Compatible engine version ceiling for Contract A packs (min_engine_version <= max(config.version, this))
    BGHD_IMPORTER_COMPAT_VERSION = "2.2.0"
    BGHD_MIN_HEADROOM_BYTES = 64 * 1024 * 1024   # 64 MB safety headroom for .rpyc compile + cache
    BGHD_MAX_MANIFEST_BYTES = 4 * 1024 * 1024    # 4 MB cap on byoa_manifest.json
    BGHD_COPY_CHUNK_BYTES = 256 * 1024           # 256 KB streaming buffer

    _BGHD_ALLOWED_EXACT = frozenset((
        "byoa_manifest.json",
        "byoa_assets.rpa",
        "core/story_variables.rpy",
        "core/image_definitions.rpy",
        "core/byoa_meta.rpy",
    ))
    _BGHD_REQUIRED_PAYLOAD = frozenset((
        "byoa_assets.rpa",
        "core/story_variables.rpy",
        "core/image_definitions.rpy",
        "core/byoa_meta.rpy",
    ))
    _BGHD_STORY_SHARD_RE = _bghd_rt.re_mod.compile(r"^story/story_[a-z0-9_]+\.rpy$")
    _BGHD_SHA256_RE = _bghd_rt.re_mod.compile(r"^[0-9a-f]{64}$")

    def _bghd_get_activity():
        """Lazily resolve org.renpy.android.PythonSDLActivity on Android; returns None on desktop."""
        if not renpy.android:
            return None
        if _bghd_rt.jni_checked:
            return _bghd_rt.jni_activity
        _bghd_rt.jni_checked = True
        try:
            from jnius import autoclass
            _bghd_rt.jni_activity = autoclass("org.renpy.android.PythonSDLActivity")
        except Exception:
            _bghd_rt.jni_activity = None
        return _bghd_rt.jni_activity

    def bghd_bridge_available():
        act = _bghd_get_activity()
        return act is not None and hasattr(act, "bghdOpenPackPicker")

    def bghd_image_bridge_available(act=None):
        """Return True if Contract C Java image conversion helpers exist on PythonSDLActivity."""
        target_act = act if act is not None else _bghd_get_activity()
        if target_act is None:
            return False
        return all(hasattr(target_act, m) for m in _bghd_rt.REQUIRED_IMAGE_BRIDGE_METHODS)

    def bghd_get_android_private_dir():
        """Return Android app-private files dir ($ANDROID_PRIVATE), or fallback parent of gamedir."""
        priv = _bghd_rt.os_mod.environ.get("ANDROID_PRIVATE", "").strip()
        if priv:
            return priv
        if renpy.android and getattr(config, "gamedir", None):
            return _bghd_rt.os_mod.path.dirname(_bghd_rt.os_mod.path.abspath(config.gamedir))
        return ""

    def bghd_get_android_game_dir(private_dir=None):
        priv = private_dir if private_dir is not None else bghd_get_android_private_dir()
        return _bghd_rt.os_mod.path.join(priv, "game") if priv else ""

    def bghd_get_available_storage_bytes(private_dir=None):
        """Query free internal storage bytes via Contract B StatFs bridge, with shutil fallback."""
        if private_dir is None:
            act = _bghd_get_activity()
            if act is not None and hasattr(act, "bghdGetAvailableStorageBytes"):
                try:
                    val = int(act.bghdGetAvailableStorageBytes())
                    if val >= 0:
                        return val
                except Exception:
                    pass
        target = private_dir or bghd_get_android_private_dir() or getattr(config, "gamedir", ".")
        try:
            if target and not _bghd_rt.os_mod.path.exists(target):
                target = _bghd_rt.os_mod.path.dirname(target) or "."
            return int(_bghd_rt.shutil_mod.disk_usage(target).free)
        except Exception:
            return -1

    def bghd_format_bytes(num_bytes):
        try:
            b = float(num_bytes)
        except Exception:
            return "—"
        if b < 0:
            return "—"
        if b >= 1024.0 * 1024.0 * 1024.0:
            return f"{b / (1024.0 * 1024.0 * 1024.0):.2f} GB"
        if b >= 1024.0 * 1024.0:
            return f"{b / (1024.0 * 1024.0):.1f} MB"
        if b >= 1024.0:
            return f"{b / 1024.0:.0f} KB"
        return f"{int(b)} B"

    def _bghd_semver_tuple(ver_str):
        nums = _bghd_rt.LIST(int(x) for x in _bghd_rt.re_mod.findall(r"\d+", str(ver_str or "")))
        while len(nums) < 3:
            nums.append(0)
        return tuple(nums[:3])

    def bghd_is_allowed_pack_path(relpath):
        """Strict Contract A path whitelist: rejects traversal, backslashes, leading slashes, unknown paths."""
        if not isinstance(relpath, str) or not relpath:
            return False
        if "\x00" in relpath or "\\" in relpath or relpath.startswith("/") or relpath.endswith("/"):
            return False
        parts = relpath.split("/")
        if any(p in ("", ".", "..") for p in parts):
            return False
        if relpath in _BGHD_ALLOWED_EXACT:
            return True
        if _BGHD_STORY_SHARD_RE.match(relpath):
            return True
        return False

    def _bghd_is_symlink_or_special(zip_info):
        mode = (zip_info.external_attr >> 16) & 0o170000
        if mode == 0:
            return False
        if _bghd_rt.stat_mod.S_ISLNK(mode):
            return True
        if not (_bghd_rt.stat_mod.S_ISREG(mode) or _bghd_rt.stat_mod.S_ISDIR(mode)):
            return True
        return False

    class _BghdImportError(Exception):
        def __init__(self, code, zh, en, detail=""):
            super(_BghdImportError, self).__init__(en)
            self.code = code
            self.zh = zh
            self.en = en
            self.detail = detail

    class _BghdCancelled(Exception):
        pass

    def _bghd_set_state(**kwargs):
        with _bghd_rt.lock:
            _bghd_rt.state.update(kwargs)
            _bghd_rt.state["dirty"] = True

    def bghd_importer_snapshot():
        with _bghd_rt.lock:
            snap = _bghd_rt.DICT(_bghd_rt.state)
            if snap.get("summary") is not None:
                snap["summary"] = _bghd_rt.DICT(snap["summary"])
            return snap

    def bghd_importer_reset():
        _bghd_rt.cancel_event.clear()
        act = _bghd_get_activity()
        if act is not None and hasattr(act, "bghdClearPickerState"):
            try:
                act.bghdClearPickerState()
            except Exception:
                pass
        _bghd_set_state(
            state="idle",
            stage_zh="",
            stage_en="",
            current_file="",
            files_done=0,
            files_total=0,
            bytes_done=0,
            bytes_total=0,
            progress=0.0,
            picked_name="",
            picked_size=-1,
            error_code="",
            error_zh="",
            error_en="",
            error_detail="",
            summary=None,
        )

    def _bghd_cleanup_dir(path):
        if path and _bghd_rt.os_mod.path.isdir(path):
            try:
                _bghd_rt.shutil_mod.rmtree(path, ignore_errors=True)
            except Exception:
                pass

    def _bghd_remove_stale_byoa_files(game_dir):
        """Remove prior BYOA assets/scripts/cache inside game_dir; NEVER touches saves/ or persistent."""
        if not game_dir or not _bghd_rt.os_mod.path.isdir(game_dir):
            return

        # 1. Root BYOA pack artifacts
        for rel in ("byoa_assets.rpa", "byoa_manifest.json"):
            p = _bghd_rt.os_mod.path.join(game_dir, rel)
            if _bghd_rt.os_mod.path.isfile(p):
                try:
                    _bghd_rt.os_mod.remove(p)
                except OSError:
                    pass

        # 2. Core auto-generated BYOA scripts & their .rpyc/.rpymc
        core_dir = _bghd_rt.os_mod.path.join(game_dir, "core")
        if _bghd_rt.os_mod.path.isdir(core_dir):
            for base in ("story_variables", "image_definitions", "byoa_meta"):
                for ext in (".rpy", ".rpyc", ".rpymc"):
                    p = _bghd_rt.os_mod.path.join(core_dir, base + ext)
                    if _bghd_rt.os_mod.path.isfile(p):
                        try:
                            _bghd_rt.os_mod.remove(p)
                        except OSError:
                            pass

        # 3. Sharded story scripts & compiled .rpyc/.rpymc
        story_dir = _bghd_rt.os_mod.path.join(game_dir, "story")
        if _bghd_rt.os_mod.path.isdir(story_dir):
            for fn in _bghd_rt.LIST(_bghd_rt.os_mod.listdir(story_dir)):
                if fn.lower().endswith((".rpy", ".rpyc", ".rpymc")):
                    p = _bghd_rt.os_mod.path.join(story_dir, fn)
                    if _bghd_rt.os_mod.path.isfile(p):
                        try:
                            _bghd_rt.os_mod.remove(p)
                        except OSError:
                            pass

        # 4. Stale bytecode cache (must be wiped so Ren'Py rebuilds script/label index cleanly)
        cache_dir = _bghd_rt.os_mod.path.join(game_dir, "cache")
        if _bghd_rt.os_mod.path.isdir(cache_dir):
            for fn in _bghd_rt.LIST(_bghd_rt.os_mod.listdir(cache_dir)):
                if fn.lower().endswith(".rpyb"):
                    p = _bghd_rt.os_mod.path.join(cache_dir, fn)
                    if _bghd_rt.os_mod.path.isfile(p):
                        try:
                            _bghd_rt.os_mod.remove(p)
                        except OSError:
                            pass

    def _bghd_install_raw_zip(
        zf,
        target_private_dir,
        staging_dir,
        game_dir,
        cancel_event=None,
        progress_cb=None,
        free_bytes_override=None,
        image_backend=None,
        picked_name="",
    ):
        """
        Contract C on-device raw Tsukihime .zip converter & atomic installer.
        Uses shared pure-stdlib bghd_importer.raw_importer + Android Java image bridge.
        """
        def _check_cancel():
            if cancel_event is not None and cancel_event.is_set():
                raise _BghdCancelled()

        def _report(**kw):
            if progress_cb is not None:
                progress_cb(**kw)

        _check_cancel()
        try:
            raw_imp = _bghd_rt.load_raw_importer(getattr(config, "gamedir", ""))
        except Exception as exc:
            raise _BghdImportError(
                "raw_importer_missing",
                "当前安装包缺少手机直导模块 bghd_importer",
                "On-device raw ZIP importer module (bghd_importer) is unavailable",
                f"{type(exc).__name__}: {exc}",
            )

        _report(
            state="validating",
            stage_zh="未发现 PC 清单，正在识别原版月姬 ZIP 结构…",
            stage_en="No PC manifest — scanning raw Tsukihime ZIP...",
            current_file=picked_name or "",
            files_done=0,
            files_total=0,
            bytes_done=0,
            bytes_total=0,
            progress=0.02,
        )

        try:
            raw_info = raw_imp.inspect_raw_zip(zf)
        except raw_imp.RawZipError as err:
            if err.code == "cancelled":
                raise _BghdCancelled()
            raise _BghdImportError(err.code, err.zh, err.en, err.detail)

        _check_cancel()
        free_bytes = (
            free_bytes_override
            if free_bytes_override is not None
            else bghd_get_available_storage_bytes(target_private_dir if not renpy.android else None)
        )
        req_bytes = int(raw_info.get("required_free_bytes") or 0)
        if free_bytes >= 0 and req_bytes > 0 and free_bytes < req_bytes:
            raise _BghdImportError(
                "low_storage",
                f"手机内部存储空间不足（原版直导约需 {bghd_format_bytes(req_bytes)}，当前仅剩 {bghd_format_bytes(free_bytes)}）",
                f"Insufficient internal storage (raw import needs ~{bghd_format_bytes(req_bytes)}, available {bghd_format_bytes(free_bytes)})",
                f"required={req_bytes}, free={free_bytes}, audio={raw_info.get('audio_format_est', 'unknown')}",
            )

        backend = image_backend
        if backend is None:
            act = _bghd_get_activity()
            if not bghd_image_bridge_available(act):
                raise _BghdImportError(
                    "image_bridge_missing",
                    "当前安装包未启用手机端图像转码桥接（请升级至 v2.2.0+ 安卓壳或改用 PC 导出包 .bghd.zip）",
                    "On-device Android image conversion bridge is unavailable in this build (upgrade to v2.2.0+ APK or use a PC .bghd.zip)",
                    "Missing Contract C PythonSDLActivity image helpers.",
                )
            backend = _bghd_rt.AndroidImageBackend(act)

        try:
            res = raw_imp.import_raw_zip(
                zf,
                staging_dir,
                backend,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
                picked_name=picked_name,
                free_bytes=free_bytes,
            )
        except raw_imp.RawZipError as err:
            if err.code == "cancelled":
                raise _BghdCancelled()
            raise _BghdImportError(err.code, err.zh, err.en, err.detail)

        _check_cancel()
        payload_files = _bghd_rt.LIST(res.get("payload_files") or ())
        if not payload_files:
            raise _BghdImportError(
                "incomplete_pack",
                "本地转换产物为空，导入中止",
                "Raw-ZIP conversion produced no payload files",
                "",
            )
        for relpath in payload_files:
            if relpath == "byoa_manifest.json" or not bghd_is_allowed_pack_path(relpath):
                raise _BghdImportError(
                    "whitelist_rejected",
                    "本地转换产物包含白名单之外的路径",
                    "Staged raw-ZIP output contains a disallowed path",
                    f"Path: {relpath}",
                )

        _report(
            state="importing",
            stage_zh="转换完成，正在原子切换游戏目录…",
            stage_en="Conversion complete! Finalizing installation...",
            current_file="byoa_manifest.json",
            files_done=0,
            files_total=0,
            bytes_done=0,
            bytes_total=0,
            progress=0.96,
        )

        _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.join(game_dir, "core"), exist_ok=True)
        _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.join(game_dir, "story"), exist_ok=True)
        _bghd_remove_stale_byoa_files(game_dir)

        for relpath in tuple(payload_files) + ("byoa_manifest.json",):
            src_p = _bghd_rt.os_mod.path.join(staging_dir, *relpath.split("/"))
            dst_p = _bghd_rt.os_mod.path.join(game_dir, *relpath.split("/"))
            _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.dirname(dst_p), exist_ok=True)
            _bghd_rt.os_mod.replace(src_p, dst_p)

        _bghd_cleanup_dir(staging_dir)

        raw_summ = res.get("summary") if isinstance(res.get("summary"), _bghd_rt.DICT) else _bghd_rt.DICT()
        raw_counts = raw_summ.get("counts") if isinstance(raw_summ.get("counts"), _bghd_rt.DICT) else _bghd_rt.DICT()
        opt_fonts = raw_summ.get("optional_fonts") if isinstance(raw_summ.get("optional_fonts"), _bghd_rt.LIST) else _bghd_rt.LIST()
        total_bytes = int(res.get("total_bytes") or raw_summ.get("total_bytes") or 0)
        summary = _bghd_rt.DICT(
            source_mode="raw_zip",
            scale_tier=str(raw_summ.get("scale_tier") or "1x"),
            audio_format=str(raw_summ.get("audio_format") or "none"),
            source_lang=str(raw_summ.get("source_lang") or "unknown"),
            optional_fonts=_bghd_rt.LIST(opt_fonts),
            has_thumbnails=bool(raw_summ.get("has_thumbnails", False)),
            counts=_bghd_rt.DICT(raw_counts),
            story_shards=int(raw_summ.get("story_shards") or raw_counts.get("story_shards") or 0),
            total_bytes=total_bytes,
            created_utc=str(raw_summ.get("created_utc") or ""),
        )

        _report(
            state="done",
            stage_zh="手机本地转换导入完成，随时可以启动游戏",
            stage_en="On-device raw ZIP import complete — ready to launch",
            current_file="",
            files_done=len(payload_files),
            files_total=len(payload_files),
            bytes_done=total_bytes,
            bytes_total=max(1, total_bytes),
            progress=1.0,
            summary=summary,
        )
        return summary

    def bghd_install_pack_from_fileobj(
        fp,
        target_private_dir,
        cancel_event=None,
        progress_cb=None,
        free_bytes_override=None,
        image_backend=None,
        picked_name="",
    ):
        """
        Dual-mode Hybrid Android Importer:
          - Mode A (root byoa_manifest.json present): Contract A strict .bghd.zip + SHA-256 verify
          - Mode B (no root byoa_manifest.json): Contract C on-device raw Tsukihime .zip conversion
        Pure-Python and desktop-unit-testable against any seekable file object.
        """
        def _check_cancel():
            if cancel_event is not None and cancel_event.is_set():
                raise _BghdCancelled()

        def _report(**kw):
            if progress_cb is not None:
                progress_cb(**kw)

        if not target_private_dir:
            raise _BghdImportError(
                "no_target_dir",
                "无法定位应用内部存储目录",
                "Could not locate app-private storage directory",
                "ANDROID_PRIVATE is empty.",
            )

        staging_dir = _bghd_rt.os_mod.path.join(target_private_dir, "byoa_staging")
        game_dir = _bghd_rt.os_mod.path.join(target_private_dir, "game")

        _report(
            state="validating",
            stage_zh="正在识别压缩包格式并校验结构…",
            stage_en="Detecting archive mode and validating structure...",
            current_file=picked_name or "",
            files_done=0,
            files_total=0,
            bytes_done=0,
            bytes_total=0,
            progress=0.02,
        )

        try:
            zf = _bghd_rt.zipfile_mod.ZipFile(fp, "r")
        except (_bghd_rt.zipfile_mod.BadZipFile, OSError, ValueError) as exc:
            raise _BghdImportError(
                "bad_zip",
                "所选文件不是有效的 .bghd.zip 数据包或原版《月姬》.zip 压缩包",
                "Selected file is not a valid .bghd.zip pack or raw Tsukihime .zip archive",
                f"{type(exc).__name__}: {exc}",
            )

        try:
            with zf:
                infos = zf.infolist()
                has_root_manifest = any(info.filename == "byoa_manifest.json" for info in infos)
                if not has_root_manifest:
                    return _bghd_install_raw_zip(
                        zf,
                        target_private_dir,
                        staging_dir,
                        game_dir,
                        cancel_event=cancel_event,
                        progress_cb=progress_cb,
                        free_bytes_override=free_bytes_override,
                        image_backend=image_backend,
                        picked_name=picked_name,
                    )

                file_infos = _bghd_rt.DICT()
                for info in infos:
                    _check_cancel()
                    name = info.filename
                    if _bghd_is_symlink_or_special(info):
                        raise _BghdImportError(
                            "unsafe_entry",
                            "数据包包含不允许的符号链接或特殊文件",
                            "Pack contains disallowed symlink or special file",
                            f"Entry: {name}",
                        )
                    # Skip benign directory entries after rejecting traversal/backslash
                    if name.endswith("/"):
                        if "\\" in name or name.startswith("/") or ".." in name.split("/"):
                            raise _BghdImportError(
                                "unsafe_path",
                                "数据包包含非法目录路径",
                                "Pack contains unsafe directory path",
                                f"Entry: {name}",
                            )
                        continue
                    if not bghd_is_allowed_pack_path(name):
                        raise _BghdImportError(
                            "whitelist_rejected",
                            "数据包包含白名单之外的非法文件",
                            "Pack contains a file outside the Contract A whitelist",
                            f"Disallowed entry: {name}",
                        )
                    if name in file_infos:
                        raise _BghdImportError(
                            "duplicate_entry",
                            "数据包包含重复条目",
                            "Pack contains duplicate archive entries",
                            f"Duplicate: {name}",
                        )
                    file_infos[name] = info

                if "byoa_manifest.json" not in file_infos:
                    raise _BghdImportError(
                        "missing_manifest",
                        "数据包缺少清单文件 byoa_manifest.json",
                        "Pack is missing byoa_manifest.json",
                        "Please export using BYOA_Importer Android Pack mode.",
                    )

                m_info = file_infos["byoa_manifest.json"]
                if m_info.flag_bits & 0x1:
                    raise _BghdImportError(
                        "encrypted_zip",
                        "该 ZIP 压缩包已加密（需要密码），暂不支持直接导入，请先去除密码后重试",
                        "Password-protected ZIP archives are not supported. Re-pack without a password.",
                        "byoa_manifest.json has encryption flag set.",
                    )
                if m_info.file_size > BGHD_MAX_MANIFEST_BYTES:
                    raise _BghdImportError(
                        "manifest_too_large",
                        "清单文件异常过大",
                        "Manifest file exceeds safety limit",
                        f"size={m_info.file_size}",
                    )

                try:
                    raw_manifest = zf.read(m_info)
                    manifest = _bghd_rt.json_mod.loads(raw_manifest.decode("utf-8"))
                except Exception as exc:
                    raise _BghdImportError(
                        "invalid_manifest",
                        "清单文件 JSON 格式损坏",
                        "Manifest JSON is malformed",
                        f"{type(exc).__name__}: {exc}",
                    )

                if not isinstance(manifest, _bghd_rt.DICT):
                    raise _BghdImportError(
                        "invalid_manifest",
                        "清单文件内容无效",
                        "Manifest root must be a JSON object",
                        "",
                    )

                if manifest.get("format") != BGHD_PACK_FORMAT:
                    raise _BghdImportError(
                        "wrong_format",
                        "数据包格式标识不匹配（非 BlueGlass 安卓数据包）",
                        "Unsupported pack format identifier",
                        f"format={manifest.get('format')!r}",
                    )

                if manifest.get("schema_version") != BGHD_PACK_SCHEMA_VERSION:
                    raise _BghdImportError(
                        "wrong_schema",
                        "数据包协议版本不兼容，请更新引擎或重新导出",
                        "Unsupported pack schema_version",
                        f"schema_version={manifest.get('schema_version')!r}",
                    )

                min_eng = str(manifest.get("min_engine_version") or "2.2.0")
                cur_compat = max(
                    _bghd_semver_tuple(getattr(config, "version", "2.2.0")),
                    _bghd_semver_tuple(BGHD_IMPORTER_COMPAT_VERSION),
                )
                if _bghd_semver_tuple(min_eng) > cur_compat:
                    raise _BghdImportError(
                        "engine_too_old",
                        f"当前引擎版本过旧，该数据包需要 v{min_eng} 或更高版本",
                        f"Engine version too old; pack requires v{min_eng}+",
                        f"required={min_eng}",
                    )

                manifest_files = manifest.get("files")
                if not isinstance(manifest_files, _bghd_rt.DICT) or not manifest_files:
                    raise _BghdImportError(
                        "invalid_manifest",
                        "清单文件缺少 files 校验表",
                        "Manifest is missing files checksum table",
                        "",
                    )

                payload_in_zip = _bghd_rt.SORTED(k for k in file_infos.keys() if k != "byoa_manifest.json")
                payload_in_manifest = _bghd_rt.SORTED(manifest_files.keys())

                for mpath in payload_in_manifest:
                    if mpath == "byoa_manifest.json" or not bghd_is_allowed_pack_path(mpath):
                        raise _BghdImportError(
                            "whitelist_rejected",
                            "清单中包含不允许的路径",
                            "Manifest lists a disallowed path",
                            f"Path: {mpath}",
                        )
                    meta = manifest_files.get(mpath)
                    if not isinstance(meta, _bghd_rt.DICT):
                        raise _BghdImportError(
                            "invalid_manifest",
                            "清单校验项格式错误",
                            "Invalid file metadata entry in manifest",
                            f"Path: {mpath}",
                        )
                    sha = str(meta.get("sha256") or "").lower()
                    sz = meta.get("size")
                    if isinstance(sz, bool) or not isinstance(sz, int) or sz < 0 or not _BGHD_SHA256_RE.match(sha):
                        raise _BghdImportError(
                            "invalid_manifest",
                            "清单中的文件大小或 SHA-256 哈希无效",
                            "Invalid file size or SHA-256 in manifest",
                            f"Path: {mpath}",
                        )

                if payload_in_zip != payload_in_manifest:
                    missing_in_zip = _bghd_rt.SORTED(_bghd_rt.SET(payload_in_manifest) - _bghd_rt.SET(payload_in_zip))
                    extra_in_zip = _bghd_rt.SORTED(_bghd_rt.SET(payload_in_zip) - _bghd_rt.SET(payload_in_manifest))
                    raise _BghdImportError(
                        "manifest_mismatch",
                        "数据包文件列表与清单不一致（可能传输中断或被篡改）",
                        "Archive entries do not match manifest file list",
                        f"missing={missing_in_zip[:3]}, extra={extra_in_zip[:3]}",
                    )

                missing_req = _bghd_rt.SORTED(_BGHD_REQUIRED_PAYLOAD - _bghd_rt.SET(payload_in_zip))
                story_shards = _bghd_rt.LIST(p for p in payload_in_zip if _BGHD_STORY_SHARD_RE.match(p))
                if missing_req or not story_shards:
                    raise _BghdImportError(
                        "incomplete_pack",
                        "数据包不完整，缺少核心资源或剧本分片",
                        "Pack is incomplete (missing core assets or story shards)",
                        f"missing={missing_req}, story_shards={len(story_shards)}",
                    )

                # Compute total bytes & check internal storage headroom
                total_bytes = sum(int(manifest_files[p]["size"]) for p in payload_in_zip) + len(raw_manifest)
                declared_total = manifest.get("total_uncompressed_bytes")
                if isinstance(declared_total, int) and declared_total > total_bytes:
                    needed_base = declared_total
                else:
                    needed_base = total_bytes

                free_bytes = (
                    free_bytes_override
                    if free_bytes_override is not None
                    else bghd_get_available_storage_bytes(target_private_dir if not renpy.android else None)
                )
                required_bytes = needed_base + BGHD_MIN_HEADROOM_BYTES
                if free_bytes >= 0 and free_bytes < required_bytes:
                    raise _BghdImportError(
                        "low_storage",
                        f"手机内部存储空间不足（需要约 {bghd_format_bytes(required_bytes)}，当前仅剩 {bghd_format_bytes(free_bytes)}）",
                        f"Insufficient internal storage (need ~{bghd_format_bytes(required_bytes)}, available {bghd_format_bytes(free_bytes)})",
                        f"required={required_bytes}, free={free_bytes}",
                    )

                # Prepare clean staging directory
                _bghd_cleanup_dir(staging_dir)
                _bghd_rt.os_mod.makedirs(staging_dir, exist_ok=True)

                files_total = len(payload_in_zip)
                bytes_done = 0

                _report(
                    state="importing",
                    stage_zh="正在解压并逐项校验 SHA-256…",
                    stage_en="Extracting & verifying SHA-256 checksums...",
                    files_done=0,
                    files_total=files_total,
                    bytes_done=0,
                    bytes_total=max(1, total_bytes),
                    progress=0.04,
                )

                # Stream extract & hash verify every payload file into staging_dir
                for idx, relpath in enumerate(payload_in_zip):
                    _check_cancel()
                    expected_size = int(manifest_files[relpath]["size"])
                    expected_sha = str(manifest_files[relpath]["sha256"]).lower()
                    dst_path = _bghd_rt.os_mod.path.join(staging_dir, *relpath.split("/"))
                    _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.dirname(dst_path), exist_ok=True)

                    _report(
                        current_file=relpath,
                        files_done=idx,
                        files_total=files_total,
                    )

                    hasher = _bghd_rt.hashlib_mod.sha256()
                    written = 0
                    with zf.open(file_infos[relpath], "r") as src_f, open(dst_path, "wb") as out_f:
                        while True:
                            _check_cancel()
                            chunk = src_f.read(BGHD_COPY_CHUNK_BYTES)
                            if not chunk:
                                break
                            out_f.write(chunk)
                            hasher.update(chunk)
                            clen = len(chunk)
                            written += clen
                            bytes_done += clen
                            pct = min(0.94, 0.04 + 0.90 * (float(bytes_done) / float(max(1, total_bytes))))
                            _report(
                                bytes_done=bytes_done,
                                bytes_total=max(1, total_bytes),
                                progress=pct,
                            )

                    actual_sha = hasher.hexdigest().lower()
                    if written != expected_size or actual_sha != expected_sha:
                        raise _BghdImportError(
                            "checksum_failed",
                            f"文件完整性校验失败：{relpath}（文件可能已损坏）",
                            f"SHA-256 verification failed for {relpath}",
                            f"expected_sz={expected_size}, got_sz={written}, expected_sha={expected_sha[:12]}, got_sha={actual_sha[:12]}",
                        )

                    _report(files_done=idx + 1)

                _check_cancel()
                # Write verified byoa_manifest.json into staging
                staged_manifest = _bghd_rt.os_mod.path.join(staging_dir, "byoa_manifest.json")
                with open(staged_manifest, "wb") as mf:
                    mf.write(raw_manifest)
                bytes_done += len(raw_manifest)

                # Atomic swap into $ANDROID_PRIVATE/game/
                _report(
                    stage_zh="校验通过，正在原子切换游戏目录…",
                    stage_en="Verified! Finalizing installation...",
                    current_file="byoa_manifest.json",
                    bytes_done=bytes_done,
                    bytes_total=max(1, total_bytes),
                    progress=0.96,
                )

                _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.join(game_dir, "core"), exist_ok=True)
                _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.join(game_dir, "story"), exist_ok=True)
                _bghd_remove_stale_byoa_files(game_dir)

                for relpath in tuple(payload_in_zip) + ("byoa_manifest.json",):
                    src_p = _bghd_rt.os_mod.path.join(staging_dir, *relpath.split("/"))
                    dst_p = _bghd_rt.os_mod.path.join(game_dir, *relpath.split("/"))
                    _bghd_rt.os_mod.makedirs(_bghd_rt.os_mod.path.dirname(dst_p), exist_ok=True)
                    _bghd_rt.os_mod.replace(src_p, dst_p)

                _bghd_cleanup_dir(staging_dir)

                counts = manifest.get("counts") if isinstance(manifest.get("counts"), _bghd_rt.DICT) else _bghd_rt.DICT()
                opt_fonts = manifest.get("optional_fonts") if isinstance(manifest.get("optional_fonts"), _bghd_rt.LIST) else _bghd_rt.LIST()
                summary = _bghd_rt.DICT(
                    source_mode=str(manifest.get("source_mode") or "pc_pack"),
                    scale_tier=str(manifest.get("scale_tier") or "1x"),
                    audio_format=str(manifest.get("audio_format") or "ogg"),
                    source_lang=str(manifest.get("source_lang") or "unknown"),
                    optional_fonts=_bghd_rt.LIST(opt_fonts),
                    has_thumbnails=bool(manifest.get("has_thumbnails", False)),
                    counts=_bghd_rt.DICT(counts),
                    story_shards=len(story_shards),
                    total_bytes=total_bytes,
                    created_utc=str(manifest.get("created_utc") or ""),
                )

                _report(
                    state="done",
                    stage_zh="导入完成，全部文件 SHA-256 校验通过",
                    stage_en="Import complete — all SHA-256 checksums verified",
                    current_file="",
                    files_done=files_total,
                    files_total=files_total,
                    bytes_done=total_bytes,
                    bytes_total=max(1, total_bytes),
                    progress=1.0,
                    summary=summary,
                )
                return summary

        except _BghdCancelled:
            _bghd_cleanup_dir(staging_dir)
            raise
        except _BghdImportError:
            _bghd_cleanup_dir(staging_dir)
            raise
        except _bghd_rt.zipfile_mod.BadZipFile as exc:
            _bghd_cleanup_dir(staging_dir)
            raise _BghdImportError(
                "bad_zip",
                "ZIP 压缩包已损坏或校验失败（请重新拷贝完整文件后重试）",
                "ZIP archive is corrupted or truncated (re-copy the full file and retry)",
                f"{type(exc).__name__}: {exc}",
            )
        except OSError as exc:
            _bghd_cleanup_dir(staging_dir)
            raise _BghdImportError(
                "io_error",
                "读取或写入文件时发生存储 I/O 错误（请确认数据包已下载到本地存储）",
                "Storage I/O error during import (ensure the archive is stored locally)",
                f"{type(exc).__name__}: {exc}",
            )
        except Exception as exc:
            _bghd_cleanup_dir(staging_dir)
            raise _BghdImportError(
                "unexpected_error",
                "导入过程中发生未知异常",
                "Unexpected error during import",
                f"{type(exc).__name__}: {exc}",
            )

    def _bghd_worker_run_fd(fd, target_private_dir, picked_name=""):
        fp = None
        try:
            try:
                fp = _bghd_rt.os_mod.fdopen(fd, "rb")
            except Exception as exc:
                try:
                    _bghd_rt.os_mod.close(fd)
                except Exception:
                    pass
                _bghd_set_state(
                    state="error",
                    error_code="fd_open_failed",
                    error_zh="无法打开所选数据包文件句柄",
                    error_en="Failed to open selected archive file descriptor",
                    error_detail=f"{type(exc).__name__}: {exc}",
                )
                return

            with fp:
                bghd_install_pack_from_fileobj(
                    fp,
                    target_private_dir,
                    cancel_event=_bghd_rt.cancel_event,
                    progress_cb=_bghd_set_state,
                    picked_name=picked_name,
                )
        except _BghdCancelled:
            _bghd_set_state(
                state="idle",
                stage_zh="已取消导入",
                stage_en="Import cancelled",
                current_file="",
                progress=0.0,
            )
        except _BghdImportError as err:
            _bghd_set_state(
                state="error",
                error_code=err.code,
                error_zh=err.zh,
                error_en=err.en,
                error_detail=err.detail,
            )
        except Exception as exc:
            _bghd_set_state(
                state="error",
                error_code="worker_crash",
                error_zh="后台导入线程发生异常",
                error_en="Background import worker failed",
                error_detail=f"{type(exc).__name__}: {exc}",
            )

    def bghd_importer_start_pick():
        """Launch Android SAF single-file picker via Contract B bridge."""
        act = _bghd_get_activity()
        if act is None or not hasattr(act, "bghdOpenPackPicker"):
            _bghd_set_state(
                state="error",
                error_code="bridge_missing",
                error_zh="当前安装包未启用 Android SAF 文件选择器桥接",
                error_en="Android SAF file picker bridge is unavailable in this build",
                error_detail="org.renpy.android.PythonSDLActivity.bghdOpenPackPicker not found.",
            )
            renpy.restart_interaction()
            return

        _bghd_rt.cancel_event.clear()
        try:
            if hasattr(act, "bghdClearPickerState"):
                act.bghdClearPickerState()
            opened = bool(act.bghdOpenPackPicker())
        except Exception as exc:
            _bghd_set_state(
                state="error",
                error_code="picker_launch_failed",
                error_zh="无法启动 Android 系统文件选择器",
                error_en="Failed to open Android document picker",
                error_detail=f"{type(exc).__name__}: {exc}",
            )
            renpy.restart_interaction()
            return

        if not opened:
            err_msg = ""
            try:
                err_msg = str(act.bghdGetPickerError() or "")
            except Exception:
                pass
            _bghd_set_state(
                state="error",
                error_code="picker_launch_failed",
                error_zh="无法启动 Android 系统文件选择器（系统可能缺少文件管理器组件）",
                error_en="Could not launch Android file picker",
                error_detail=err_msg,
            )
        else:
            _bghd_set_state(
                state="picking",
                stage_zh="请在系统文件选择器中选择 .bghd.zip 数据包或原版《月姬》.zip…",
                stage_en="Select a .bghd.zip pack or raw Tsukihime .zip in the Android file picker...",
                current_file="",
                files_done=0,
                files_total=0,
                bytes_done=0,
                bytes_total=0,
                progress=0.0,
                picked_name="",
                picked_size=-1,
                error_code="",
                error_zh="",
                error_en="",
                error_detail="",
                summary=None,
            )
        renpy.restart_interaction()

    def bghd_importer_poll():
        """Timer callback (0.15s) polling Contract B picker state and worker progress."""
        with _bghd_rt.lock:
            cur_state = _bghd_rt.state["state"]
            was_dirty = _bghd_rt.state["dirty"]
            _bghd_rt.state["dirty"] = False

        if cur_state == "picking":
            act = _bghd_get_activity()
            if act is None:
                return
            try:
                pstate = str(act.bghdGetPickerState() or "idle")
            except Exception as exc:
                _bghd_set_state(
                    state="error",
                    error_code="picker_poll_failed",
                    error_zh="轮询文件选择器状态失败",
                    error_en="Failed to poll file picker state",
                    error_detail=f"{type(exc).__name__}: {exc}",
                )
                renpy.restart_interaction()
                return

            if pstate == "ready":
                try:
                    pname = str(act.bghdGetPickedName() or "")
                    psize = int(act.bghdGetPickedSize())
                    fd = int(act.bghdDetachPickedFd())
                    perr = str(act.bghdGetPickerError() or "") if fd < 0 else ""
                except Exception as exc:
                    fd = -1
                    pname = ""
                    psize = -1
                    perr = f"{type(exc).__name__}: {exc}"
                finally:
                    try:
                        act.bghdClearPickerState()
                    except Exception:
                        pass

                if fd < 0:
                    _bghd_set_state(
                        state="error",
                        error_code="fd_detach_failed",
                        error_zh="无法读取所选文件（请将 .bghd.zip 或原版 .zip 放在手机本地「下载」目录后重试）",
                        error_en="Could not open the selected file (copy .bghd.zip or raw .zip to local Downloads and retry)",
                        error_detail=perr or "bghdDetachPickedFd returned -1",
                    )
                    renpy.restart_interaction()
                    return

                _bghd_rt.cancel_event.clear()
                _bghd_set_state(
                    state="validating",
                    stage_zh="已读取文件，正在识别压缩包类型…",
                    stage_en="File opened — detecting archive mode...",
                    picked_name=pname,
                    picked_size=psize,
                    progress=0.02,
                )
                priv_dir = bghd_get_android_private_dir()
                try:
                    _bghd_rt.threading_mod.Thread(
                        target=_bghd_worker_run_fd,
                        args=(fd, priv_dir, pname),
                        daemon=True,
                    ).start()
                except Exception as exc:
                    try:
                        _bghd_rt.os_mod.close(fd)
                    except Exception:
                        pass
                    _bghd_set_state(
                        state="error",
                        error_code="worker_start_failed",
                        error_zh="无法启动后台导入线程",
                        error_en="Failed to start background import thread",
                        error_detail=f"{type(exc).__name__}: {exc}",
                    )
                renpy.restart_interaction()
                return

            elif pstate == "cancelled":
                try:
                    act.bghdClearPickerState()
                except Exception:
                    pass
                _bghd_set_state(state="idle", stage_zh="", stage_en="")
                renpy.restart_interaction()
                return

            elif pstate == "error":
                perr = ""
                try:
                    perr = str(act.bghdGetPickerError() or "")
                    act.bghdClearPickerState()
                except Exception:
                    pass
                _bghd_set_state(
                    state="error",
                    error_code="picker_error",
                    error_zh="文件选择器返回错误",
                    error_en="Android file picker returned an error",
                    error_detail=perr,
                )
                renpy.restart_interaction()
                return

        if was_dirty:
            renpy.restart_interaction()

    def bghd_importer_cancel():
        """Cancel active picker wait or background extraction safely."""
        with _bghd_rt.lock:
            st = _bghd_rt.state["state"]
        if st == "picking":
            bghd_importer_reset()
            renpy.restart_interaction()
        elif st in ("validating", "importing"):
            _bghd_rt.cancel_event.set()
            _bghd_set_state(
                stage_zh="正在取消并清理临时文件…",
                stage_en="Cancelling and cleaning up...",
            )
            renpy.restart_interaction()

    def bghd_importer_launch_after_import():
        """Restart Ren'Py engine cleanly so newly imported RPA + scripts load at startup."""
        _game_mod = getattr(renpy, "game", None)
        _ctrl_list = _bghd_rt.LIST(getattr(_game_mod, "CONTROL_EXCEPTIONS", ()) or ())
        _ur_exc = getattr(_game_mod, "UtterRestartException", None)
        if _ur_exc is not None and _ur_exc not in _ctrl_list:
            _ctrl_list.append(_ur_exc)
        _ctrl_excs = tuple(_ctrl_list)
        try:
            renpy.utter_restart()
        except _ctrl_excs:
            # UtterRestartException is a Ren'Py control-flow Exception and MUST propagate!
            raise
        except Exception as exc:
            _bghd_set_state(
                state="error",
                error_code="restart_failed",
                error_zh="自动重启引擎失败，请点击「退出应用」后从桌面重新打开即可游玩",
                error_en="Automatic engine restart failed — quit and reopen the app to play",
                error_detail=f"{type(exc).__name__}: {exc}",
            )
            renpy.restart_interaction()

    def bghd_importer_quit_fallback():
        renpy.quit(save=False)

    def get_installed_pack_info(private_dir=None):
        """Read $ANDROID_PRIVATE/game/byoa_manifest.json + live disk footprint for Storage Manager."""
        game_dir = bghd_get_android_game_dir(private_dir)
        if not game_dir:
            return None
        mpath = _bghd_rt.os_mod.path.join(game_dir, "byoa_manifest.json")
        if not _bghd_rt.os_mod.path.isfile(mpath):
            return None
        try:
            with open(mpath, "r", encoding="utf-8") as f:
                manifest = _bghd_rt.json_mod.load(f)
            if not isinstance(manifest, _bghd_rt.DICT):
                return None
        except Exception:
            return None

        disk_bytes = 0
        try:
            disk_bytes += _bghd_rt.os_mod.path.getsize(mpath)
        except OSError:
            pass
        rpa_p = _bghd_rt.os_mod.path.join(game_dir, "byoa_assets.rpa")
        if _bghd_rt.os_mod.path.isfile(rpa_p):
            try:
                disk_bytes += _bghd_rt.os_mod.path.getsize(rpa_p)
            except OSError:
                pass
        for sub in ("core", "story"):
            sd = _bghd_rt.os_mod.path.join(game_dir, sub)
            if _bghd_rt.os_mod.path.isdir(sd):
                for fn in _bghd_rt.os_mod.listdir(sd):
                    fp = _bghd_rt.os_mod.path.join(sd, fn)
                    if _bghd_rt.os_mod.path.isfile(fp):
                        try:
                            disk_bytes += _bghd_rt.os_mod.path.getsize(fp)
                        except OSError:
                            pass

        counts = manifest.get("counts") if isinstance(manifest.get("counts"), _bghd_rt.DICT) else _bghd_rt.DICT()
        opt_fonts = manifest.get("optional_fonts") if isinstance(manifest.get("optional_fonts"), _bghd_rt.LIST) else _bghd_rt.LIST()
        return _bghd_rt.DICT(
            format=str(manifest.get("format") or ""),
            schema_version=manifest.get("schema_version"),
            source_mode=str(manifest.get("source_mode") or "pc_pack"),
            scale_tier=str(manifest.get("scale_tier") or "1x"),
            audio_format=str(manifest.get("audio_format") or "ogg"),
            source_lang=str(manifest.get("source_lang") or "unknown"),
            created_utc=str(manifest.get("created_utc") or ""),
            optional_fonts=_bghd_rt.LIST(opt_fonts),
            has_thumbnails=bool(manifest.get("has_thumbnails", False)),
            counts=_bghd_rt.DICT(counts),
            total_uncompressed_bytes=int(manifest.get("total_uncompressed_bytes") or disk_bytes),
            disk_bytes=disk_bytes,
            game_dir=game_dir,
        )

    def clear_imported_assets(private_dir=None, restart=True):
        """
        Delete all imported BYOA assets, sharded scripts, RPA, manifest, and bytecode cache
        inside $ANDROID_PRIVATE/game/ while preserving saves/ and persistent completely.
        """
        priv = private_dir if private_dir is not None else bghd_get_android_private_dir()
        if not priv:
            return False
        game_dir = _bghd_rt.os_mod.path.join(priv, "game")
        staging_dir = _bghd_rt.os_mod.path.join(priv, "byoa_staging")
        _bghd_cleanup_dir(staging_dir)
        _bghd_remove_stale_byoa_files(game_dir)
        bghd_importer_reset()
        if restart:
            renpy.utter_restart()
        return True
