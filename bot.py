import discord
import requests
import asyncio
import os
import json
from datetime import datetime
from flask import Flask
from threading import Thread

# --------- تنظیمات (Secrets تو Replit) ---------
# حتماً این مقادیر رو تو Secrets Replit بذار
# DISCORD_TOKEN = توکن ربات
# DISCORD_CHANNEL_ID = آی‌دی کانالی که پیام‌ها بره

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID"))
DATA_FILE = "monitor_data.json"

# --------- URL ربات خودت برای Self Ping ---------
SELF_URL = "https://3e112ff2-38d0-4966-a383-f9b47214a037-00-1ox6ulgcwk5dd.janeway.replit.dev/"


# --------- بارگذاری و ذخیره داده‌ها ---------
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


def add_monitored_username(username):
    data = load_data()
    if username not in data:
        data[username] = {"start_time": str(datetime.now()), "active": False}
        save_data(data)


def mark_active(username):
    data = load_data()
    if username in data:
        data[username]["active"] = True
        save_data(data)


# --------- چک کردن پیج اینستاگرام ---------
def check_instagram_account(username):
    url = f"https://www.instagram.com/{username}/"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error checking Instagram: {e}")
        return False


# --------- کلاینت دیسکورد ---------
intents = discord.Intents.default()
client = discord.Client(intents=intents)


# --------- مانیتورینگ یوزرنیم ---------
async def monitor_user(username):
    channel = client.get_channel(CHANNEL_ID)
    while True:
        data = load_data()
        if username not in data or data[username]["active"]:
            break
        if check_instagram_account(username):
            await channel.send(f"✅ Account Reactivated: @{username}")
            mark_active(username)
            break
        await asyncio.sleep(60)  # هر ۱ دقیقه


# --------- رویداد آماده شدن ربات ---------
@client.event
async def on_ready():
    print(f"✅ Bot is online as {client.user}")
    # ادامه مانیتورینگ یوزرنیم‌هایی که قبلاً داده شده‌اند
    data = load_data()
    for username, info in data.items():
        if not info["active"]:
            asyncio.create_task(monitor_user(username))
    # شروع Self Ping داخلی برای Keep Alive
    asyncio.create_task(self_ping())


# --------- دریافت پیام‌ها ---------
@client.event
async def on_message(message):
    if message.author == client.user:
        return

    if message.content.startswith("!monitor"):
        try:
            username = message.content.split()[1]
        except IndexError:
            await message.channel.send(
                "⚠️ لطفاً یوزرنیم بدید\nمثال: `!monitor someusername`")
            return

        add_monitored_username(username)
        await message.channel.send(
            f"📡 Monitoring started for @{username}... I will notify you once it gets reactivated ✅"
        )
        asyncio.create_task(monitor_user(username))


# --------- وب‌سرور Flask برای Keep Alive ---------
app = Flask('')


@app.route('/')
def home():
    return "ربات آنلاین است!"


def run_webserver():
    app.run(host='0.0.0.0', port=8080)


Thread(target=run_webserver).start()


# --------- Self Ping داخلی برای جلوگیری از Idle شدن Replit ---------
async def self_ping():
    while True:
        try:
            requests.get(SELF_URL)
            print("✅ Self Ping sent")
        except Exception as e:
            print(f"❌ Ping error: {e}")
        await asyncio.sleep(300)  # هر ۵ دقیقه


# --------- اجرای ربات ---------
client.run(DISCORD_TOKEN)
