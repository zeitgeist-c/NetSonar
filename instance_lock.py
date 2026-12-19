"""Process-wide single-instance mutex for Windows."""

import ctypes
from ctypes import wintypes
import os

_ERROR_ALREADY_EXISTS = 183


class SingleInstanceLock:
    def __init__(self, name: str = "Local\\NetSonar-v05"):
        self.name = name
        self.handle = None

    def acquire(self) -> bool:
        if os.name != "nt":
            return True
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_mutex = kernel32.CreateMutexW
        create_mutex.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        create_mutex.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL

        handle = create_mutex(None, False, self.name)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == _ERROR_ALREADY_EXISTS:
            close_handle(handle)
            self.handle = None
            return False
        self.handle = handle
        return True

    def release(self):
        if self.handle and os.name == "nt":
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            close_handle = kernel32.CloseHandle
            close_handle.argtypes = [wintypes.HANDLE]
            close_handle.restype = wintypes.BOOL
            close_handle(self.handle)
            self.handle = None

    def __enter__(self):
        if not self.acquire():
            raise RuntimeError("NetSonar is already running")
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.release()
