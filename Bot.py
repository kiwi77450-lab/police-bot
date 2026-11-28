import asyncio
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReactionTypeEmoji
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters
from telegram.error import RetryAfter, TelegramError

BOT_TOKEN = "8872435106:AAHr-KbC_BVl4W3ArXa8G217DBMmpovj23g"
EMOJI = "🔥"
DELAY_SECONDS = 10

X_LINK_REGEX = re.compile(
    r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[A-Za-z0-9_]+/status/\d+",
    re.IGNORECASE,
)

reaction_queue: asyncio.Queue[tuple[int, int]] = asyncio.Queue()


# Dummy HTTP server so free cloud hosts keep the service alive
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running 24/7")

    def log_message(self, format, *args):
        pass


def start_health_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


def has_twitter_link(text: str | None) -> bool:
    if not text:
        return False
    return bool(X_LINK_REGEX.search(text))


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    if not msg or not msg.chat:
        return

    content = msg.text or msg.caption
    if not has_twitter_link(content):
        return

    await reaction_queue.put((msg.chat.id, msg.message_id))


async def reaction_worker(app) -> None:
    while True:
        chat_id, message_id = await reaction_queue.get()
        try:
            while True:
                try:
                    await app.bot.set_message_reaction(
                        chat_id=chat_id,
                        message_id=message_id,
                        reaction=[ReactionTypeEmoji(emoji=EMOJI)],
                    )
                    break
                except RetryAfter as exc:
                    await asyncio.sleep(exc.retry_after + 1)
                except TelegramError:
                    break
        finally:
            reaction_queue.task_done()
            await asyncio.sleep(DELAY_SECONDS)


async def on_startup(app) -> None:
    app.create_task(reaction_worker(app))


def main() -> None:
    threading.Thread(target=start_health_server, daemon=True).start()
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(on_startup).build()
    app.add_handler(MessageHandler((filters.TEXT | filters.CAPTION) & (~filters.COMMAND), handle_message))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
