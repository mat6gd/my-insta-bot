import logging
import os
import re
from pathlib import Path
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import instaloader

# کانفیگ لاگ
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# --- مقادیر خود را اینجا وارد کنید ---
# 🚨🚨🚨 لطفا این توکن را باطل و تعویض کنید!
BOT_TOKEN = '8048541822:AAGAsiA363RRPKuZpIEjEqkEi3Jf0Ik5JlQ' 
INSTA_USERNAME = 'usal.overir' # همان حسابی که گرم کردید
INSTA_PASSWORD = '@Matin1387'
# ------------------------------------

# ساخت یک نمونه از Instaloader
L = instaloader.Instaloader(
    download_videos=True,
    download_pictures=False,
    download_video_thumbnails=False,
    download_geotags=False,
    download_comments=False,
    save_metadata=False,
    compress_json=False,
    post_metadata_txt_pattern=''
)

# --- بخش لاگین به اینستاگرام ---
SESSION_FILE = Path(f"./{INSTA_USERNAME}.session")

def perform_login():
    try:
        logging.info(f"Attempting a new login for {INSTA_USERNAME}...")
        L.login(INSTA_USERNAME, INSTA_PASSWORD)
        L.save_session_to_file(str(SESSION_FILE))
        logging.info(f"Session saved for {INSTA_USERNAME}")
        return True
    except Exception as e:
        logging.critical(f"FATAL: Instagram login failed: {e}")
        return False

try:
    if SESSION_FILE.exists():
        logging.info(f"Loading session for {INSTA_USERNAME} from file.")
        L.load_session_from_file(INSTA_USERNAME, str(SESSION_FILE))
    else:
        logging.info("Session file not found.")
        perform_login()
except Exception as e:
    logging.warning(f"Could not load session ({e}), attempting a new login.")
    perform_login()
# -----------------------------------

def extract_shortcode(url: str) -> str:
    match = re.search(r"/(reel|p|tv)/([^/]+)", url)
    if match:
        return match.group(2)
    return None

async def download_instagram_post(post_url: str):
    shortcode = extract_shortcode(post_url)
    if not shortcode:
        return None

    try:
        logging.info(f"Downloading post with shortcode: {shortcode}")
        post = instaloader.Post.from_shortcode(L.context, shortcode)
        target_dir = Path(shortcode)
        L.download_post(post, target=target_dir)
        
        for filename in os.listdir(target_dir):
            if filename.endswith('.mp4'):
                return str(target_dir / filename)
        return None
    except Exception as e:
        logging.error(f"Error in download_instagram_post: {e}")
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! لینک ریلز اینستاگرام رو بفرست تا ویدیوش رو برات دانلود کنم. 📥")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text and ('instagram.com/' in text):
        processing_message = await update.message.reply_text("...⏳ لطفاً صبر کنید")
        
        local_video_path = await download_instagram_post(text)
        
        if local_video_path:
            try:
                await processing_message.edit_text("...📤 در حال آپلود ویدیو")
                with open(local_video_path, 'rb') as video_file:
                    await update.message.reply_video(video_file, caption="✅ دانلود با موفقیت انجام شد.")
                await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=processing_message.message_id)
            except Exception as e:
                logging.error(f"Failed to send video: {e}")
                await processing_message.edit_text(f"❌ ارور در ارسال ویدیو: {e}")
            finally:
                if os.path.exists(local_video_path):
                    directory = Path(os.path.dirname(local_video_path))
                    for file in directory.iterdir(): os.remove(file)
                    os.rmdir(directory)
        else:
            await processing_message.edit_text("❌ دانلود ناموفق بود. یا لینک اشتباه است یا پست خصوصی (Private) است.")
    else:
        await update.message.reply_text("لطفاً یک لینک معتبر از اینستاگرام ارسال کنید.")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("ربات با موفقیت شروع به کار کرد...")
    app.run_polling()

if __name__ == '__main__':
    main()
