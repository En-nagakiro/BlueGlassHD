# -*- coding: utf-8 -*-
"""
Blue Glass Engine - Pure-Stdlib BYOA Importer Core (bghd_importer).
===================================================================
Shared single source of truth for PC BYOA_Importer and Android on-device
raw Tsukihime .zip conversion. Pure Python stdlib only; zero __file__
filesystem assumptions and zero Ren'Py minstore Revertable* dependencies.
"""

from .generators import (
    FULL_RGB_WORDS,
    IMAGE_CATEGORIES,
    MOBILE_PACK_FORMAT,
    MOBILE_PACK_MIN_ENGINE_VERSION,
    MOBILE_PACK_SCHEMA_VERSION,
    OPTIONAL_MOBILE_FONTS,
    PORTRAIT_SPECS,
    classify_audio_format,
    collect_vfs_image_jobs,
    discover_and_decode_script_from_dir,
    discover_and_decode_script_from_zip,
    discover_audio_sources,
    discover_audio_sources_from_dir,
    discover_audio_sources_from_zip,
    extract_splash_quote,
    find_title_vfs_key,
    generate_image_definitions,
    is_valid_mobile_zip_entry,
    normalize_manifest_lang,
    sha256_file,
    write_byoa_meta,
)
from .raw_importer import (
    MIN_HEADROOM_BYTES,
    RawZipError,
    import_raw_zip,
    inspect_raw_zip,
)
from .rpa3 import (
    RPA3_KEY,
    StreamingRPA3Writer,
    normalize_rpa_path,
    write_rpa3_archive,
)
from .transpiler import (
    TsukihimeASTTranspiler,
    decode_nscripter_bytes,
)
from .vfs import (
    NScripterVFS,
    ZipNScripterVFS,
    decode_zip_entry_name,
    decompress_lzss,
    decompress_spb,
    detect_raw_zip_layout,
    is_zip_symlink_or_special,
    norm_vfs_path,
)

__version__ = "2.2.0"

__all__ = [
    "__version__",
    "FULL_RGB_WORDS",
    "IMAGE_CATEGORIES",
    "MOBILE_PACK_FORMAT",
    "MOBILE_PACK_MIN_ENGINE_VERSION",
    "MOBILE_PACK_SCHEMA_VERSION",
    "OPTIONAL_MOBILE_FONTS",
    "PORTRAIT_SPECS",
    "MIN_HEADROOM_BYTES",
    "RPA3_KEY",
    "NScripterVFS",
    "ZipNScripterVFS",
    "StreamingRPA3Writer",
    "TsukihimeASTTranspiler",
    "RawZipError",
    "classify_audio_format",
    "collect_vfs_image_jobs",
    "decode_nscripter_bytes",
    "decode_zip_entry_name",
    "decompress_lzss",
    "decompress_spb",
    "detect_raw_zip_layout",
    "discover_and_decode_script_from_dir",
    "discover_and_decode_script_from_zip",
    "discover_audio_sources",
    "discover_audio_sources_from_dir",
    "discover_audio_sources_from_zip",
    "extract_splash_quote",
    "find_title_vfs_key",
    "generate_image_definitions",
    "import_raw_zip",
    "inspect_raw_zip",
    "is_valid_mobile_zip_entry",
    "is_zip_symlink_or_special",
    "norm_vfs_path",
    "normalize_manifest_lang",
    "normalize_rpa_path",
    "sha256_file",
    "write_byoa_meta",
    "write_rpa3_archive",
]
