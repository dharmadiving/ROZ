"""Authenticated import using the system Windows CNG provider."""
import ctypes as c


class AuthInfo(c.Structure):
    _fields_ = [
        ("size", c.c_ulong), ("version", c.c_ulong),
        ("nonce", c.c_void_p), ("nonce_size", c.c_ulong),
        ("aad", c.c_void_p), ("aad_size", c.c_ulong),
        ("tag", c.c_void_p), ("tag_size", c.c_ulong),
        ("context", c.c_void_p), ("context_size", c.c_ulong),
        ("aad_total", c.c_ulong), ("data_total", c.c_ulonglong),
        ("flags", c.c_ulong),
    ]


def open_sealed(key, nonce, sealed):
    if len(key) != 32 or len(nonce) != 12 or not 16 < len(sealed) <= 4194304:
        raise ValueError("Invalid encrypted record")
    # LOAD_LIBRARY_SEARCH_SYSTEM32. The input can never select a DLL or a function.
    api = c.WinDLL("bcrypt.dll", winmode=0x800)
    provider, handle = c.c_void_p(), c.c_void_p()
    output = c.create_string_buffer(len(sealed)-16)
    material = c.create_string_buffer(key)
    tag = c.create_string_buffer(sealed[-16:])
    iv = c.create_string_buffer(nonce)
    mode = c.create_unicode_buffer("ChainingModeGCM")
    result = c.c_ulong()
    info = AuthInfo(c.sizeof(AuthInfo), 1, c.addressof(iv), 12, None, 0, c.addressof(tag), 16)

    def check(status):
        if status != 0:
            raise ValueError("Cannot authenticate backup")

    try:
        check(api.BCryptOpenAlgorithmProvider(c.byref(provider), "AES", None, 0))
        check(api.BCryptSetProperty(provider, "ChainingMode", mode, c.sizeof(mode), 0))
        check(api.BCryptGenerateSymmetricKey(provider, c.byref(handle), None, 0, material, 32, 0))
        check(api.BCryptDecrypt(handle, sealed[:-16], len(output), c.byref(info), None, 0,
                                output, len(output), c.byref(result), 0))
        if result.value != len(output):
            raise ValueError("Incomplete backup")
        return output.raw
    finally:
        c.memset(material, 0, c.sizeof(material))
        c.memset(output, 0, len(output))
        if handle.value:
            api.BCryptDestroyKey(handle)
        if provider.value:
            api.BCryptCloseAlgorithmProvider(provider, 0)
