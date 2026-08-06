"""
================================================================================
SMART ATM SECURITY & SAFETY MONITORING SYSTEM
FINAL INTEGRATED PROJECT - main.py
================================================================================

PROJECT: Smart ATM Security & Safety Monitoring System
LANGUAGE: Python
TECHNOLOGIES: OpenCV, Flask, Computer Vision
PURPOSE: Monitor ATM surroundings and detect suspicious activities

================================================================================
WHAT THIS PROJECT DOES:
================================================================================

This is a complete ATM security monitoring system that:

1. LIVE WEBCAM FEED
   - Opens webcam and displays live video feed
   - Shows real-time video processing

2. FACE/PERSON DETECTION
   - Uses OpenCV Haar Cascade for face detection
   - Draws bounding boxes around detected faces
   - Shows person count in real-time

3. RESTRICTED LINE DETECTION
   - Draws virtual restricted line on screen
   - Defines safe zone for ATM area
   - Alerts when person crosses the line

4. MULTIPLE PERSON DETECTION
   - Detects multiple persons in frame
   - Shows suspicious activity alert when >1 person

5. LOITERING DETECTION
   - Tracks time person stays in restricted zone
   - Triggers alert after 10 seconds
   - Shows countdown timer

6. PANIC ALERT
   - Press 'P' for emergency panic alert
   - Press 'C' to clear alert
   - Visual and text alerts

7. ALERT LOGGING
   - Saves all alerts to text file
   - Includes timestamps
   - Creates alert_log.txt automatically

8. FLASK DASHBOARD
   - Web-based admin interface
   - Shows alert history
   - Modern ATM-themed UI

================================================================================
CONTROLS:
================================================================================

Key         | Action
----------- | --------------------------------------------------------
Q or q      | Quit application
P or p      | Trigger PANIC ALERT
C or c      | Clear/Cancel panic alert
S or s      | Take snapshot (save image)

================================================================================
"""

import cv2
import numpy as np
import time
import os
from datetime import datetime
from flask import Flask, render_template


# ========================================
# CONFIGURATION
# ========================================

LOITERING_THRESHOLD = 10
CAMERA_INDEX = 0


# ========================================
# LOGGING FUNCTIONS
# ========================================

def get_log_file_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "alert_log.txt")


def log_alert(alert_type, description):
    log_file = get_log_file_path()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] - {alert_type}: {description}\n"
    
    try:
        with open(log_file, "a") as f:
            f.write(log_entry)
        print(f"  ALERT LOGGED: {alert_type} - {description}")
    except Exception as e:
        print(f"  ERROR writing to log: {e}")


def log_startup():
    log_alert("SYSTEM", "ATM Security System started")


def log_shutdown():
    log_alert("SYSTEM", "ATM Security System stopped")


# ========================================
# FLASK DASHBOARD SETUP
# ========================================

app = Flask(__name__)


@app.route('/')
def dashboard():
    alerts = read_alerts()
    return render_template('dashboard.html', alerts=alerts)


def read_alerts():
    alerts = []
    log_file = get_log_file_path()
    
    if not os.path.exists(log_file):
        return []
    
    try:
        with open(log_file, "r") as f:
            lines = f.readlines()
        
        for line in lines:
            line = line.strip()
            if line and "] - " in line:
                try:
                    parts = line.split("] - ")
                    if len(parts) == 2:
                        timestamp = parts[0].strip("[")
                        type_desc = parts[1].split(": ", 1)
                        if len(type_desc) == 2:
                            alerts.append({
                                "timestamp": timestamp,
                                "type": type_desc[0],
                                "description": type_desc[1]
                            })
                except:
                    pass
        
        alerts.reverse()
    except Exception as e:
        print(f"Error reading log file: {e}")
    
    return alerts


# ========================================
# MAIN SECURITY SYSTEM
# ========================================

def main():
    print("\n" + "=" * 60)
    print("SMART ATM SECURITY & SAFETY MONITORING SYSTEM")
    print("=" * 60)
    print("Starting security monitoring...")
    print()
    print("CONTROLS:")
    print("  [Q] Quit application")
    print("  [P] Panic alert")
    print("  [C] Clear panic alert")
    print("  [S] Take snapshot")
    print()
    print("Dashboard: http://localhost:5000")
    print("=" * 60 + "\n")
    
    log_startup()
    
    print("\nOpening webcam...")
    cap = cv2.VideoCapture(CAMERA_INDEX)
    
    if not cap.isOpened():
        print("ERROR: Could not open webcam!")
        print("Please check if:")
        print("  1. Camera is connected")
        print("  2. Camera is not in use by another app")
        print("  3. Camera drivers are installed")
        log_alert("ERROR", "Could not open webcam")
        return
    
    print("Webcam opened successfully!")
    
    print("\nLoading face detection model...")
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    face_cascade = cv2.CascadeClassifier(cascade_path)
    
    if face_cascade.empty():
        print("WARNING: Could not load face cascade!")
        log_alert("WARNING", "Could not load face detection cascade")
    else:
        print("Face detection model loaded!")
    
    RESTRICTED_LINE_Y = None
    previous_person_count = 0
    previous_line_crossed = False
    person_in_restricted = False
    loitering_start_time = None
    loitering_alert_triggered = False
    panic_alert_active = False
    
    window_name = "ATM Security - Smart Monitoring System"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 1280, 720)
    
    print("\nSystem ready! Starting monitoring...")
    print("=" * 60)
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("ERROR: Could not read frame!")
            break
        
        height, width = frame.shape[:2]
        
        if RESTRICTED_LINE_Y is None:
            RESTRICTED_LINE_Y = int(height * 0.7)
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        faces = []
        if not face_cascade.empty():
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )
        
        cv2.line(
            frame,
            (0, RESTRICTED_LINE_Y),
            (width, RESTRICTED_LINE_Y),
            (0, 0, 255),
            2
        )
        
        for x in range(0, width, 30):
            cv2.line(
                frame,
                (x, RESTRICTED_LINE_Y),
                (min(x + 15, width), RESTRICTED_LINE_Y),
                (0, 0, 255),
                2
            )
        
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (10, RESTRICTED_LINE_Y),
            (width - 10, height - 10),
            (0, 255, 255),
            -1
        )
        cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame)
        
        cv2.rectangle(
            frame,
            (10, RESTRICTED_LINE_Y),
            (width - 10, height - 10),
            (0, 255, 255),
            2
        )
        
        cv2.putText(
            frame,
            "ATM AREA - RESTRICTED ZONE",
            (20, RESTRICTED_LINE_Y + 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2,
            cv2.LINE_AA
        )
        
        line_crossed = False
        person_in_restricted = False
        
        for (x, y, w, h) in faces:
            face_bottom = y + h
            
            if face_bottom > RESTRICTED_LINE_Y:
                person_in_restricted = True
                line_crossed = True
        
        current_time = time.time()
        
        if person_in_restricted:
            if loitering_start_time is None:
                loitering_start_time = current_time
                print("  Warning: Person entered restricted zone!")
            
            elapsed_time = current_time - loitering_start_time
            
            if elapsed_time >= LOITERING_THRESHOLD:
                loitering_alert_triggered = True
            else:
                loitering_alert_triggered = False
        else:
            loitering_start_time = None
            loitering_alert_triggered = False
        
        for (x, y, w, h) in faces:
            face_bottom = y + h
            in_restricted = face_bottom > RESTRICTED_LINE_Y
            
            if loitering_alert_triggered:
                box_color = (0, 0, 255)
            elif in_restricted:
                box_color = (0, 165, 255)
            else:
                box_color = (0, 255, 0)
            
            cv2.rectangle(
                frame,
                (x, y),
                (x + w, y + h),
                box_color,
                2
            )
            
            label = "Person"
            if in_restricted and loitering_start_time is not None:
                label += f" ({int(elapsed_time)}s)"
            
            cv2.putText(
                frame,
                label,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                box_color,
                1,
                cv2.LINE_AA
            )
        
        if len(faces) > 0 and previous_person_count == 0:
            log_alert("PERSON_DETECTED", f"{len(faces)} person(s) detected near ATM")
        
        if line_crossed and not previous_line_crossed:
            log_alert("RESTRICTED_LINE_CROSSED", "Person crossed restricted line")
        
        if len(faces) >= 2 and previous_person_count < 2:
            log_alert("MULTIPLE_PERSONS", f"{len(faces)} persons detected - Suspicious activity!")
        
        if loitering_alert_triggered and not previous_line_crossed:
            log_alert("LOITERING", f"Person loitering in restricted area for {LOITERING_THRESHOLD}+ seconds")
        
        previous_person_count = len(faces)
        previous_line_crossed = line_crossed
        
        cv2.putText(
            frame,
            "SMART ATM SECURITY & SAFETY MONITORING SYSTEM",
            (10, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.85,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )
        
        cv2.putText(
            frame,
            "<<< RESTRICTED ZONE >>>",
            (10, RESTRICTED_LINE_Y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2,
            cv2.LINE_AA
        )
        
        person_count = len(faces)
        cv2.putText(
            frame,
            f"Persons Detected: {person_count}",
            (10, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )
        
        if person_in_restricted and loitering_start_time is not None:
            if not loitering_alert_triggered:
                remaining = LOITERING_THRESHOLD - int(elapsed_time)
                timer_text = f"Loitering Timer: {int(elapsed_time)}s / {LOITERING_THRESHOLD}s ({remaining}s left)"
                timer_color = (0, 165, 255)
            else:
                timer_text = "LOITERING ALERT!"
                timer_color = (0, 0, 255)
        else:
            timer_text = "Loitering Timer: --"
            timer_color = (128, 128, 128)
        
        cv2.putText(
            frame,
            timer_text,
            (250, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            timer_color,
            2,
            cv2.LINE_AA
        )
        
        if person_count >= 2:
            alert_y = 120
            cv2.rectangle(
                frame,
                (10, alert_y),
                (400, alert_y + 80),
                (0, 0, 255),
                -1
            )
            cv2.putText(
                frame,
                "SUSPICIOUS ACTIVITY ALERT!",
                (20, alert_y + 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )
            cv2.putText(
                frame,
                f"Multiple Persons: {person_count} detected",
                (20, alert_y + 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )
        
        if loitering_alert_triggered:
            alert_y = height // 2 - 80
            cv2.rectangle(
                frame,
                (50, alert_y),
                (width - 50, alert_y + 120),
                (0, 0, 255),
                -1
            )
            cv2.rectangle(
                frame,
                (50, alert_y),
                (width - 50, alert_y + 120),
                (255, 255, 255),
                3
            )
            cv2.putText(
                frame,
                "LOITERING DETECTED!",
                (width // 2 - 180, alert_y + 45),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (255, 255, 255),
                3,
                cv2.LINE_AA
            )
            cv2.putText(
                frame,
                "Person in restricted zone too long!",
                (width // 2 - 200, alert_y + 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )
        
        if panic_alert_active:
            overlay_red = frame.copy()
            cv2.rectangle(
                overlay_red,
                (0, 0),
                (width, height),
                (0, 0, 255),
                -1
            )
            cv2.addWeighted(overlay_red, 0.35, frame, 0.65, 0, frame)
            
            alert_y = height // 2 - 100
            cv2.rectangle(
                frame,
                (50, alert_y),
                (width - 50, alert_y + 150),
                (0, 0, 255),
                -1
            )
            cv2.rectangle(
                frame,
                (50, alert_y),
                (width - 50, alert_y + 150),
                (255, 255, 255),
                5
            )
            cv2.putText(
                frame,
                "PANIC ALERT - EMERGENCY!",
                (width // 2 - 260, alert_y + 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.1,
                (255, 255, 255),
                3,
                cv2.LINE_AA
            )
            cv2.putText(
                frame,
                "IMMEDIATE ATTENTION REQUIRED!",
                (width // 2 - 220, alert_y + 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )
        
        status_bg_y = height - 70
        cv2.rectangle(
            frame,
            (0, status_bg_y),
            (width, height),
            (40, 40, 40),
            -1
        )
        
        if panic_alert_active:
            status = "PANIC ALERT ACTIVE!"
            status_color = (0, 0, 255)
        elif loitering_alert_triggered:
            status = "LOITERING DETECTED"
            status_color = (0, 0, 255)
        elif person_count >= 2:
            status = "MULTIPLE PERSONS - SUSPICIOUS"
            status_color = (0, 0, 255)
        elif line_crossed:
            status = "Restricted Line Crossed"
            status_color = (0, 165, 255)
        elif person_count > 0:
            status = "Monitoring Active"
            status_color = (0, 255, 0)
        else:
            status = "No Activity"
            status_color = (128, 128, 128)
        
        cv2.putText(
            frame,
            f"Status: {status}",
            (20, status_bg_y + 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            status_color,
            2,
            cv2.LINE_AA
        )
        
        cv2.putText(
            frame,
            "[Q] Quit | [P] Panic | [C] Clear | [S] Snapshot",
            (width - 420, status_bg_y + 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1,
            cv2.LINE_AA
        )
        
        cv2.imshow(window_name, frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q') or key == ord('Q'):
            print("\nQuitting...")
            log_alert("SYSTEM", "User quit application")
            break
        
        elif key == ord('p') or key == ord('P'):
            if not panic_alert_active:
                panic_alert_active = True
                print("\nPANIC ALERT TRIGGERED!")
                log_alert("PANIC_ALERT", "EMERGENCY - Panic alert activated!")
        
        elif key == ord('c') or key == ord('C'):
            if panic_alert_active:
                panic_alert_active = False
                print("\nPanic alert cleared")
                log_alert("SYSTEM", "Panic alert cleared")
        
        elif key == ord('s') or key == ord('S'):
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            snapshot_file = f"snapshot_{timestamp_str}.jpg"
            cv2.imwrite(snapshot_file, frame)
            print(f"\nSnapshot saved: {snapshot_file}")
            log_alert("SNAPSHOT", f"Snapshot saved: {snapshot_file}")
    
    print("\nCleaning up...")
    cap.release()
    cv2.destroyAllWindows()
    
    log_shutdown()
    
    print("\n" + "=" * 60)
    print("ATM Security System Stopped")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()