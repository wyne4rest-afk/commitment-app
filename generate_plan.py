import json
from datetime import date, timedelta
from pathlib import Path
import keyring
from google import genai

HERE = Path(__file__).parent
PLAN = HERE / "plan.json"


def read(name):
    path = HERE / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


old_plan = read("plan.json")
progress, ratings = read("progress.json"), read("ratings.json")
since = max(date.fromtimestamp(PLAN.stat().st_mtime),
            date.today() - timedelta(days=6)).isoformat()

history = []
for day in sorted(set(progress) | set(ratings)):
    if day >= since:
        done = progress.get(day, {}).get("done", [])
        history.append({"date": day, "rating": ratings.get(day, "not rated"),
                        "finished": [s["title"] for i, s in enumerate(old_plan) if i in done]})

previous = [{"title": s["title"], "instructions": s.get("instructions", s["source"]),
             "seconds": s["seconds"]} for s in old_plan]

prompt = f"""Make a 15-minute beginner guitar practice plan.
Previous plan: {json.dumps(previous)}
Practice history with the player's rating of each day: {json.dumps(history)}
If mostly easy, raise the difficulty slightly. If mostly hard, simplify.
If there is little history, keep the level the same. Add at most one new idea.
Return a JSON list. Each item has "title", "type" (always "text"),
"source" (short instructions) and "seconds". The seconds must total 900."""

client = genai.Client(api_key=keyring.get_password("commitment-app", "gemini"))
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config={"response_mime_type": "application/json"},
)
steps = json.loads(response.text)
assert steps and all({"title", "type", "source", "seconds"} <= s.keys() for s in steps)

(HERE / "plan_backup.json").write_text(json.dumps(old_plan, indent=2), encoding="utf-8")
PLAN.write_text(json.dumps(steps, indent=2), encoding="utf-8")
print("Saved", len(steps), "steps")
