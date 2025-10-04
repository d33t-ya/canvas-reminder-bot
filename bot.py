import discord
from discord.ext import tasks, commands
from ics import Calendar
import requests
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import random
import re
import json

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
ICS_URL = os.getenv("CANVAS_ICS_URL")
CLASS_KEYWORD = os.getenv("CLASS_KEYWORD")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

TZ = ZoneInfo("America/Los_Angeles")
ASSIGNMENTS_FILE = "assignments_seen.json"

ENCOURAGEMENTS = [
    "You're crushing it! Keep up the great focus on BIS 421 A! 💪",
    "Almost there! That research paper is going to shine! ✨",
    "One step at a time—you're handling your assignments like a pro! 🚀",
    "Keep it up! That discussion board post will be fantastic! 🌟",
    "Don't stress! Your hard work on this project is paying off! 😊",
    "Nice work! Every completed assignment gets you closer to your goals! 📚",
    "You're doing amazing! Keep your momentum going! 💡",
    "Focus and persistence! That draft is looking strong! 📝"
]

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# Track notifications
weekly_sent_weeks = set()
daily_sent_dates = set()
seen_assignments = set()

# Load seen assignments from file
if os.path.exists(ASSIGNMENTS_FILE):
    with open(ASSIGNMENTS_FILE, "r") as f:
        seen_assignments = set(json.load(f))

def save_seen_assignments():
    with open(ASSIGNMENTS_FILE, "w") as f:
        json.dump(list(seen_assignments), f)

def extract_canvas_link(event):
    if hasattr(event, "url") and event.url:
        return event.url
    if event.description:
        urls = re.findall(r"https?://\S+", event.description)
        for url in urls:
            if "/assignments/" in url:
                return url
    return None

def parse_calendar():
    response = requests.get(ICS_URL)
    response.raise_for_status()
    calendar = Calendar(response.text)
    now = datetime.now(TZ)
    events = []

    for event in calendar.events:
        if CLASS_KEYWORD in event.name and event.begin and event.begin.datetime >= now:
            link = extract_canvas_link(event)
            due_time = event.begin.datetime.astimezone(TZ)
            events.append({
                "name": event.name,
                "due_time": due_time,
                "link": link
            })
    return events

def get_week_range(date):
    saturday = date + timedelta((5 - date.weekday()) % 7)
    friday = saturday + timedelta(days=6)
    return saturday, friday

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    weekly_summary.start()
    daily_reminder.start()
    new_assignment_check.start()

# Optimized weekly summary (Saturday)
@tasks.loop(minutes=1)
async def weekly_summary():
    now = datetime.now(TZ)
    today = now.date()

    # Only send once per week
    if today.weekday() != 5 or today in weekly_sent_weeks:
        return

    channel = bot.get_channel(CHANNEL_ID)
    if not channel:
        return

    week_start, week_end = get_week_range(today)
    events = parse_calendar()
    week_events = [e for e in events if week_start <= e["due_time"].date() <= week_end]

    if week_events:
        message = f"**@everyone 📅 Weekly Assignments for {CLASS_KEYWORD} ({week_start} → {week_end}):**\n"
        for e in sorted(week_events, key=lambda x: x["due_time"]):
            due_str = e["due_time"].strftime("%m/%d/%Y %I:%M %p %Z")
            if e["link"]:
                message += f"- [{e['name']}]({e['link']}) → due {due_str}\n"
            else:
                message += f"- {e['name']} → due {due_str}\n"
        message += f"\n💡 {random.choice(ENCOURAGEMENTS)}"
        await channel.send(message)
    weekly_sent_weeks.add(today)

# Optimized daily reminders
@tasks.loop(minutes=1)
async def daily_reminder():
    now = datetime.now(TZ)
    today = now.date()

    # Only send once per day
    if today in daily_sent_dates:
        return

    channel = bot.get_channel(CHANNEL_ID)
    if not channel:
        return

    events = parse_calendar()
    today_events = [e for e in events if e["due_time"].date() == today]

    for e in today_events:
        due_str = e["due_time"].strftime("%m/%d/%Y %I:%M %p %Z")
        if e["link"]:
            message = f"**@everyone ⏰ Reminder:** [{e['name']}]({e['link']}) is due TODAY at {due_str}!\n💡 {random.choice(ENCOURAGEMENTS)}"
        else:
            message = f"**@everyone ⏰ Reminder:** {e['name']} is due TODAY at {due_str}!\n💡 {random.choice(ENCOURAGEMENTS)}"
        await channel.send(message)

    daily_sent_dates.add(today)

# Optimized new assignment notifications
@tasks.loop(minutes=30)
async def new_assignment_check():
    channel = bot.get_channel(CHANNEL_ID)
    if not channel:
        return

    events = parse_calendar()
    for e in events:
        assignment_id = f"{e['name']}-{e['due_time']}"
        if assignment_id not in seen_assignments:
            due_str = e["due_time"].strftime("%m/%d/%Y %I:%M %p %Z")
            if e["link"]:
                message = f"**@everyone 🆕 New Assignment Added:** [{e['name']}]({e['link']}) → due {due_str}\n💡 {random.choice(ENCOURAGEMENTS)}"
            else:
                message = f"**@everyone 🆕 New Assignment Added:** {e['name']} → due {due_str}\n💡 {random.choice(ENCOURAGEMENTS)}"
            await channel.send(message)
            seen_assignments.add(assignment_id)
            save_seen_assignments()

bot.run(TOKEN)
