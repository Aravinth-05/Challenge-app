# Challenge Board

A friends' daily-challenge app: everyone answers the same daily yes/no poll
("Did I smoke?", "Did I go to gym?", "Did I track calories?"), and the app
tracks streaks - one per question plus a master streak for perfect days -
with a leaderboard to see who is doing better.

## Quick start (any new machine)

**Windows** (Command Prompt or PowerShell):

```bat
git clone <your-repo-url> challenge-app
cd challenge-app
run.bat
```

**macOS / Linux:**

```bash
git clone <your-repo-url> challenge-app
cd challenge-app
./run.sh
```

The first run sets everything up automatically (virtualenv, dependencies,
frontend build, tests), then starts the app on http://localhost:8000. Later
runs start in a second or two. The first account you create becomes the owner.
(`setup.bat` / `./setup.sh` run the setup step on its own.)

**Prerequisites** - install these two once:

- Python 3.10+ from https://www.python.org/downloads/ (Windows: tick
  **"Add python.exe to PATH"** in the installer)
- Node.js 20+ LTS from https://nodejs.org

(macOS: `brew install python node`.) Nothing else is needed - no WSL.

Use another port: `PORT=9000 ./run.sh` (Windows: `set PORT=9000 && run.bat`).

**Windows firewall:** the first time you run it, Windows asks whether to allow
Python on the network. Choose "Private networks" if you want friends on your
Wi-Fi to reach it.

## How it works

- Every member answers the day's poll once per day (answers can be edited until IST midnight).
- Each question has a "good" answer direction (gym = Yes is good, smoke = No is good).
- **Question streak** - consecutive days you gave the good answer for that question.
- **Master streak** - consecutive days you answered every question and all answers were good.
- **Participation streak** - consecutive days you checked in at all.
- Today never breaks a streak while the day is still open: if you have not
  answered yet, your streak simply ends at yesterday.
- The first account is the **owner**: they manage the questions and the
  member cap (signup closes automatically when the group is full).

## What is and is not in git

Committed: source code, `requirements.txt` (pinned), `package-lock.json`, scripts.

Never committed (see `.gitignore`):

| Item | Why | On a new machine |
|---|---|---|
| `backend/venv/`, `frontend/node_modules/`, `frontend/dist/` | machine-specific | recreated on first run |
| `backend/challenge.db` | members, answers, password hashes | starts empty |
| `backend/secret.key` | signs login tokens | generated on first start |

### Moving your data to another laptop

To keep your members and streaks, copy these two files over (AirDrop, USB,
`scp`) into `backend/` on the new machine **before** the first `./run.sh`:

- `backend/challenge.db` - all members, streaks, questions, member cap
- `backend/secret.key` - keeps everyone's existing logins valid (skip it and
  people just sign in again)

Do not put these in a public git repo. If you want the database in git, use a
private repo and remove the two lines from `.gitignore`.

Only run the app on one machine at a time against a given database copy.

## Development

```bash
# terminal 1 - API with auto-reload
cd backend && ./venv/bin/uvicorn app.main:app --reload --port 8000
# terminal 2 - frontend with hot reload (proxies /api to :8000)
cd frontend && npm run dev          # http://localhost:5173

cd backend && ./venv/bin/python -m pytest tests -q    # streak-engine tests
```

## Hosting for friends

- Same Wi-Fi: the run script prints a `http://<your-ip>:8000` address to share.
- Keep the laptop awake while hosting: `caffeinate -dims` (macOS), or on
  Windows set Settings > System > Power > Sleep to "Never" while plugged in.
- Passwords travel over plain http on a local network. Fine at home; tell
  friends not to reuse a real password.

### Outside your home network (not set up yet)

```bash
# macOS: brew install cloudflared      Windows: winget install Cloudflare.cloudflared
cloudflared tunnel --url http://localhost:8000
```

This prints a temporary public `https://...trycloudflare.com` URL (it changes
each time). For a permanent URL, set up a named tunnel with a Cloudflare
account and a domain you own.
