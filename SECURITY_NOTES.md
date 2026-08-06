# Security Review — Before Pushing to GitHub

## What I found

| Issue | File(s) | Risk |
|---|---|---|
| Hardcoded dashboard login (`Admin` / `admin@123`) | `server_final.py`, `RUN.bat` | Anyone who sees your public repo gets your dashboard password |
| Hardcoded Flask `secret_key` | `server_final.py` | Lets an attacker forge login sessions |
| `.lnk` shortcut file | `atm_security.lnk` | Leaks your local folder path and PC name |
| No email/SMS/API third-party keys found | — | ✅ clean, nothing to fix |
| `atm_security.db`, `alert_log.txt` | — | Only demo/simulated data, not sensitive, but no reason to publish your local run history either |

## What I changed

1. **`server_final.py`**
   - `VALID_PASS` is no longer hardcoded — it's read from the `ATM_ADMIN_PASS` environment variable. The app now refuses to start if it isn't set, so you can't accidentally run it with a blank password.
   - `VALID_USER` reads from `ATM_ADMIN_USER` (defaults to `Admin` if unset).
   - `app.secret_key` reads from `ATM_SECRET_KEY`, falling back to a randomly generated key if you don't set one (fine for local demos, but set your own for anything you actually deploy).
   - Added optional `python-dotenv` support so a local `.env` file is loaded automatically if present.

2. **`RUN.bat`**
   - No longer prints the password on screen.
   - Now checks that a `.env` file exists before starting, and tells you to create one if it's missing.

3. **`.env.example`** — a template showing which variables to set. Copy it to `.env` and fill in your own username/password/secret key. **`.env` is git-ignored, so it will never be uploaded.**

4. **`.gitignore`** — added so these never get committed:
   - `.env` (your real secrets)
   - `atm_security.db`, `alert_log.txt` (your local run data)
   - `screenshots/`, `recordings/` (captured media)
   - `*.lnk` (leaks your local file path)
   - Python/OS junk (`__pycache__`, `.vscode`, etc.)

## What YOU need to do before pushing

1. In your project folder, run:
   ```
   copy .env.example .env
   ```
   Then open `.env` and set a real `ATM_ADMIN_PASS` and `ATM_SECRET_KEY` (don't reuse `admin@123`).
2. Install `python-dotenv` so `.env` loads automatically:
   ```
   pip install python-dotenv
   ```
   (Optional — if you skip this, just set the environment variables manually before running.)
3. **Before your first `git add`**, double check nothing sensitive is already staged:
   ```
   git status
   ```
   Make sure `.env`, `atm_security.db`, and `alert_log.txt` do NOT appear in the list (the `.gitignore` should keep them out automatically).
4. If you already pushed a commit containing the old hardcoded password at any point, the password is in your git history forever unless you rewrite it (`git filter-repo` or similar) — since this is a class/demo password, easiest fix is just changing it going forward rather than rewriting history.

## Other files reviewed — no issues

`advanced_app.py`, `advanced_main.py`, `app.py`, `app_simple.py`, `backend.py`, `demo.py`, `main.py`, `dashboard.html`, `dashboard_live.html`, `README.md`, `requirements.txt` — no hardcoded credentials, API keys, or personal data found.

## Second batch (start_all.py, server_live.py, run_dashboard.bat)

| Issue | File | Risk | Fixed? |
|---|---|---|---|
| Hardcoded personal folder path `E:\Ideathon Project\Project\atm_security` | `start_all.py` | Reveals your drive letter/folder name; also breaks on anyone else's machine | ✅ Fixed — now uses the script's own folder automatically |
| No login/authentication on the dashboard or `/video_feed` route | `server_live.py` | If someone runs this with `host=0.0.0.0` on a shared network, anyone on that network can view the live camera feed and alerts with no password | ⚠️ Not changed — this file has no auth system to begin with (unlike `server_final.py`). If you plan to actually deploy/demo this on a shared network, consider reusing the same env-var login pattern from `server_final.py`, or only run it on `127.0.0.1` (localhost) instead of `0.0.0.0`. |
| `run_dashboard.bat` | — | Just a launcher, no issues found | — |
