# Smart ATM Security Monitor

Software-only ATM surveillance: it watches a webcam feed, flags suspicious behaviour such as someone crossing a restricted line, and shows alerts on a live admin dashboard. No special hardware needed.

![Dashboard demo](screenshots/demo.gif)
<!-- Add a 10-second screen recording as screenshots/demo.gif -->

## Features
- Live person/face detection with OpenCV (Haar cascade)
- Virtual restricted line with a critical alert when it is crossed
- Multi-ATM dashboard: one real camera plus simulated ATMs for demos
- Alert history, resolve button, stats and analytics, stored in SQLite
- Login-protected dashboard with credentials from environment variables
- Standalone `main.py` desktop mode adds multi-person, loitering and panic-key (`P`) alerts

## Tech stack
Python · OpenCV · Flask · SQLite · HTML/CSS/JS

## Run it locally
```bash
git clone https://github.com/YadneshKul-Dev/atm-security-monitoring-system
cd atm-security-monitoring-system
pip install -r requirements.txt
cp .env.example .env      # then set ATM_ADMIN_USER, ATM_ADMIN_PASS, ATM_SECRET_KEY
python server_final.py    # dashboard at http://localhost:5000
```
On Windows, double-click `RUN.bat`. For the OpenCV-window version, run `python main.py` (keys: `Q` quit, `P` panic, `L` toggle line, `S` snapshot).

## Security
No credentials are stored in the repo. Secrets come from `.env` (git-ignored). See [SECURITY_NOTES.md](SECURITY_NOTES.md).

## What I'd add next
- Person detection that works from more angles than frontal faces
- Email/SMS notifications for critical alerts
- Merge the overlapping entry scripts into one package

## Context
Built as an ideathon / science-fair project. It is a monitoring demo, not a banking system, and it handles no financial transactions.
