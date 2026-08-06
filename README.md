# Smart ATM Security & Safety Monitoring System

## Project Overview

Welcome to the Smart ATM Security & Safety Monitoring System! This is a beginner-friendly software project that uses Python, OpenCV, and Flask to monitor ATM surroundings through a webcam and detect suspicious activities.

### What This Project Does

This project is a software-only ATM security monitoring system that:
- Captures live webcam feed from ATM surroundings
- Detects persons/faces in real-time using computer vision
- Draws a virtual restricted line to define safe zones
- Detects when persons cross the restricted line
- Monitors for multiple suspicious persons
- Detects loitering (person standing too long in restricted area)
- Provides panic alert functionality
- Saves all alerts with timestamps
- Provides a web-based admin dashboard to view alert history

### ⚠️ Important Disclaimer

**This is NOT a banking transaction system.**
This project ONLY focuses on ATM security monitoring through video surveillance. It is designed for educational purposes and security demonstration. No financial transactions are involved.

---

## How The Project Works

### System Flow

```
Webcam Feed → OpenCV Processing → Detection Algorithms → Alert System → Dashboard
     ↓              ↓                    ↓                  ↓            ↓
 Frame Capture   Person Detection   Restricted Line    Logging     Web Interface
                 + Face Detection   Crossing Detection  + Alerts    Flask Server
                                    Loitering Detection  + Panic
                                    Multi-person Alert
```

### Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Language | Python | Main programming language |
| Computer Vision | OpenCV | Face/person detection & image processing |
| Web Framework | Flask | Admin dashboard web server |
| Logging | Text File | Store alert logs |
| GUI | OpenCV Window | Display camera feed with overlays |

---

## Folder Structure

```
atm_security/
├── README.md                    # Project documentation
├── requirements.txt              # Python dependencies
├── main.py                      # Final integrated application
├── app.py                       # Flask dashboard
├── alert_log.txt                # Alert log file
│
├── phases/
│   ├── phase1_webcam.py        # Phase 1: Webcam feed
│   ├── phase2_detection.py     # Phase 2: Face detection
│   ├── phase3_restricted.py    # Phase 3: Restricted line
│   ├── phase4_multiperson.py   # Phase 4: Multiple persons
│   ├── phase5_loitering.py     # Phase 5: Loitering detection
│   ├── phase6_panic.py         # Phase 6: Panic alert
│   ├── phase7_logging.py       # Phase 7: Alert logging
│   └── phase8_flask.py         # Phase 8: Flask dashboard
│
├── templates/
│   └── dashboard.html          # Admin dashboard HTML
│
└── haarcascades/
    └── haarcascade_frontalface_default.xml  # OpenCV face detection model
```

---

## Required Installations

### Step 1: Install Python

1. Go to https://www.python.org/downloads/
2. Download the latest version (Python 3.8 or higher)
3. Run the installer
4. **IMPORTANT**: Check "Add Python to PATH" during installation
5. Verify installation by opening command prompt and typing:
   ```
   python --version
   ```

### Step 2: Install VS Code (Recommended)

1. Go to https://code.visualstudio.com/
2. Download and install VS Code
3. Open VS Code
4. Install Python extension:
   - Click Extensions icon (or press Ctrl+Shift+X)
   - Search "Python"
   - Install Microsoft Python extension

### Step 3: Install Required Libraries

Open command prompt and run:

```bash
pip install opencv-python
pip install flask
```

Or install all at once:

```bash
pip install opencv-python flask
```

### Step 4: Download OpenCV Face Detection Model

The face detection model (haarcascade_frontalface_default.xml) comes with OpenCV installation. It will be automatically available.

---

## Project Phases

### PHASE 1: Live Webcam Feed
- Opens webcam and displays live video feed
- Simple starting point for the project

### PHASE 2: Face/Person Detection
- Adds face detection using OpenCV Haar Cascades
- Draws bounding boxes around detected faces
- Shows person count

### PHASE 3: Restricted Line Detection
- Draws virtual restricted line on screen
- Defines safe zone for ATM area
- Detects when person crosses the line
- Shows "RESTRICTED LINE CROSSED" alert

### PHASE 4: Multiple-Person Detection
- Detects multiple persons in frame
- Shows suspicious activity when >1 person detected
- Displays alert message

### PHASE 5: Loitering Detection
- Tracks how long person stays in restricted area
- Triggers alert after configurable time (default: 10 seconds)
- Shows "LOITERING DETECTED" alert

### PHASE 6: Panic Alert
- Adds keyboard shortcut for emergency
- Press 'P' key for panic alert
- Shows "PANIC ALERT - EMERGENCY!" message
- Logs emergency to alert file

### PHASE 7: Alert Logging
- Saves all alerts to text file with timestamps
- Log format: [TIMESTAMP] - ALERT_TYPE: Description
- Creates alert_log.txt automatically

### PHASE 8: Flask Dashboard
- Web-based admin interface
- Shows live camera feed snapshot
- Displays alert history
- Modern ATM-themed UI

### PHASE 9: Final Integration
- Combines all features into single application
- Full security monitoring system
- Professional UI with all features

---

## How To Run

### Running Phase Files

Each phase can be run independently:

```bash
cd atm_security/phases
python phase1_webcam.py
```

### Running Final Project

```bash
cd atm_security
python main.py
```

### Running Flask Dashboard

```bash
cd atm_security
python app.py
```

Then open browser at: http://localhost:5000

---

## Controls

| Key | Function |
|-----|----------|
| Q | Quit application |
| P | Panic Alert (emergency) |
| L | Toggle restricted line |
| S | Take snapshot |

---

## Common Errors and Fixes

### Error: "Module not found"
**Fix:** Install missing library with `pip install library_name`

### Error: "Camera not found"
**Fix:** Check camera index (try 0, 1, 2) or use external camera

### Error: "Port already in use"
**Fix:** Change Flask port in app.py or stop other applications

### Error: "Haar cascade file not found"
**Fix:** Reinstall opencv-python or download manually

---

## Future Improvements

- Add object detection for suspicious items
- Implement face recognition for known users
- Add cloud storage for logs
- Integrate with real security systems
- Add SMS/Email notifications
- Implement night vision mode
- Add audio alerts
- Cloud-based remote monitoring

---

## For Ideathon/Judging

### Project Abstract

The Smart ATM Security & Safety Monitoring System is a computer vision-based security application that monitors ATM surroundings using a webcam. It detects suspicious activities including restricted line crossing, multiple person presence, and loitering, while providing panic alerts and a web-based admin dashboard for real-time monitoring and alert history.

### Problem Statement

ATM security is a major concern with increasing fraud and vandalism. Existing systems are expensive and require special hardware. There's a need for an affordable, software-only solution that can monitor ATM areas and detect suspicious activities in real-time.

### Objective

To develop a cost-effective, beginner-friendly ATM security monitoring system using Python and computer vision that can:
1. Detect persons in ATM surroundings
2. Monitor restricted area access
3. Detect suspicious activities
4. Provide emergency alerts
5. Log all security events for review

### Technology Stack

- **Language:** Python 3
- **Computer Vision:** OpenCV
- **Web Framework:** Flask
- **Logging:** Text File (alert_log.txt)
- **UI:** OpenCV Display + HTML/CSS

### Resume Description

Developed a Smart ATM Security & Safety Monitoring System using Python, OpenCV, and Flask that monitors ATM surroundings through webcam and detects suspicious activities including restricted area crossing, multiple person detection, loitering, and emergency panic alerts. Features real-time person/face detection, virtual boundary monitoring, alert logging, and web-based admin dashboard.

---

## License

This project is for educational purposes only.

---

## Author

Created for Ideathon/Science Fair Project
Beginner-Friendly Computer Vision Project

© 2026 Smart ATM Security System