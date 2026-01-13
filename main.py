import logging
import asyncio
import subprocess
import os
import psutil
import sys
import re
import time
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message, ReplyKeyboardMarkup, KeyboardButton
from aiohttp import web
import backoff

# --- CONFIGURATION ---
TOKEN = os.getenv("BOT_TOKEN", "7685377378:AAHaKHIgjd3O5b40vb8zmHhxMsxq8Awquq0")
ADMIN_ID = int(os.getenv("ADMIN_ID", 6899720377))
STORAGE_DIR = "user_files"
USERS_FILE = "bot_users.txt"
LOGS_DIR = "user_logs"

# Create directories
os.makedirs(LOGS_DIR, exist_ok=True)
os.makedirs(STORAGE_DIR, exist_ok=True)

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Global variables
bot_users = set()
running_processes = {}
user_steps = {}
start_time = datetime.now()

# ==========================================
# 🌐 KOYEB HEALTH CHECK SERVER (ZAROORI HAI)
# ==========================================
async def health_check(request):
    return web.Response(text="Bot is Running! 🚀", status=200)

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    # Koyeb default port 8000 ya 8080 use karta hai
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print(f"✅ Web Server Live on Port {port}")

# ==========================================
# ⚙️ BOT LOGIC
# ==========================================

def get_keyboard(is_admin=False):
    buttons = [
        [KeyboardButton(text="📤 Upload Script"), KeyboardButton(text="▶ Run Script")],
        [KeyboardButton(text="⏹ Stop Script"), KeyboardButton(text="📊 Stats")],
        [KeyboardButton(text="🏓 Ping")]
    ]
    if is_admin:
        buttons.append([KeyboardButton(text="👑 Admin Panel")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

@dp.message(CommandStart())
async def start(message: Message):
    user_id = message.from_user.id
    bot_users.add(user_id)
    await message.answer("🚀 Koyeb Cloud Hosting Bot Active!", reply_markup=get_keyboard(user_id == ADMIN_ID))

@dp.message(lambda m: m.text == "🏓 Ping")
async def ping(message: Message):
    await message.answer("🏓 Pong! Always Online on Koyeb!")

@dp.message(lambda m: m.text == "📤 Upload Script")
async def ask_file(message: Message):
    user_steps[message.from_user.id] = "upload"
    await message.answer("📁 Send me your .py file.")

@dp.message(lambda msg: msg.document and msg.document.file_name.endswith('.py'))
async def save_file(message: Message):
    user_id = message.from_user.id
    path = os.path.join(STORAGE_DIR, str(user_id))
    os.makedirs(path, exist_ok=True)
    await bot.download(message.document.file_id, os.path.join(path, message.document.file_name))
    await message.answer(f"✅ {message.document.file_name} Saved!")

@dp.message(lambda m: m.text == "▶ Run Script")
async def list_files(message: Message):
    user_id = message.from_user.id
    path = os.path.join(STORAGE_DIR, str(user_id))
    if not os.path.exists(path) or not os.listdir(path):
        return await message.answer("No files found.")
    
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"▶ {f}", callback_data=f"run_{f}")] for f in os.listdir(path)])
    await message.answer("Select to Run:", reply_markup=kb)

@dp.callback_query(lambda c: c.data.startswith("run_"))
async def run_it(callback: CallbackQuery):
    filename = callback.data.split("_")[1]
    user_id = callback.from_user.id
    user_dir = os.path.join(STORAGE_DIR, str(user_id))
    
    # Running in background
    proc = subprocess.Popen([sys.executable, filename], cwd=user_dir)
    running_processes.setdefault(user_id, {})[filename] = proc
    await callback.message.answer(f"🚀 Started {filename}")

@dp.message(lambda m: m.text == "⏹ Stop Script")
async def stop_list(message: Message):
    user_id = message.from_user.id
    if user_id not in running_processes or not running_processes[user_id]:
        return await message.answer("Nothing running.")
    
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"⏹ {f}", callback_data=f"stop_{f}")] for f in running_processes[user_id].keys()])
    await message.answer("Select to Stop:", reply_markup=kb)

@dp.callback_query(lambda c: c.data.startswith("stop_"))
async def stop_it(callback: CallbackQuery):
    filename = callback.data.split("_")[1]
    user_id = callback.from_user.id
    if user_id in running_processes and filename in running_processes[user_id]:
        running_processes[user_id][filename].terminate()
        del running_processes[user_id][filename]
        await callback.message.answer(f"⏹ Stopped {filename}")

@dp.message(lambda m: m.text == "📊 Stats")
async def show_stats(message: Message):
    await message.answer(f"📊 System: Koyeb Free Tier\nActive Users: {len(bot_users)}\nRunning Scripts: {sum(len(v) for v in running_processes.values())}")

# ==========================================
# 🚀 EXECUTION
# ==========================================
async def main():
    await asyncio.gather(
        start_web_server(),
        dp.start_polling(bot)
    )

if __name__ == "__main__":
    asyncio.run(main())
