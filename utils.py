"""
Small shared helpers: unicode small-caps text styling, file size formatting,
and temp file management.
"""

import os
import tempfile
import uuid

_SMALL_CAPS_MAP = {
    "a": "\u1d00", "b": "\u0299", "c": "\u1d04", "d": "\u1d05", "e": "\u1d07",
    "f": "\ua730", "g": "\u0262", "h": "\u029c", "i": "\u026a", "j": "\u1d0a",
    "k": "\u1d0b", "l": "\u029f", "m": "\u1d0d", "n": "\u0274", "o": "\u1d0f",
    "p": "\u1d18", "q": "\u01ea", "r": "\u0280", "s": "\ua731", "t": "\u1d1b",
    "u": "\u1d1c", "v": "\u1d20", "w": "\u1d21", "x": "x",       "y": "\u028f",
    "z": "\u1d22",
}


def sc(text: str) -> str:
    """Convert ASCII letters in `text` to unicode small-caps glyphs.
    Numbers, punctuation, and emoji (there shouldn't be any) pass through unchanged.
    """
    out = []
    for ch in text:
        if ch.isalpha() and ch.lower() in _SMALL_CAPS_MAP:
            out.append(_SMALL_CAPS_MAP[ch.lower()])
        else:
            out.append(ch)
    return "".join(out)


def human_size(num_bytes: int) -> str:
    """Render a byte count as a short human-readable string, e.g. '3.4 MB'."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024.0 or unit == "GB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def new_temp_path(suffix: str = "") -> str:
    """Build a collision-free path inside the system temp directory."""
    safe_suffix = "".join(c for c in suffix if c.isalnum() or c in "._-")[-80:]
    return os.path.join(tempfile.gettempdir(), f"{uuid.uuid4().hex}{safe_suffix}")


def cleanup_file(path: str) -> None:
    """Best-effort removal of a temp file. Never raises."""
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
