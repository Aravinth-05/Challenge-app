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

### Outside your home network - one command

Friends anywhere can use the app through a free Cloudflare quick tunnel
(no account, no domain, no router changes).

1. Install the tunnel client once:
   - Windows: `winget install Cloudflare.cloudflared` (then open a **new** terminal)
   - macOS: `brew install cloudflared`
2. Start the app and the tunnel together:
   - Windows: `share.bat`
   - macOS / Linux: `./share.sh`
3. It prints a link like `https://random-words.trycloudflare.com` - send that
   to your friends. They sign up and play from their phones.

Good to know:
- The link changes every time you restart. Re-share the new one.
- Your laptop must stay on, awake and online while friends use it.
- Closing the window stops both the app and the link.
- Want a permanent link? Make a free Cloudflare account, add a domain, and
  set up a named tunnel (not needed for a pet project).

## Troubleshooting

**"Port 8000 is already in use"**, or the Owner page says "Not Found" after an
update: an older copy of the app is still running and is serving old code.
(Pressing Ctrl+C sometimes leaves it behind. The "Terminate batch job (Y/N)?"
prompt on Windows is normal - answer `y`.) Fix:

```bat
stop.bat        (macOS/Linux: ./stop.sh)
```

It lists what is using the port and asks before stopping it. Then run
`run.bat` / `share.bat` again. Quick check that you have the new version:
open `http://localhost:8000/api/members` - "Not signed in" is good, "Not Found"
means an old copy is still running.

## Backups

The database (`backend/challenge.db`) holds every member, answer and streak,
and is deliberately NOT in git. To protect it, the app **backs it up
automatically**: once at start-up (unless one is under an hour old), then every
6 hours while running. It keeps the newest 28 copies (about a week).

By default copies go to a `backups/` folder inside the project - that guards
against mistakes and corruption but NOT against losing the laptop. To survive
that, point backups at a cloud-synced folder (OneDrive, Google Drive, Dropbox):

```bat
py manage.py backup-dir "C:\Users\YourName\OneDrive\challenge-backups"
```

(macOS/Linux: `python3 manage.py backup-dir ~/Dropbox/challenge-backups`.)
Restart the app afterwards. The choice is saved in `backend/backup_dir.txt`
(not in git).

| What | Command |
|---|---|
| Back up right now | `py manage.py backup` |
| Show / change the backup folder | `py manage.py backup-dir [folder]` |
| List backups | `py manage.py restore` |
| Restore the newest backup | `py manage.py restore latest` |
| Restore a specific one | `py manage.py restore challenge-20261207-120000.db` |

(On macOS/Linux use `python3` instead of `py`.)

### If the laptop is lost or wiped

1. On the new machine: clone the repo and run `run.bat` once, then stop it (Ctrl+C).
2. Point it at your cloud backup folder: `py manage.py backup-dir "<folder>"`.
3. `py manage.py restore latest`, type `YES`, then start the app again.

Everyone's members, answers and streaks are back. Logins also stay valid if you
copy `backend/secret.key` from the old machine; without it, friends simply sign
in again with the same name and password.

Restoring first saves the current database as `before-restore-<time>.db` in the
backup folder, and always asks you to type YES. Stop the app before restoring.
