"""Reads a file from the disk itself, and keeps the sum of every file read. Written by luz-4 for modules/asteroids, copied as it was.

This computer has handed back files from memory with one bit changed, while the disk was right. A second reading through Windows would get the same
copy from the same memory, so here Windows is told to leave its memory of files out of it.
"""

import ctypes
import hashlib
import mmap
import sys
from pathlib import Path

SUMS: dict[str, str] = {}  # file name: sum of what this run read


def disk(file: Path) -> bytes:
    data = straight(file) if sys.platform == "win32" else file.read_bytes()
    seen = hashlib.sha256(data).hexdigest()
    if SUMS.setdefault(file.name, seen) != seen:
        raise RuntimeError(f"{file.name} was read twice and the two are not the same")
    return data


def straight(file: Path) -> bytes:
    """Windows: FILE_FLAG_NO_BUFFERING, which wants whole pages, in memory that begins at a page."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.restype = ctypes.c_void_p
    k.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    k.ReadFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    size = file.stat().st_size
    if not size:
        return b""
    whole = (size // 4096 + 1) * 4096
    handle = k.CreateFileW(str(file), 0x80000000, 1, None, 3, 0x20000000, None)  # read, others may read too, must exist
    if handle in (None, ctypes.c_void_p(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    page = mmap.mmap(-1, whole)
    try:
        view = (ctypes.c_char * whole).from_buffer(page)
        got = ctypes.c_uint32()
        ok = k.ReadFile(handle, view, whole, ctypes.byref(got), None)
        error = ctypes.get_last_error()
        del view
        if not ok:
            raise ctypes.WinError(error)
        if got.value != size:
            raise OSError(f"{file.name}: read {got.value} of {size} bytes")
        return page[:size]
    finally:
        k.CloseHandle(handle)
        page.close()
