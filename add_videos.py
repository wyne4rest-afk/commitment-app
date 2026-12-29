import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import keyring

PLAN = Path(__file__).with_name("plan.json")
KEY = keyring.get_password("commitment-app", "youtube")
if not KEY:
    raise SystemExit("No YouTube API key saved yet.")


def find_video(query):
    params = urlencode({
        "part": "snippet", "q": query, "type": "video", "maxResults": 1,
        "videoEmbeddable": "true", "videoSyndicated": "true",
        "videoDuration": "short", "safeSearch": "strict",
    })
    request = Request(f"https://www.googleapis.com/youtube/v3/search?{params}",
                      headers={"X-goog-api-key": KEY})
    with urlopen(request, timeout=30) as response:
        items = json.load(response)["items"]
    return items[0] if items else None


steps = json.loads(PLAN.read_text(encoding="utf-8"))
old_times = PLAN.stat().st_atime, PLAN.stat().st_mtime

for step in steps:
    if step["type"] != "text":
        continue
    video = find_video(f"beginner guitar {step['title']}")
    if video:
        step["instructions"] = step["source"]
        step["type"] = "video"
        step["source"] = video["id"]["videoId"]
        print(step["title"], "->", video["snippet"]["title"])

PLAN.write_text(json.dumps(steps, indent=2), encoding="utf-8")
os.utime(PLAN, old_times)  # keep the plan date for generate_plan.py
