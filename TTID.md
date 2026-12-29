# TTID: Commitment App

A guided 15-minute guitar practice app for Windows. Gemini writes the plan, YouTube supplies the videos, and the app walks through each step on a timer.

## Files

| File | What it does | Needs a key? |
|---|---|---|
| `app.py` | Shows the practice session | No |
| `plan.json` | The current practice plan | No |
| `generate_plan.py` | Asks Gemini for a new plan based on your progress | Gemini |
| `add_videos.py` | Finds a YouTube video for each text step | YouTube |
| `progress.json` | Created by the app: finished steps by date | No |
| `plan_backup.json` | Created by `generate_plan.py`: the previous plan | No |

Keep all of these in the same `commitment-app` folder.

## One-time setup

### 1. Get a Gemini API key
1. Go to https://aistudio.google.com and sign in.
2. Click **Get API key**, then **Create API key**.
3. Copy the key. Leave billing off to stay on the free tier.

### 2. Install Python
1. Download it from https://www.python.org/downloads/ and run the installer.
2. Open a new CMD window and check it with `python --version`.

### 3. Install the libraries
```
python -m pip install google-genai keyring PySide6
```
A warning that some `pyside6-*.exe` scripts are not on PATH can be ignored.

### 4. Save the Gemini key
Type `python`, then at `>>>` run these one at a time:
```python
import keyring
keyring.set_password("commitment-app", "gemini", input("Gemini key: ").strip())
```
Right-click to paste the key at the `Gemini key:` prompt and press Enter. Then type `exit()` and `cls`.

The key is stored in Windows Credential Manager, so it works from any folder under your Windows account. If you ever set a `GEMINI_API_KEY` environment variable, delete it.

### 5. Test the Gemini key
Run `python test.py` from the folder where you saved it. A guitar warm-up means it works.

### 6. Set up the app
Put `app.py`, `plan.json` and `generate_plan.py` in the `commitment-app` folder, then run `python app.py`.

### 7. Get a YouTube API key
1. Go to https://console.cloud.google.com and choose or create a project.
2. Click **View all APIs**, open **YouTube Data API v3** and click **Enable**.
3. Create a credential for **YouTube Data API v3** and choose **Public data**.
4. Set **API restrictions** to **YouTube Data API v3** only.
5. Leave **Application restrictions** on **None**, save, and copy the key.

### 8. Save the YouTube key
Type `python`, then run:
```python
import keyring
keyring.set_password("commitment-app", "youtube", input("YouTube key: ").strip())
```
Paste the key at the prompt, press Enter, then type `exit()` and `cls`.

### 9. Add videos
Put `add_videos.py` and the newest `app.py` in the folder, then run:
```
python add_videos.py
python app.py
```

## Daily and weekly routine
Run `python launcher.py` (or `start.bat`).
- Each day: click **Continue this week**, then **Start**. Rate the session when it ends.
- About once a week: click **Next week**. It runs `generate_plan.py` and `add_videos.py` for you.

## Troubleshooting

| Problem | Fix |
|---|---|
| `can't open file ... python` | `python` was typed twice |
| `keyring` commands fail in CMD | Type `python` first and wait for `>>>` |
| `No API key was provided` | Save the key again using the exact names above |
| `503 UNAVAILABLE` | The model is busy. Wait, or use `gemini-3.5-flash-lite` |
| `429` | You hit a rate limit. Try again later |
| Poor or broken video | Paste another YouTube link into that step's `source` in `plan.json` |

## Key safety
- Never put a key in your code, a screenshot, a chat or GitHub.
- If a key leaks, delete it and create a new one.

## Not done yet
- Opening at startup: see the section below.

## Launcher (added, not yet run on my PC)
1. Replace `app.py` with the newest one and add `launcher.py` to the folder.
2. Run `python launcher.py`.
3. **Continue this week** practises the current plan. **Next week** makes a new plan and adds videos. **Previous week** replays the last saved week.
4. Steps that finish on the timer are logged in `PROGRESS.md`.
5. Added videos with `add_videos.py`; they work.
6. New `app.py`: one 15-minute clock for the whole session. **Done, next** logs a step.
7. Fixed the session at 15 minutes.
8. New `app.py`: when the session ends, it writes a summary to `PROGRESS.md` and closes.

## Open the app when Windows starts
1. Put `start.bat` in the `commitment-app` folder, next to `launcher.py`.
2. Double-click it to check that the launcher opens. If it doesn't, change `pythonw` to `pyw` in the file.
3. Press **Win + R**, type `shell:startup` and press Enter.
4. Right-click `start.bat`, choose **Show more options > Create shortcut**, and move the shortcut into the Startup folder.
5. Restart the PC to check it. To turn this off, delete the shortcut.
9. Added a practice calendar (in the launcher) and an Easy / Okay / Hard rating after each session. Replaced `app.py`, `launcher.py` and `generate_plan.py`. `generate_plan.py` now reads `ratings.json` and no longer asks how it felt.
10. New `launcher.py`: **Continue this week** adds missing videos before opening.
