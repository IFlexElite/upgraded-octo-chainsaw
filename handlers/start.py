"""
/start and /help commands.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import config
import database
from utils import sc

WELCOME_TEXT = (
    sc("video to audio converter") + "\n\n"
    + sc("send me any video and i will extract the audio for you.") + "\n\n"
    + sc("supported output formats") + ": <code>MP3</code> "
    "<code>WAV</code> <code>AAC</code> <code>OGG</code> <code>FLAC</code>\n\n"
    + sc("just send a video to get started.")
)

ABOUT_TEXT = (
    sc("video to audio converter bot") + "\n\n"
    + sc("audio extraction is powered by the apyhub api.") + "\n"
    + sc("built with python-telegram-bot and mongodb.")
)


def _help_text() -> str:
    return (
        sc("how to use") + "\n\n"
        + sc("1. send a video file") + f" ({sc('max')} {config.MAX_FILE_SIZE_MB} MB)\n"
        + sc("2. choose an output audio format") + "\n"
        + sc("3. wait while the bot converts your video") + "\n"
        + sc("4. receive your audio file back") + "\n\n"
        + sc("commands") + "\n"
        "<code>/start</code> - " + sc("restart the bot") + "\n"
        "<code>/help</code> - " + sc("show this message") + "\n"
        "<code>/stats</code> - " + sc("show your personal usage stats")
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await database.upsert_user(user.id, user.username or "", user.first_name or "")

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(sc("help"), callback_data="show_help"),
                InlineKeyboardButton(sc("about"), callback_data="show_about"),
            ]
        ]
    )
    await update.message.reply_text(WELCOME_TEXT, reply_markup=keyboard, parse_mode="HTML")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(_help_text(), parse_mode="HTML")
