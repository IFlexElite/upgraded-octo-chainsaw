"""
Central configuration loaded from environment variables.
Copy .env.example to .env and fill in the values before running the bot.
"""

import os

from dotenv import load_dotenv

load_dotenv()


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_int_list(name: str) -> list:
    raw = os.getenv(name, "")
    result = []
    for chunk in raw.split(","):
        chunk = chunk.strip()
        if chunk.isdigit():
            result.append(int(chunk))
    return result


# --- Required ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
APYHUB_TOKEN = os.getenv("APYHUB_TOKEN", "").strip()
MONGO_URI = os.getenv("MONGO_URI", "").strip()

# --- Optional ---
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "apyhub_bot").strip() or "apyhub_bot"
ADMIN_IDS = _get_int_list("ADMIN_IDS")
MAX_FILE_SIZE_MB = _get_int("MAX_FILE_SIZE_MB", 20)
APYHUB_TIMEOUT = _get_int("APYHUB_TIMEOUT", 120)
PORT = _get_int("PORT", 8080)

# Output formats exposed to the user, in the order the buttons are shown.
SUPPORTED_OUTPUT_FORMATS = ("mp3", "wav", "aac", "ogg", "flac")


def validate() -> None:
    """Raise a clear error before startup if required configuration is missing."""
    missing = []
    if not BOT_TOKEN:
        missing.append("BOT_TOKEN")
    if not APYHUB_TOKEN:
        missing.append("APYHUB_TOKEN")
    if not MONGO_URI:
        missing.append("MONGO_URI")

    if missing:
        raise RuntimeError(
            "missing required environment variable(s): "
            + ", ".join(missing)
            + ". copy .env.example to .env and fill them in."
        )
