# -*- coding: utf-8 -*-
"""
Pure-stdlib streaming Ren'Py RPA-3.0 archive writer.
====================================================
Always emits single-chunk 3-tuples [(offset ^ key, dlen ^ key, b"")] with
lowercase POSIX '/' paths so Ren'Py uses the zero-copy RWopsIO fast path.
Streams large files (e.g. 30 MB WAV tracks from a raw ZIP) in 256 KB chunks
so peak RAM stays negligible on mobile devices.
"""

import os
import pickle
import shutil
import zlib

RPA3_KEY = 0x42474844  # "BGHD"
_PLACEHOLDER = b"RPA-3.0 0000000000000000 00000000\n"
_DEFAULT_CHUNK = 256 * 1024


def normalize_rpa_path(rel_path):
    """Normalize and validate an archive entry path to lowercase POSIX form."""
    if not isinstance(rel_path, str):
        raise ValueError(f"Invalid RPA entry path type: {type(rel_path).__name__}")
    arc = rel_path.replace("\\", "/").lstrip("/").lower()
    parts = arc.split("/")
    if not arc or any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"Invalid RPA entry path: {rel_path!r}")
    return arc


class StreamingRPA3Writer:
    """
    Context-manager streaming RPA-3.0 writer with atomic temp-file finalization.

    Usage:
        with StreamingRPA3Writer(rpa_path) as rpa:
            rpa.add_bytes("images/bg/bg_01a.webp", data)
            rpa.add_stream("audio/01.wav", zip_fp)
    """

    def __init__(self, rpa_path, key=RPA3_KEY):
        self.rpa_path = rpa_path
        self.tmp_path = rpa_path + ".tmp"
        self.key = int(key) & 0xFFFFFFFF
        self._fp = None
        self._index = {}
        self._closed = False
        self._aborted = False

        parent = os.path.dirname(self.rpa_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._fp = open(self.tmp_path, "wb")
        self._fp.write(_PLACEHOLDER)

    @property
    def entry_count(self):
        return len(self._index)

    def _prepare_entry(self, rel_path):
        if self._closed or self._aborted or self._fp is None:
            raise RuntimeError("StreamingRPA3Writer is already closed")
        arc = normalize_rpa_path(rel_path)
        if arc in self._index:
            raise ValueError(f"Duplicate RPA entry path: {arc!r}")
        return arc, self._fp.tell()

    def _record_entry(self, arc, offset, dlen):
        key = self.key
        self._index[arc] = [(offset ^ key, dlen ^ key, b"")]
        return dlen

    def add_bytes(self, rel_path, data):
        """Write an in-memory bytes/bytearray payload directly to the archive."""
        arc, offset = self._prepare_entry(rel_path)
        self._fp.write(data)
        return self._record_entry(arc, offset, self._fp.tell() - offset)

    def add_stream(self, rel_path, fileobj, max_bytes=None, chunk_size=_DEFAULT_CHUNK,
                   cancel_cb=None, progress_cb=None):
        """
        Stream from an open readable binary file object directly into the archive.
        If max_bytes is provided, reads at most max_bytes bytes.
        """
        arc, offset = self._prepare_entry(rel_path)
        remaining = None if max_bytes is None else int(max_bytes)
        written = 0
        while True:
            if cancel_cb is not None:
                cancel_cb()
            to_read = chunk_size if remaining is None else min(chunk_size, remaining)
            if to_read <= 0:
                break
            chunk = fileobj.read(to_read)
            if not chunk:
                break
            self._fp.write(chunk)
            clen = len(chunk)
            written += clen
            if remaining is not None:
                remaining -= clen
            if progress_cb is not None:
                progress_cb(clen)
        return self._record_entry(arc, offset, written)

    def add_file(self, rel_path, disk_path, chunk_size=_DEFAULT_CHUNK,
                 cancel_cb=None, progress_cb=None):
        """Stream an on-disk file directly into the archive."""
        with open(disk_path, "rb") as sf:
            return self.add_stream(
                rel_path,
                sf,
                chunk_size=chunk_size,
                cancel_cb=cancel_cb,
                progress_cb=progress_cb,
            )

    def close(self):
        """Write deterministic sorted RPA-3.0 index, patch header, and atomically rename."""
        if self._closed or self._aborted:
            return len(self._index)
        self._closed = True
        try:
            index_offset = self._fp.tell()
            sorted_index = {k: self._index[k] for k in sorted(self._index.keys())}
            self._fp.write(zlib.compress(pickle.dumps(sorted_index, protocol=2), level=6))

            header = f"RPA-3.0 {index_offset:016x} {self.key:08x}\n".encode("ascii")
            if len(header) != len(_PLACEHOLDER):
                raise RuntimeError(f"Unexpected RPA-3.0 header length: {len(header)}")
            self._fp.seek(0)
            self._fp.write(header)
            self._fp.flush()
            self._fp.close()
            self._fp = None
            os.replace(self.tmp_path, self.rpa_path)
            return len(self._index)
        except Exception:
            self.abort()
            raise

    def abort(self):
        """Close and remove the temporary file on error or cancellation."""
        self._aborted = True
        if self._fp is not None:
            try:
                self._fp.close()
            except OSError:
                pass
            self._fp = None
        if os.path.exists(self.tmp_path):
            try:
                os.remove(self.tmp_path)
            except OSError:
                pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.abort()
            return False
        self.close()
        return False


def write_rpa3_archive(rpa_path, file_items, key=RPA3_KEY):
    """
    Write a standard Ren'Py RPA-3.0 archive from an iterable of
    (rel_posix_path, disk_path_or_bytes) sorted deterministically by path.
    """
    normalized = []
    seen = set()
    for rel_path, src in file_items:
        arc = normalize_rpa_path(rel_path)
        if arc in seen:
            raise ValueError(f"Duplicate RPA entry path: {arc!r}")
        seen.add(arc)
        normalized.append((arc, src))
    normalized.sort(key=lambda x: x[0])

    with StreamingRPA3Writer(rpa_path, key=key) as writer:
        for arc, src in normalized:
            if isinstance(src, (bytes, bytearray)):
                writer.add_bytes(arc, src)
            else:
                writer.add_file(arc, src, chunk_size=1 << 20)
        return writer.entry_count
