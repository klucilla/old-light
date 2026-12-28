"""Reads a file from the disk itself, and not from the copy that Windows keeps in memory.

This computer has handed back files from memory with one bit changed, while the disk was right. A second reading through
Windows would get the same wrong copy. The idea and most of the code come from modules/asteroids/asteroids/disk.py.
"""
import ctypes
import itertools
import mmap
import os
import sys
from pathlib import Path

PAGE = 4096
COUNT = itertools.count()


def disk(file: Path) -> bytes:
    return straight(file) if sys.platform == "win32" else file.read_bytes()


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
    whole = (size // PAGE + 1) * PAGE
    handle = k.CreateFileW(str(file), 0x80000000, 3, None, 3, 0x20000000, None)  # read, others may read and write, must exist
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
        if got.value < size:  # a table that another run is writing can have grown
            raise OSError(f"{file.name}: read {got.value} of {size} bytes")
        return page[:size]
    finally:
        k.CloseHandle(handle)
        page.close()


def through(data: bytes, folder: Path) -> bytes:
    """Writes to the disk, reads it back from there, and deletes the file."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{os.getpid()}-{next(COUNT)}.part"
    try:
        with path.open("wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        return disk(path)
    finally:
        path.unlink(missing_ok=True)
