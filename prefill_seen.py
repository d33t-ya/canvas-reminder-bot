import requests, json, os
from ics import Calendar
from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
import os

load_dotenv()
ICS_URL = os.getenv("CANVAS_ICS_URL")
CLASS_KEYWORD = os.getenv("CLASS_KEYWORD")
TZ = ZoneInfo("America/Los_Angeles")
ASSIGNMENTS_FILE = "assignments_seen.json"

response = requests.get(ICS_URL)
calendar = Calendar(response.text)
seen = []

for event in calendar.events:
    if CLASS_KEYWORD in event.name and event.begin:
        due_time = event.begin.datetime.astimezone(TZ)
        seen.append(f"{event.name}-{due_time}")

with open(ASSIGNMENTS_FILE, "w") as f:
    json.dump(seen, f)

print("Pre-filled assignments_seen.json with current assignments")
