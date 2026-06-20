"""
Entry point for incoming video messages: validates the file, then shows
an inline keyboard so the user can pick an output audio format.
"""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import config
import database
from utils import human_size, sc

logger = logging.getLogger(__name__)

_FORMAT_LABELS = {
    "mp3": "MP3",
    "wav": "WAV",
    "aac": "AAC",
    "ogg": "OGG",
    "flac": "FLAC",
}


def _format_keyboard(token: str) -> InlineKeyboardMarkup:
    formats = config.SUPPORTED_OUTPUT_FORMATS
    buttons = [
        InlineKeyboardButton(_FORMAT_LABELS.get(fmt, fmt.upper()), callback_data=f"conv|{token}|{fmt}")
        for fmt in formats
    ]
    # 3 buttons per row, cancel on its own row at the bottom.
    rows = [buttons[i : i + 3] for i in range(0, len(buttons), 3)]
    rows.append([InlineKeyboardButton(sc("cancel"), callback_data=f"cancel|{token}")])
    return InlineKeyboardMarkup(rows)


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    user = update.effective_user

    video = message.video
    if video is None and message.document is not None:
        mime = (message.document.mime_type or "")
        if mime.startswith("video/"):
            video = message.document

    if video is None:
        await message.reply_text(sc("please send a valid video file."))
        return

    file_size = video.file_size or 0
    max_bytes = config.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size and file_size > max_bytes:
        await message.reply_text(
            sc("this file is too large.")
            + f" {sc('maximum allowed size is')} {config.MAX_FILE_SIZE_MB} MB, "
            + sc("yours is") + f" {human_size(file_size)}."
        )
        return

    await database.upsert_user(user.id, user.username or "", user.first_name or "")

    file_name = getattr(video, "file_name", None) or f"video_{video.file_unique_id}.mp4"
    token = video.file_unique_id

    pending = context.user_data.setdefault("pending_videos", {})
    pending[token] = {
        "file_id": video.file_id,
        "file_name": file_name,
        "file_size": file_size,
    }

    await message.reply_text(
        sc("choose an output audio format"),
        reply_markup=_format_keyboard(token),
    )
