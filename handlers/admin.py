"""
/stats shows a user their own usage. /admin shows bot-wide stats and is
restricted to the Telegram user IDs listed in the ADMIN_IDS env var.
"""

from telegram import Update
from telegram.ext import ContextTypes

import config
import database
from utils import sc


async def my_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    stats = await database.get_user_stats(user.id)
    count = stats.get("conversions_count", 0) if stats else 0

    await update.message.reply_text(
        sc("your total conversions") + f": {count}"
    )


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user.id not in config.ADMIN_IDS:
        await update.message.reply_text(sc("you are not authorized to use this command."))
        return

    stats = await database.get_global_stats()
    text = (
        sc("bot statistics") + "\n\n"
        + sc("total users") + f": {stats['total_users']}\n"
        + sc("successful conversions") + f": {stats['total_conversions']}\n"
        + sc("failed conversions") + f": {stats['total_failed']}"
    )
    await update.message.reply_text(text)
