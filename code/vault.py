"""Keeps a secret in Windows' Credential Manager, under a name like "Chel/Google". Only this Windows user can read it.

The secret is never in a file of hers. You can see the name (not the secret) in Control Panel, Credential Manager,
Windows Credentials, and delete it there too."""

import ctypes
from ctypes import wintypes

GENERIC = 1  # CRED_TYPE_GENERIC
LOCAL_MACHINE = 2  # CRED_PERSIST_LOCAL_MACHINE: kept on this PC, also after a restart


class Credential(ctypes.Structure):  # Windows' CREDENTIALW
    _fields_ = [("flags", wintypes.DWORD), ("type", wintypes.DWORD), ("name", wintypes.LPWSTR),
                ("comment", wintypes.LPWSTR), ("written", wintypes.FILETIME), ("size", wintypes.DWORD),
                ("blob", ctypes.POINTER(ctypes.c_ubyte)), ("persist", wintypes.DWORD), ("attribute_count", wintypes.DWORD),
                ("attributes", ctypes.c_void_p), ("alias", wintypes.LPWSTR), ("user", wintypes.LPWSTR)]


windows = ctypes.WinDLL("advapi32", use_last_error=True)
windows.CredWriteW.argtypes = [ctypes.POINTER(Credential), wintypes.DWORD]
windows.CredWriteW.restype = wintypes.BOOL
windows.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(Credential))]
windows.CredReadW.restype = wintypes.BOOL
windows.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
windows.CredDeleteW.restype = wintypes.BOOL
windows.CredFree.argtypes = [ctypes.c_void_p]
windows.CredFree.restype = None


def save(name, secret):
    """Keep the secret under this name. An old one with the same name is replaced."""
    data = secret.encode("utf-16-le")
    blob = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    credential = Credential(type=GENERIC, name=name, size=len(data), blob=blob, persist=LOCAL_MACHINE, user="Chel")
    if not windows.CredWriteW(ctypes.byref(credential), 0):
        raise ctypes.WinError(ctypes.get_last_error())


def load(name):
    """The secret kept under this name, or "" when there is none."""
    found = ctypes.POINTER(Credential)()
    if not windows.CredReadW(name, GENERIC, 0, ctypes.byref(found)):
        return ""
    try:
        return ctypes.string_at(found.contents.blob, found.contents.size).decode("utf-16-le")
    finally:
        windows.CredFree(found)


def forget(name):
    """Delete the secret kept under this name. Nothing happens when there is none."""
    windows.CredDeleteW(name, GENERIC, 0)
