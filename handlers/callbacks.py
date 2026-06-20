"""
Handles every inline keyboard button press: format selection, cancel,
and the help/about buttons shown under /start.
"""

import logging
import time

from telegram import InputFile, Update
from telegram.ext import ContextTypes

import config
import database
from apyhub_client import ApyHubError, extract_audio_from_video
from utils import cleanup_file, human_size, new_temp_path, sc

logger = logging.getLogger(__name__)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""

    if data == "show_help":
        from handlers.start import _help_text

        await query.answer()
        await query.message.reply_text(_help_text(), parse_mode="HTML")
        return

    if data == "show_about":
        from handlers.start import ABOUT_TEXT

        await query.answer()
        await query.message.reply_text(ABOUT_TEXT, parse_mode="HTML")
        return

    if data.startswith("cancel|"):
        token = data.split("|", 1)[1]
        context.user_data.get("pending_videos", {}).pop(token, None)
        await query.answer(sc("cancelled"))
        await query.edit_message_text(sc("conversion cancelled."))
        return

    if data.startswith("conv|"):
        _, token, output_format = data.split("|", 2)
        pending = context.user_data.get("pending_videos", {})
        video_info = pending.get(token)

        if not video_info:
            await query.answer(
                sc("this request has expired, please resend the video."),
                show_alert=True,
            )
            return

        await query.answer()
        pending.pop(token, None)
        await _run_conversion(query, context, video_info, output_format)
        return

    await query.answer()


async def _run_conversion(query, context, video_info: dict, output_format: str) -> None:
    user = query.from_user
    temp_video_path = new_temp_path(suffix=f"_{video_info['file_name']}")
    start_time = time.monotonic()

    try:
        await query.edit_message_text(sc("downloading your video..."))
        tg_file = await context.bot.get_file(video_info["file_id"])
        await tg_file.download_to_drive(temp_video_path)

        await query.edit_message_text(
            sc("converting to") + f" {output_format.upper()}"
            + sc("... this can take a moment for longer videos.")
        )

        base_name = video_info["file_name"].rsplit(".", 1)[0] or "audio"
        audio_bytes = await extract_audio_from_video(
            video_path=temp_video_path,
            output_format=output_format,
            apy_token=config.APYHUB_TOKEN,
            output_name=base_name,
            timeout=config.APYHUB_TIMEOUT,
        )
        duration_ms = int((time.monotonic() - start_time) * 1000)

        output_filename = f"{base_name}.{output_format}"
        await context.bot.send_audio(
            chat_id=query.message.chat_id,
            audio=InputFile(audio_bytes, filename=output_filename),
            filename=output_filename,
            caption=sc("converted to") + f" {output_format.upper()} • {human_size(len(audio_bytes))}",
        )

        await database.log_conversion(
            user_id=user.id,
            username=user.username or "",
            input_file_name=video_info["file_name"],
            input_file_size=video_info["file_size"],
            output_format=output_format,
            status="success",
            duration_ms=duration_ms,
        )

        try:
            await query.delete_message()
        except Exception:
            pass

    except ApyHubError as e:
        logger.warning(f"apyhub conversion failed for user {user.id}: {e}")
        await query.edit_message_text(sc("conversion failed") + f": {e}")
        await database.log_conversion(
            user_id=user.id,
            username=user.username or "",
            input_file_name=video_info["file_name"],
            input_file_size=video_info["file_size"],
            output_format=output_format,
            status="failed",
            error_message=str(e),
        )

    except Exception as e:  # noqa: BLE001 - last-resort safety net for users
        logger.exception(f"unexpected error converting video for user {user.id}")
        await query.edit_message_text(
            sc("something went wrong while converting your video. please try again.")
        )
        await database.log_conversion(
            user_id=user.id,
            username=user.username or "",
            input_file_name=video_info["file_name"],
            input_file_size=video_info["file_size"],
            output_format=output_format,
            status="failed",
            error_message=str(e),
        )

    finally:
        cleanup_file(temp_video_path)
