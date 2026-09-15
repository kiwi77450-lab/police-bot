import logging
from datetime import datetime
import pytz
from telegram import Update, ChatPermissions, InputFile
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# 100% Guaranteed Bangladesh Timezone (BST)
BD_TZ = pytz.timezone("Asia/Dhaka")

async def unlock_chat(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    chat_id = job.chat_data.get("chat_id")
    if chat_id:
        try:
            await context.bot.set_chat_permissions(
                chat_id=chat_id,
                permissions=ChatPermissions(
                    can_send_messages=True,
                    can_send_media_messages=True,
                    can_send_other_messages=True,
                    can_add_web_page_previews=True
                )
            )
            # Clear old links for the fresh session
            context.bot_data["session_links"] = []
            
            await context.bot.send_message(
                chat_id=chat_id,
                text="✅ **DAILY ENGAGEMENT**\n\n🟢 **SESSION OPEN!**\n\nEngage. Drop a Reaction. 🔥\nSign Out."
            )
        except Exception as e:
            logging.error(f"Failed to unlock chat: {e}")

async def lock_chat(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    chat_id = job.chat_data.get("chat_id")
    if chat_id:
        try:
            # 1. Immediately lock the chat down to the exact second
            await context.bot.set_chat_permissions(
                chat_id=chat_id,
                permissions=ChatPermissions(can_send_messages=False)
            )
            
            # 2. Grab collected links
            if "session_links" not in context.bot_data:
                context.bot_data["session_links"] = []
            links = context.bot_data["session_links"]
            total_links = len(links)
            
            # 3. Create the links.txt file exactly matching your reference
            current_time_str = datetime.now(BD_TZ).strftime("%Y-%m-%d %H:%M:%S")
            file_content = f"Session Links | {current_time_str} | Total: {total_links} link\n\n"
            
            for idx, link in enumerate(links, 1):
                file_content += f"{idx}. {link}\n"
                
            filename = "links.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(file_content)
                
            # 4. Send the text message matching your screenshot layout
            await context.bot.send_message(
                chat_id=chat_id,
                text=(
                    "Police Agent closed the topic\n\n"
                    "🟢 **SESSION CLOSED** ✅\n\n"
                    "☑️ Engage. ☑️ Drop a Reaction. 🔥\n"
                    "Sign Out.\n\n"
                    f"📊 **Total Links:** {total_links}\n"
                    "⚠️ **3 Warnings = Mute/Ban**\n\n"
                    "Links available in the file above"
                )
            )
            
            # 5. Send the document file (links.txt)
            with open(filename, "rb") as f:
                await context.bot.send_document(
                    chat_id=chat_id,
                    document=InputFile(f, filename="links.txt"),
                    caption="📂 Collected Links File"
                )
                
        except Exception as e:
            logging.error(f"Failed to lock chat or send report: {e}")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    context.chat_data["chat_id"] = chat_id
    context.bot_data["session_links"] = []
    
    # Strictly Bangladesh Time Sessions (Open & Close after 40 mins)
    # 11:00 - 11:40, 15:00 - 15:40, 20:00 - 20:40, 00:00 - 00:40
    sessions = [
        ((11, 0), (11, 40)),
        ((15, 0), (15, 40)),
        ((20, 0), (20, 40)),
        ((0, 0), (0, 40))
    ]
    
    current_jobs = context.job_queue.get_jobs_by_name(str(chat_id))
    for j in current_jobs:
        j.schedule_removal()

    for (open_h, open_m), (close_h, close_m) in sessions:
        context.job_queue.run_daily(
            unlock_chat,
            time=datetime.now(BD_TZ).replace(hour=open_h, minute=open_m, second=0, microsecond=0).timetz(),
            chat_id=chat_id,
            name=str(chat_id)
        )
        context.job_queue.run_daily(
            lock_chat,
            time=datetime.now(BD_TZ).replace(hour=close_h, minute=close_m, second=0, microsecond=0).timetz(),
            chat_id=chat_id,
            name=str(chat_id)
        )

    await update.message.reply_text(
        "🤖 **Police Agent Activated Successfully (Bangladesh Time)**\n\n"
        "⏰ **Exact Schedule (BST):**\n"
        "• 11:00 AM – 11:40 AM\n"
        "• 03:00 PM – 03:40 PM\n"
        "• 08:00 PM – 08:40 PM\n"
        "• 12:00 AM – 12:40 AM\n\n"
        "✨ Auto lock, link counting, and `links.txt` delivery are fully active!"
    )

# Track links sent by users during active sessions
async def track_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message or not message.text:
        return
    
    if "http://" in message.text or "https://" in message.text or "t.me/" in message.text or "www." in message.text:
        if "session_links" not in context.bot_data:
            context.bot_data["session_links"] = []
            
        link_text = message.text.strip()
        if link_text not in context.bot_data["session_links"]:
            context.bot_data["session_links"].append(link_text)

def main():
    import os
    TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not TOKEN:
        raise ValueError("No TELEGRAM_BOT_TOKEN provided in environment variables!")

    app = ApplicationBuilder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), track_links))

    print("Bot is running with exact reference layout...")
    app.run_polling()

if __name__ == "__main__":
    main()
