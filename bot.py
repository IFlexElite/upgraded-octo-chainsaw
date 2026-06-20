"""
Video → Audio Telegram bot.

Conversion is powered by ApyHub's Extract Audio from Video API.
Usage stats and conversion logs are stored in MongoDB.

Run locally:
    pip install -r requirements.txt
    cp .env.example .env   # then fill in BOT_TOKEN, APYHUB_TOKEN, MONGO_URI
    python bot.py
"""

import asyncio
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

import config
import database
from handlers.admin import admin_stats, my_stats
from handlers.callbacks import handle_callback
from handlers.convert import handle_video
from handlers.start import help_command, start

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


class _HealthHandler(BaseHTTPRequestHandler):
    """Minimal /health endpoint so Render (and similar PaaS) treat the
    process as a healthy web service. Railway's worker deploys don't need
    this, but it's harmless to run alongside polling either way."""

    def do_GET(self):  # noqa: N802 - required name by BaseHTTPRequestHandler
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):  # noqa: A002 - silence default logging
        return


def _start_health_server() -> None:
    try:
        server = HTTPServer(("0.0.0.0", config.PORT), _HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        logger.info(f"health server listening on port {config.PORT}")
    except OSError as e:
        logger.warning(f"could not start health server on port {config.PORT}: {e}")


def main() -> None:
    config.validate()
    database.init_db()
    _start_health_server()

    if not asyncio.run(database.ping()):
        logger.warning("could not reach mongodb at startup, will keep retrying on use")

    application = Application.builder().token(config.BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", my_stats))
    application.add_handler(CommandHandler("admin", admin_stats))
    application.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))
    application.add_handler(CallbackQueryHandler(handle_callback))

    logger.info("bot started, polling for updates...")
    application.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
