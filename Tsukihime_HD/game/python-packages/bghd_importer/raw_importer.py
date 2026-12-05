# -*- coding: utf-8 -*-
"""
Pure-stdlib On-Device Raw Tsukihime .zip Importer (Contract C).
===============================================================
Converts a user-supplied raw Tsukihime (2000) / Tsukibako / Fan-Translated .zip
directly into the Contract A staging layout:
  $staging_dir/
    byoa_assets.rpa          (RPA-3.0 single-chunk zero-copy RWopsIO)
    byoa_manifest.json       (Contract A manifest + "source_mode": "raw_zip")
    core/{byoa_meta,image_definitions,story_variables}.rpy
    story/story_*.rpy        (sharded <= 3,200 lines/shard)

Designed for Android low-RAM / tight-flash devices:
  - Peak RAM ~256 KB during audio streaming (never holds 278 MB of WAVs in RAM)
  - Deletes temporary extracted arc*.nsa BEFORE streaming BGM into RPA
  - Uses injected Contract C image_backend (Java android.graphics.* on Android,
    Pillow test backend on desktop) with fixed scratch files under staging/_tmp_img/
  - Zero __file__ path lookups and zero Ren'Py minstore Revertable* assumptions.
"""

from datetime import datetime, timezone
import json
import os
import shutil
import zipfile

from . import generators as gen
from . import rpa3
from . import transpiler
from . import vfs as vfs_mod

MIN_HEADROOM_BYTES = 64 * 1024 * 1024
_EST_IMAGE_AND_SCRIPT_BYTES = 36 * 1024 * 1024
_EST_SE_BYTES = 16 * 1024 * 1024
_TEMP_IMAGE_MARGIN_BYTES = 55 * 1024 * 1024
_FINAL_MARGIN_BYTES = 10 * 1024 * 1024
_STREAM_CHUNK = 256 * 1024


class RawZipError(Exception):
    """Structured bilingual error raised by inspect_raw_zip / import_raw_zip."""

    def __init__(self, code, zh, en, detail=""):
        super().__init__(en)
        self.code = code
        self.zh = zh
        self.en = en
        self.detail = detail


def _fmt_mb(num_bytes):
    return f"{float(num_bytes) / (1024.0 * 1024.0):.0f} MB"


def inspect_raw_zip(zf):
    """
    Validate and inspect an open raw Tsukihime ZipFile.

    Returns dict:
      root_prefix         : normalized lower prefix ("" or "tsukihime/")
      root_display        : display-cased prefix
      deflated_arc_bytes  : bytes of ZIP_DEFLATED arc*.nsa/arc.sar requiring temp extraction
      bgm_count           : loose BGM track count discovered in ZIP
      bgm_bytes_est       : uncompressed bytes of selected loose BGM tracks
      audio_format_est    : estimated BGM format ("wav"/"ogg"/"mp3"/"flac"/"mixed"/"none")
      est_installed_bytes : estimated installed size in $ANDROID_PRIVATE/game/
      required_free_bytes : exact pre-flight free space requirement (incl. 64 MB headroom)
      layout              : full layout dict for ZipNScripterVFS

    Raises RawZipError with code in:
      "encrypted_zip", "nested_zip", "raw_missing_script", "raw_missing_assets"
    """
    layout = vfs_mod.detect_raw_zip_layout(zf)

    if layout["encrypted"]:
        raise RawZipError(
            "encrypted_zip",
            "该 ZIP 压缩包已加密（需要密码），暂不支持直接导入，请先解压后重新打包为无密码 ZIP",
            "Password-protected ZIP archives are not supported. Re-pack without a password.",
            "ZIP entry has encryption flag (bit 0) set.",
        )

    has_script = bool(layout["has_script"])
    has_assets = bool(layout["has_assets"])

    if not has_script and not has_assets:
        nested = layout.get("nested_zips") or []
        if nested:
            sample = nested[0]
            raise RawZipError(
                "nested_zip",
                "检测到嵌套 ZIP 压缩包，请先解压外层，直接选择内层的月姬 ZIP 文件",
                "Nested ZIP detected. Extract the outer archive and select the inner Tsukihime ZIP.",
                f"Found nested archive: {sample}",
            )
        raise RawZipError(
            "raw_missing_assets",
            "未在压缩包中找到原版月姬资源（arc.nsa / arc.sar / image）与剧本（0.txt / nscript.dat）",
            "No Tsukihime archives (arc.nsa / arc.sar / image/) or script (0.txt / nscript.dat) found in ZIP.",
            f"Scanned {layout['total_entries']} entries.",
        )

    if has_assets and not has_script:
        raise RawZipError(
            "raw_missing_script",
            "找到图像资源，但缺少原版剧本文件（0.txt、00.txt 或 nscript.dat）",
            "Game archives found, but missing NScripter script (0.txt, 00.txt, or nscript.dat).",
            f"root={layout['root_display'] or '(root)'}",
        )

    if has_script and not has_assets:
        raise RawZipError(
            "raw_missing_assets",
            "找到原版剧本，但缺少资源档案（arc.nsa / arc.sar 或 image/ 文件夹）",
            "Script found, but missing asset archives (arc.nsa / arc.sar or loose image/ folder).",
            f"root={layout['root_display'] or '(root)'}",
        )

    # Calculate deflated archive size that will briefly occupy staging/_tmp_arc/
    deflated_arc_bytes = 0
    arc_infos = []
    if layout["sar_info"] is not None:
        arc_infos.append(layout["sar_info"])
    for _, _, ninfo in layout["nsa_infos"]:
        arc_infos.append(ninfo)
    for ainfo in arc_infos:
        if ainfo.compress_type != zipfile.ZIP_STORED:
            deflated_arc_bytes += max(0, int(ainfo.file_size))

    # Estimate loose BGM audio bytes (preferring compressed tracks if duplicates exist)
    _, loose_bgm_items, _ = gen.discover_audio_sources_from_zip(None, layout, prefer_compressed=True)
    bgm_bytes_est = sum(max(0, int(ref.file_size)) for _, (_, ref), _ in loose_bgm_items)
    bgm_exts = {ext for _, _, ext in loose_bgm_items}
    audio_format_est = gen.classify_audio_format(bgm_exts)

    if arc_infos:
        se_bytes_est = _EST_SE_BYTES
    else:
        se_bytes_est = sum(
            max(0, int(info.file_size))
            for rel, info in layout["loose_vfs_infos"].items()
            if rel.startswith(("wave/", "se/", "sound/"))
        )

    est_installed_bytes = _EST_IMAGE_AND_SCRIPT_BYTES + se_bytes_est + bgm_bytes_est
    peak_needed = max(
        deflated_arc_bytes + _TEMP_IMAGE_MARGIN_BYTES,
        est_installed_bytes + _FINAL_MARGIN_BYTES,
    )
    required_free_bytes = peak_needed + MIN_HEADROOM_BYTES

    return {
        "root_prefix": layout["root_prefix"],
        "root_display": layout["root_display"],
        "deflated_arc_bytes": deflated_arc_bytes,
        "bgm_count": len(loose_bgm_items),
        "bgm_bytes_est": bgm_bytes_est,
        "audio_format_est": audio_format_est,
        "est_installed_bytes": est_installed_bytes,
        "required_free_bytes": required_free_bytes,
        "layout": layout,
    }


def _safe_remove(path):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def _safe_rmtree(path):
    if path and os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)


def _build_portrait_lookup():
    """Map source tachi stem -> list of (heroine_key, variant, tw, th, height_zoom)."""
    lookup = {}
    for key, norm_stem, warm_stem, tw, th, zoom, _ in gen.PORTRAIT_SPECS:
        lookup.setdefault(norm_stem, []).append((key, "norm", tw, th, zoom))
        lookup.setdefault(warm_stem, []).append((key, "warm", tw, th, zoom))
    return lookup


def import_raw_zip(
    zf,
    staging_dir,
    image_backend,
    progress_cb=None,
    cancel_event=None,
    picked_name="",
    free_bytes=None,
):
    """
    Convert an open raw Tsukihime .zip directly into Contract A staging files under staging_dir:
      staging_dir/byoa_assets.rpa
      staging_dir/byoa_manifest.json (with "source_mode": "raw_zip")
      staging_dir/core/{byoa_meta,image_definitions,story_variables}.rpy
      staging_dir/story/story_*.rpy

    image_backend must implement Contract C:
      convert_to_webp(in_path, out_path, max_w, max_h, quality, lossless) -> int
      split_alpha_to_webp(in_path, out_path, quality, lossless) -> int
      make_portrait_png(in_path, out_path, tw, th, height_zoom) -> int
      make_simple_title_webp(in_path, out_path, quality) -> int
      make_title_art_set(in_path, out_main_webp, out_eclipse_moon_png, out_eclipse_kanji_png, quality) -> int  (optional; generates Default + full Eclipse moon/kanji set)
      decompress_spb(in_path, out_path) -> int   (optional; pure-Python fallback if absent or <= 0)

    progress_cb(**kwargs) receives keys matching android_importer.rpy _bghd_set_state:
      state, stage_zh, stage_en, current_file, files_done, files_total,
      bytes_done, bytes_total, progress
    """
    def _check_cancel():
        if cancel_event is not None and cancel_event.is_set():
            raise RawZipError("cancelled", "已取消导入", "Import cancelled")

    def _report(**kw):
        if progress_cb is not None:
            progress_cb(**kw)

    if not staging_dir:
        raise RawZipError(
            "io_error",
            "临时转换目录无效",
            "Invalid staging directory path",
            "staging_dir is empty.",
        )

    _check_cancel()
    _report(
        state="validating",
        stage_zh="正在扫描原版月姬 ZIP 结构…",
        stage_en="Scanning raw Tsukihime ZIP structure...",
        current_file=picked_name or "",
        files_done=0,
        files_total=0,
        bytes_done=0,
        bytes_total=0,
        progress=0.02,
    )

    info = inspect_raw_zip(zf)
    layout = info["layout"]

    if free_bytes is not None and free_bytes >= 0 and free_bytes < info["required_free_bytes"]:
        req_s = _fmt_mb(info["required_free_bytes"])
        free_s = _fmt_mb(free_bytes)
        raise RawZipError(
            "low_storage",
            f"手机内部存储空间不足（原版直导约需 {req_s}，当前仅剩 {free_s}）",
            f"Insufficient internal storage (raw import needs ~{req_s}, available {free_s})",
            f"required={info['required_free_bytes']}, free={free_bytes}, audio={info['audio_format_est']}",
        )

    _safe_rmtree(staging_dir)
    os.makedirs(staging_dir, exist_ok=True)
    tmp_arc_dir = os.path.join(staging_dir, "_tmp_arc")
    tmp_img_dir = os.path.join(staging_dir, "_tmp_img")
    vfs_obj = None

    try:
        # [Stage 1] Mount NScripter VFS (direct offset for ZIP_STORED; temp stream for ZIP_DEFLATED)
        _check_cancel()
        deflated_total = info["deflated_arc_bytes"]
        arc_bytes_done = [0]

        def _arc_progress(nbytes, label_name):
            arc_bytes_done[0] += nbytes
            if deflated_total > 0:
                frac = min(1.0, float(arc_bytes_done[0]) / float(deflated_total))
                _report(
                    state="importing",
                    stage_zh="正在解包原版资源档案（arc.nsa）…",
                    stage_en="Unpacking original asset archive (arc.nsa)...",
                    current_file=label_name,
                    files_done=0,
                    files_total=0,
                    bytes_done=arc_bytes_done[0],
                    bytes_total=deflated_total,
                    progress=0.04 + 0.08 * frac,
                )

        if deflated_total > 0:
            _report(
                state="importing",
                stage_zh="正在解包原版资源档案（arc.nsa）…",
                stage_en="Unpacking original asset archive (arc.nsa)...",
                current_file="arc.nsa",
                files_done=0,
                files_total=0,
                bytes_done=0,
                bytes_total=deflated_total,
                progress=0.04,
            )
        else:
            _report(
                state="importing",
                stage_zh="正在挂载原版资源索引…",
                stage_en="Mounting original asset index...",
                current_file="",
                files_done=0,
                files_total=0,
                bytes_done=0,
                bytes_total=0,
                progress=0.08,
            )

        vfs_obj = vfs_mod.ZipNScripterVFS(
            zf,
            layout,
            tmp_arc_dir,
            cancel_cb=_check_cancel,
            progress_cb=_arc_progress,
        )

        # [Stage 2] Decode script, discover audio, transpile sharded story/*.rpy + core/story_variables.rpy
        _check_cancel()
        _report(
            state="importing",
            stage_zh="正在解析并转译原版剧本…",
            stage_en="Decoding and transpiling original script...",
            current_file="0.txt",
            files_done=0,
            files_total=0,
            bytes_done=0,
            bytes_total=0,
            progress=0.12,
        )

        try:
            script_text, _enc, lang, script_src = gen.discover_and_decode_script_from_zip(zf, layout)
        except FileNotFoundError as exc:
            raise RawZipError(
                "raw_missing_script",
                "未找到有效的原版剧本文件（0.txt / nscript.dat）",
                "Could not locate valid NScripter script (0.txt / nscript.dat)",
                str(exc),
            )

        se_items, bgm_items, _cd_offset = gen.discover_audio_sources_from_zip(
            vfs_obj, layout, prefer_compressed=True
        )
        audio_ext_map = {}
        out_audio_exts = set()
        for stem, _, ext in se_items:
            audio_ext_map[stem] = f"{stem}{ext}"
            out_audio_exts.add(ext)
        for stem_out, _, ext in bgm_items:
            audio_ext_map[stem_out] = f"{stem_out}{ext}"
            out_audio_exts.add(ext)

        def _transpile_progress(done_lbls, total_lbls):
            frac = min(1.0, float(done_lbls) / float(max(1, total_lbls)))
            _report(
                state="importing",
                stage_zh="正在转译剧本分片（共 934 段）…",
                stage_en="Transpiling story script shards...",
                current_file=script_src,
                files_done=done_lbls,
                files_total=total_lbls,
                bytes_done=0,
                bytes_total=0,
                progress=0.13 + 0.09 * frac,
            )

        try:
            t_ast = transpiler.TsukihimeASTTranspiler(
                out_game_dir=staging_dir,
                script_text=script_text,
                edition_lang=lang,
                audio_ext_map=audio_ext_map,
                quiet=True,
            )
            tr_info = t_ast.transpile_all(
                max_shard_lines=3200,
                cancel_event=cancel_event,
                progress_cb=_transpile_progress,
            )
        except InterruptedError:
            raise RawZipError("cancelled", "已取消导入", "Import cancelled")

        story_files = tr_info["story_files"]
        gen.write_byoa_meta(staging_dir, script_text)

        # Free ~4-10 MB script text from RAM before image processing
        script_text = ""

        # [Stage 3] Convert images -> WebP + 320x240 thumbs + portraits + title directly into RPA-3.0
        _check_cancel()
        jobs = gen.collect_vfs_image_jobs(vfs_obj)
        if not jobs:
            raise RawZipError(
                "raw_missing_assets",
                "资源档案中未检测到可导入的游戏图像（bg / event / tachi / word）",
                "No Tsukihime images (bg / event / tachi / word) found inside archive",
                f"mounted={vfs_obj.mounted_sources}",
            )

        os.makedirs(tmp_img_dir, exist_ok=True)
        in_img_path = os.path.join(tmp_img_dir, "_in.bin")
        in_spb_path = os.path.join(tmp_img_dir, "_in.spb")
        out_webp_path = os.path.join(tmp_img_dir, "_out.webp")
        out_thumb_path = os.path.join(tmp_img_dir, "_thumb.webp")
        out_png_path = os.path.join(tmp_img_dir, "_portrait.png")
        out_eclipse_moon_path = os.path.join(tmp_img_dir, "_eclipse_moon.png")
        out_eclipse_kanji_path = os.path.join(tmp_img_dir, "_eclipse_kanji.png")

        spb_fn = getattr(image_backend, "decompress_spb", None)

        def _extract_image_to_scratch(vfs_key):
            raw, ctype, ulen = vfs_obj.read_raw_entry(vfs_key)
            if ctype == 0:
                with open(in_img_path, "wb") as f:
                    f.write(raw)
                return
            if ctype == 1:
                # SPB 24-bit BMP: prefer Contract C Java fast decoder, fallback to pure Python
                if callable(spb_fn):
                    with open(in_spb_path, "wb") as f:
                        f.write(raw)
                    _safe_remove(in_img_path)
                    try:
                        rc = int(spb_fn(in_spb_path, in_img_path))
                    except Exception:
                        rc = -1
                    if rc > 0 and os.path.isfile(in_img_path):
                        return
                bmp_bytes = vfs_mod.decompress_spb(raw)
                with open(in_img_path, "wb") as f:
                    f.write(bmp_bytes)
                return
            if ctype == 2:
                dec = vfs_mod.decompress_lzss(raw, ulen)
                with open(in_img_path, "wb") as f:
                    f.write(dec)
                return
            raise RawZipError(
                "image_convert_failed",
                f"不支持的图像压缩格式（type={ctype}）：{vfs_key}",
                f"Unsupported archive compression type {ctype} for {vfs_key}",
                vfs_key,
            )

        portrait_lookup = _build_portrait_lookup()
        cat_stems = {"bg": [], "cg": [], "tachi": [], "word": []}
        img_cnt = 0
        thumb_cnt = 0
        portrait_cnt = 0
        total_jobs = len(jobs)
        rpa_path = os.path.join(staging_dir, "byoa_assets.rpa")

        _report(
            state="importing",
            stage_zh="正在转换游戏图像与缩略图…",
            stage_en="Converting game images and thumbnails...",
            current_file="",
            files_done=0,
            files_total=total_jobs,
            bytes_done=0,
            bytes_total=0,
            progress=0.22,
        )

        with rpa3.StreamingRPA3Writer(rpa_path) as rpa:
            report_every = max(1, total_jobs // 60)
            for idx, (vfs_key, cat, stem, is_alpha) in enumerate(jobs):
                _check_cancel()
                rel_out = f"images/{cat}/{stem}.webp"
                _extract_image_to_scratch(vfs_key)
                _safe_remove(out_webp_path)

                if is_alpha:
                    rc = int(image_backend.split_alpha_to_webp(in_img_path, out_webp_path, 90, False))
                else:
                    rc = int(image_backend.convert_to_webp(in_img_path, out_webp_path, 0, 0, 92, False))

                if rc <= 0 or not os.path.isfile(out_webp_path):
                    raise RawZipError(
                        "image_convert_failed",
                        f"图像转换失败：{vfs_key}",
                        f"Failed to convert image: {vfs_key}",
                        f"rc={rc}, alpha={is_alpha}, key={vfs_key}",
                    )

                rpa.add_file(rel_out, out_webp_path, cancel_cb=_check_cancel)
                cat_stems[cat].append(stem)
                img_cnt += 1

                if not is_alpha and cat in ("bg", "cg"):
                    _safe_remove(out_thumb_path)
                    trc = int(image_backend.convert_to_webp(in_img_path, out_thumb_path, 320, 240, 80, False))
                    if trc > 0 and os.path.isfile(out_thumb_path):
                        rpa.add_file(f"images/thumbs/{cat}/{stem}.webp", out_thumb_path, cancel_cb=_check_cancel)
                        thumb_cnt += 1

                if is_alpha and cat == "tachi" and stem in portrait_lookup:
                    for pkey, variant, tw, th, zoom in portrait_lookup[stem]:
                        _safe_remove(out_png_path)
                        prc = int(image_backend.make_portrait_png(out_webp_path, out_png_path, tw, th, float(zoom)))
                        if prc > 0 and os.path.isfile(out_png_path):
                            rpa.add_file(f"gui/portraits/{pkey}_{variant}.png", out_png_path, cancel_cb=_check_cancel)
                            portrait_cnt += 1

                done_now = idx + 1
                if done_now == total_jobs or (done_now % report_every == 0):
                    frac = float(done_now) / float(max(1, total_jobs))
                    _report(
                        state="importing",
                        stage_zh="正在转换游戏图像与缩略图…",
                        stage_en="Converting game images and thumbnails...",
                        current_file=rel_out,
                        files_done=done_now,
                        files_total=total_jobs,
                        bytes_done=0,
                        bytes_total=0,
                        progress=0.22 + 0.48 * frac,
                    )

            # Title screen artwork from original title1.jpg (Default + full Eclipse moon & alabaster kanji)
            _check_cancel()
            title_key = gen.find_title_vfs_key(vfs_obj)
            if not title_key:
                raise RawZipError(
                    "raw_missing_assets",
                    "未在资源包中找到标题封面图（image/title/title1.*），无法生成标题画面。",
                    "Original title artwork (image/title/title1.*) was not found in the archive.",
                    detail="find_title_vfs_key returned None",
                )
            _report(
                state="importing",
                stage_zh="正在生成标题画面与月蝕封面素材…",
                stage_en="Generating default & Eclipse title artwork...",
                current_file="gui/main_menu.webp",
                files_done=total_jobs,
                files_total=total_jobs,
                bytes_done=0,
                bytes_total=0,
                progress=0.71,
            )
            _extract_image_to_scratch(title_key)
            _safe_remove(out_webp_path)
            _safe_remove(out_eclipse_moon_path)
            _safe_remove(out_eclipse_kanji_path)
            title_set_fn = getattr(image_backend, "make_title_art_set", None)
            used_art_set = False
            t_rc = -1
            if callable(title_set_fn):
                used_art_set = True
                t_rc = int(
                    title_set_fn(
                        in_img_path,
                        out_webp_path,
                        out_eclipse_moon_path,
                        out_eclipse_kanji_path,
                        92,
                    )
                )
                if t_rc <= 0 or not (os.path.isfile(out_webp_path) and os.path.getsize(out_webp_path) > 0):
                    # Discard any partial outputs before falling back to lightweight title generator
                    _safe_remove(out_webp_path)
                    _safe_remove(out_eclipse_moon_path)
                    _safe_remove(out_eclipse_kanji_path)
                    used_art_set = False
                    t_rc = int(image_backend.make_simple_title_webp(in_img_path, out_webp_path, 92))
            else:
                t_rc = int(image_backend.make_simple_title_webp(in_img_path, out_webp_path, 92))

            if t_rc <= 0 or not (os.path.isfile(out_webp_path) and os.path.getsize(out_webp_path) > 0):
                raise RawZipError(
                    "image_convert_failed",
                    "生成标题封面画面失败（请确认原版 title1 图像未损坏且设备内存充足）。",
                    "Failed to generate title artwork (gui/main_menu.webp) from original title1 image.",
                    detail=f"title_key={title_key}, rc={t_rc}",
                )

            rpa.add_file("gui/main_menu.webp", out_webp_path, cancel_cb=_check_cancel)
            # Pack Eclipse moon & alabaster kanji strictly as a complete pair (screens.rpy requires both)
            if (
                used_art_set
                and os.path.isfile(out_eclipse_moon_path)
                and os.path.getsize(out_eclipse_moon_path) > 0
                and os.path.isfile(out_eclipse_kanji_path)
                and os.path.getsize(out_eclipse_kanji_path) > 0
            ):
                rpa.add_file("gui/title_eclipse_moon.png", out_eclipse_moon_path, cancel_cb=_check_cancel)
                rpa.add_file("gui/title_eclipse_kanji.png", out_eclipse_kanji_path, cancel_cb=_check_cancel)

            # Reclaim image scratch directory immediately
            _safe_rmtree(tmp_img_dir)

            # Write core/image_definitions.rpy matching converted stems
            gen.generate_image_definitions(
                staging_dir,
                bg_stems=cat_stems["bg"],
                cg_stems=cat_stems["cg"],
                tachi_stems=cat_stems["tachi"],
                word_stems=cat_stems["word"],
            )

            # [Stage 4] Stream all VFS-backed audio (SE + any archive-embedded BGM) BEFORE deleting _tmp_arc!
            _check_cancel()
            vfs_audio_jobs = []
            zip_bgm_jobs = []
            for stem, (src_kind, src_ref), ext in se_items:
                vfs_audio_jobs.append((f"audio/{stem}{ext}", src_ref))
            for stem_out, (src_kind, src_ref), ext in bgm_items:
                arc_name = f"audio/{stem_out}{ext}"
                if src_kind == "vfs":
                    vfs_audio_jobs.append((arc_name, src_ref))
                else:
                    zip_bgm_jobs.append((arc_name, src_ref))

            if vfs_audio_jobs:
                total_vfs_au = len(vfs_audio_jobs)
                for idx, (arc_name, vfs_key) in enumerate(vfs_audio_jobs):
                    _check_cancel()
                    _report(
                        state="importing",
                        stage_zh="正在打包原版音效（SE）…",
                        stage_en="Packing original sound effects (SE)...",
                        current_file=arc_name,
                        files_done=idx,
                        files_total=total_vfs_au,
                        bytes_done=0,
                        bytes_total=0,
                        progress=0.72 + 0.04 * (float(idx) / float(max(1, total_vfs_au))),
                    )
                    vfs_obj.stream_to_rpa(vfs_key, rpa, arc_name, cancel_cb=_check_cancel)

            # CRITICAL FLASH RECLAMATION: remove extracted _tmp_arc BEFORE streaming BGM WAVs!
            vfs_obj.cleanup_temp_archives()

            # [Stage 5] Stream loose ZIP BGM tracks directly into RPA-3.0 (256 KB peak RAM!)
            if zip_bgm_jobs:
                total_bgm_bytes = max(1, sum(max(0, int(zinfo.file_size)) for _, zinfo in zip_bgm_jobs))
                bgm_bytes_done = [0]
                total_bgm_files = len(zip_bgm_jobs)
                for idx, (arc_name, zinfo) in enumerate(zip_bgm_jobs):
                    _check_cancel()
                    _report(
                        state="importing",
                        stage_zh="正在流式封装背景音乐（BGM）…",
                        stage_en="Streaming background music (BGM) into archive...",
                        current_file=arc_name,
                        files_done=idx,
                        files_total=total_bgm_files,
                        bytes_done=bgm_bytes_done[0],
                        bytes_total=total_bgm_bytes,
                        progress=0.76 + 0.14 * min(1.0, float(bgm_bytes_done[0]) / float(total_bgm_bytes)),
                    )

                    def _bgm_chunk_cb(nbytes, _idx=idx, _arc=arc_name):
                        bgm_bytes_done[0] += nbytes
                        frac = min(1.0, float(bgm_bytes_done[0]) / float(total_bgm_bytes))
                        _report(
                            state="importing",
                            stage_zh="正在流式封装背景音乐（BGM）…",
                            stage_en="Streaming background music (BGM) into archive...",
                            current_file=_arc,
                            files_done=_idx,
                            files_total=total_bgm_files,
                            bytes_done=bgm_bytes_done[0],
                            bytes_total=total_bgm_bytes,
                            progress=0.76 + 0.14 * frac,
                        )

                    with zf.open(zinfo, "r") as zfp:
                        rpa.add_stream(
                            arc_name,
                            zfp,
                            chunk_size=_STREAM_CHUNK,
                            cancel_cb=_check_cancel,
                            progress_cb=_bgm_chunk_cb,
                        )

            _report(
                state="importing",
                stage_zh="正在写入资源索引与清单…",
                stage_en="Finalizing asset archive and manifest...",
                current_file="byoa_assets.rpa",
                files_done=0,
                files_total=0,
                bytes_done=0,
                bytes_total=0,
                progress=0.91,
            )
            rpa_entries_cnt = rpa.entry_count

        # [Stage 6] Compute Contract A manifest (with "source_mode": "raw_zip")
        _check_cancel()
        payload_relpaths = [
            "byoa_assets.rpa",
            "core/byoa_meta.rpy",
            "core/image_definitions.rpy",
            "core/story_variables.rpy",
        ]
        for sfn in sorted(story_files):
            payload_relpaths.append(f"story/{sfn}")
        payload_relpaths.sort()

        files_manifest = {}
        total_uncomp = 0
        for rel in payload_relpaths:
            _check_cancel()
            disk_p = os.path.join(staging_dir, *rel.split("/"))
            sz = os.path.getsize(disk_p)
            files_manifest[rel] = {
                "size": sz,
                "sha256": gen.sha256_file(disk_p),
            }
            total_uncomp += sz

        audio_format = gen.classify_audio_format(out_audio_exts)
        created_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest = {
            "format": gen.MOBILE_PACK_FORMAT,
            "schema_version": gen.MOBILE_PACK_SCHEMA_VERSION,
            "min_engine_version": gen.MOBILE_PACK_MIN_ENGINE_VERSION,
            "source_mode": "raw_zip",
            "created_utc": created_utc,
            "scale_tier": "1x",
            "audio_format": audio_format,
            "source_lang": gen.normalize_manifest_lang(lang),
            "optional_fonts": [],
            "has_thumbnails": bool(thumb_cnt > 0),
            "counts": {
                "images": img_cnt,
                "thumbs": thumb_cnt,
                "audio": len(se_items) + len(bgm_items),
                "story_shards": len(story_files),
            },
            "total_uncompressed_bytes": total_uncomp,
            "files": files_manifest,
        }
        manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        manifest_path = os.path.join(staging_dir, "byoa_manifest.json")
        with open(manifest_path, "wb") as mf:
            mf.write(manifest_bytes)

        total_bytes = total_uncomp + len(manifest_bytes)
        summary = {
            "source_mode": "raw_zip",
            "scale_tier": "1x",
            "audio_format": audio_format,
            "source_lang": manifest["source_lang"],
            "optional_fonts": [],
            "has_thumbnails": bool(thumb_cnt > 0),
            "counts": dict(manifest["counts"]),
            "story_shards": len(story_files),
            "total_bytes": total_bytes,
            "created_utc": created_utc,
            "portraits": portrait_cnt,
            "rpa_entries": rpa_entries_cnt,
        }
        return {
            "manifest": manifest,
            "payload_files": payload_relpaths,
            "total_bytes": total_bytes,
            "summary": summary,
        }
    finally:
        if vfs_obj is not None:
            vfs_obj.cleanup_temp_archives()
        _safe_rmtree(tmp_arc_dir)
        _safe_rmtree(tmp_img_dir)
