"""
================================================================================
OPTIMIZED ATM SECURITY & SAFETY MONITORING SYSTEM
================================================================================
Fixed Issues:
1. Moved restricted line to TOP
2. Smaller ATM zone (rectangle)
3. Better face detection (less false positives)
4. Screenshot on line cross saved to folder
5. Performance optimized
================================================================================
"""

import cv2
import numpy as np
import time
import os
import sqlite3
import threading
from datetime import datetime
from collections import deque

# Try to import winsound for beep on Windows
try:
    import winsound
    BEEP_AVAILABLE = True
except:
    BEEP_AVAILABLE = False

def play_beep():
    """Play beep sound when alert is triggered"""
    if BEEP_AVAILABLE:
        try:
            # Play beep - frequency 1000Hz for 200ms
            winsound.Beep(1000, 200)
        except:
            pass
    else:
        # Alternative: print bell character
        print('\a')


# ========================================
# CONFIGURATION
# ========================================

class Config:
    LOITERING_THRESHOLD = 10
    MOTION_THRESHOLD = 30
    CAMERA_INDEX = 0
    FPS = 30
    RESOLUTION = (1280, 720)
    AUDIO_ALERT = True
    VIDEO_RECORDING = True


# ========================================
# DATABASE MANAGER
# ========================================

class DatabaseManager:
    def __init__(self, db_path="atm_security.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS alerts
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      timestamp TEXT, alert_type TEXT, severity TEXT,
                      description TEXT, location TEXT, image_path TEXT)''')
        conn.commit()
        conn.close()
    
    def log_alert(self, alert_type, severity, description, location="ATM-01", image_path=None):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute('''INSERT INTO alerts (timestamp, alert_type, severity, description, location, image_path)
                     VALUES (?, ?, ?, ?, ?, ?)''', (timestamp, alert_type, severity, description, location, image_path))
        conn.commit()
        conn.close()
        self.log_to_file(alert_type, description)
    
    def log_to_file(self, alert_type, description):
        log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alert_log.txt")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(log_file, "a") as f:
                f.write(f"[{timestamp}] - {alert_type}: {description}\n")
        except: pass
    
    def get_recent_alerts(self, limit=100):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?', (limit,))
        alerts = c.fetchall()
        conn.close()
        return alerts
    
    def get_statistics(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        stats = {'total_alerts': 0, 'person_detections': 0, 'line_crossings': 0, 'loitering_events': 0, 'critical_alerts': 0}
        c.execute("SELECT COUNT(*) FROM alerts")
        stats['total_alerts'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='PERSON_DETECTED'")
        stats['person_detections'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='RESTRICTED_LINE_CROSSED'")
        stats['line_crossings'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='LOITERING'")
        stats['loitering_events'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE severity='CRITICAL'")
        stats['critical_alerts'] = c.fetchone()[0]
        conn.close()
        return stats


# ========================================
# FACE DETECTOR (IMPROVED)
# ========================================

class FaceDetector:
    def __init__(self):
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
    
    def detect_faces(self, frame):
        if self.face_cascade.empty():
            return []
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=7,
            minSize=(60, 60),
            maxSize=(400, 400)
        )
        
        # Handle tuple return format
        if isinstance(faces, tuple):
            if len(faces) > 0 and len(faces[0]) > 0:
                return faces[0]
            return []
        
        return faces
    
    def draw_faces(self, frame, faces):
        # Handle both tuple and array format
        if isinstance(faces, tuple):
            faces = faces[0] if len(faces) > 0 else []
        
        if len(faces) > 0:
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, "Person", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        return frame


# ========================================
# VIDEO RECORDER
# ========================================

class VideoRecorder:
    def __init__(self, output_dir="recordings"):
        self.output_dir = output_dir
        self.writer = None
        self.recording = False
        self.start_time = None
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def start_recording(self, frame):
        if not self.recording:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.output_dir}/alert_{timestamp}.avi"
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            self.writer = cv2.VideoWriter(filename, fourcc, 30.0, (frame.shape[1], frame.shape[0]))
            self.recording = True
            self.start_time = time.time()
            return filename
        return None
    
    def write_frame(self, frame):
        if self.recording and self.writer:
            self.writer.write(frame)
    
    def stop_recording(self):
        if self.recording:
            self.recording = False
            duration = time.time() - self.start_time if self.start_time else 0
            if self.writer:
                self.writer.release()
                self.writer = None
            return duration
        return 0


# ========================================
# SCREENSHOT CAPTURE
# ========================================

def capture_screenshot(frame, event_type):
    """Capture and save screenshot when event occurs"""
    screenshots_dir = "screenshots"
    if not os.path.exists(screenshots_dir):
        os.makedirs(screenshots_dir)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{screenshots_dir}/{event_type}_{timestamp}.jpg"
    cv2.imwrite(filename, frame)
    print(f"  Screenshot saved: {filename}")
    return filename


# ========================================
# FLASK DASHBOARD
# ========================================

from flask import Flask, render_template, jsonify, request
import sqlite3

app = Flask(__name__)

base_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(base_dir, "atm_security.db")

def get_alerts(limit=50):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?', (limit,))
    alerts = c.fetchall()
    conn.close()
    return alerts

def get_statistics():
    if not os.path.exists(db_path):
        return {'total_alerts': 0, 'critical_alerts': 0, 'person_detections': 0, 'loitering_events': 0}
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    stats = {'total_alerts': 0, 'critical_alerts': 0, 'person_detections': 0, 'loitering_events': 0}
    c.execute("SELECT COUNT(*) FROM alerts")
    stats['total_alerts'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM alerts WHERE severity='CRITICAL'")
    stats['critical_alerts'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='PERSON_DETECTED'")
    stats['person_detections'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='LOITERING'")
    stats['loitering_events'] = c.fetchone()[0]
    conn.close()
    return stats

@app.route('/')
def dashboard():
    return render_template('dashboard_advanced.html', alerts=get_alerts(50), stats=get_statistics())

@app.route('/api/alerts')
def api_alerts():
    limit = request.args.get('limit', 100, type=int)
    alerts = get_alerts(limit)
    alerts_list = [{'id': a[0], 'timestamp': a[1], 'alert_type': a[2], 'severity': a[3], 'description': a[4], 'location': a[5]} for a in alerts]
    return jsonify(alerts_list)

@app.route('/api/statistics')
def api_statistics():
    return jsonify(get_statistics())

@app.route('/api/threat-level')
def api_threat_level():
    return jsonify({'threat_level': 'LOW', 'score': 0})


# ========================================
# MAIN SECURITY SYSTEM
# ========================================

def main():
    print("\n" + "=" * 60)
    print("ATM SECURITY & SAFETY MONITORING SYSTEM (OPTIMIZED)")
    print("=" * 60)
    print("Controls: [Q] Quit | [P] Panic | [R] Record | [S] Snapshot")
    print("=" * 60 + "\n")
    
    # Initialize database
    db_manager = DatabaseManager()
    db_manager.log_to_file("SYSTEM", "Security System started")
    
    # Open webcam
    print("Opening webcam...")
    cap = cv2.VideoCapture(Config.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)  # Lower resolution for performance
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 15)  # Lower FPS for stability
    
    if not cap.isOpened():
        print("ERROR: Could not open webcam!")
        return
    
    print("Webcam opened!")
    
    # Initialize modules
    face_detector = FaceDetector()
    video_recorder = VideoRecorder()
    
    # Get frame size first to center ATM
    ret, frame = cap.read()
    if ret:
        height, width = frame.shape[:2]
    else:
        width, height = 640, 480
    
    # ATM zone - CENTERED at top
    atm_box_width = 150
    atm_box_height = 100
    ATM_ZONE_LEFT = (width - atm_box_width) // 2  # Center horizontally
    ATM_ZONE_RIGHT = ATM_ZONE_LEFT + atm_box_width
    ATM_ZONE_TOP = 30  # Top of screen
    ATM_ZONE_BOTTOM = ATM_ZONE_TOP + atm_box_height
    
    # Restricted line - STARTS right after ATM box
    RESTRICTED_LINE_Y = ATM_ZONE_BOTTOM  # Starts right at end of ATM box
    
    # ATM Location
    ATM_LATITUDE = "19.0760"
    ATM_LONGITUDE = "72.8777"
    ATM_LOCATION_NAME = "ATM Terminal-01"
    ATM_ADDRESS = "Main Street, City Center"
    
    previous_person_count = 0
    previous_line_crossed = False
    person_in_restricted = False
    loitering_start_time = None
    loitering_alert_triggered = False
    panic_alert_active = False
    
    window_name = "ATM Security System"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 800, 600)
    
    print("\nSystem ready! Starting monitoring...")
    print("=" * 60)
    
    alert_cooldown = deque(maxlen=10)
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("ERROR: Could not read frame!")
            break
        
        height, width = frame.shape[:2]
        
        # Detect faces (improved detection)
        faces = face_detector.detect_faces(frame)
        frame = face_detector.draw_faces(frame, faces)
        
        # Draw ATM zone - yellow rectangle at top center
        cv2.rectangle(frame, (ATM_ZONE_LEFT, ATM_ZONE_TOP), 
                     (ATM_ZONE_RIGHT, ATM_ZONE_BOTTOM), (0, 255, 255), 3)
        
        # Fill ATM zone with yellow
        overlay = frame.copy()
        cv2.rectangle(overlay, (ATM_ZONE_LEFT, ATM_ZONE_TOP), 
                     (ATM_ZONE_RIGHT, ATM_ZONE_BOTTOM), (0, 255, 255), -1)
        cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
        
        # ATM Label
        cv2.putText(frame, "ATM", (ATM_ZONE_LEFT + 10, ATM_ZONE_TOP + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        # Draw restricted line - starts right after ATM box
        cv2.line(frame, (0, RESTRICTED_LINE_Y), (width, RESTRICTED_LINE_Y), (0, 0, 255), 3)
        
        # Restricted zone label
        cv2.putText(frame, "<<< RESTRICTED ZONE >>>", (10, RESTRICTED_LINE_Y + 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Draw latitude/longitude at bottom right
        gps_text = f"Lat: {ATM_LATITUDE} | Long: {ATM_LONGITUDE}"
        cv2.putText(frame, gps_text, (width - 350, height - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        # Check if person crosses the restricted line
        line_crossed = False
        person_in_restricted = False
        
        for (x, y, w, h) in faces:
            face_bottom = y + h
            
            # Person crosses line if their face is below the restricted line (in restricted zone)
            if face_bottom > RESTRICTED_LINE_Y:
                person_in_restricted = True
                line_crossed = True
        
        # Loitering detection
        current_time = time.time()
        
        if person_in_restricted:
            if loitering_start_time is None:
                loitering_start_time = current_time
                print("  Warning: Person entered restricted zone!")
            
            elapsed_time = current_time - loitering_start_time
            
            if elapsed_time >= Config.LOITERING_THRESHOLD:
                loitering_alert_triggered = True
            else:
                loitering_alert_triggered = False
        else:
            loitering_start_time = None
            loitering_alert_triggered = False
        
        person_count = len(faces)
        
        # Log alerts with screenshot on line cross
        if line_crossed and not previous_line_crossed:
            alert_key = f"line_{int(current_time)}"
            if alert_key not in alert_cooldown:
                # Capture screenshot on line cross
                screenshot_path = capture_screenshot(frame, "line_crossed")
                # Play beep sound
                play_beep()
                play_beep()  # Double beep for emphasis
                db_manager.log_alert("RESTRICTED_LINE_CROSSED", "WARNING",
                               "Person crossed restricted line", image_path=screenshot_path)
                alert_cooldown.append(alert_key)
        
        if len(faces) >= 2 and previous_person_count < 2:
            alert_key = f"multi_{int(current_time)}"
            if alert_key not in alert_cooldown:
                screenshot_path = capture_screenshot(frame, "multiple_persons")
                db_manager.log_alert("MULTIPLE_PERSONS", "HIGH",
                                   f"{len(faces)} persons detected", image_path=screenshot_path)
                alert_cooldown.append(alert_key)
                play_beep()
                play_beep()
                if Config.VIDEO_RECORDING:
                    video_recorder.start_recording(frame)
        
        if loitering_alert_triggered:
            alert_key = f"loiter_{int(current_time)}"
            if alert_key not in alert_cooldown:
                screenshot_path = capture_screenshot(frame, "loitering")
                db_manager.log_alert("LOITERING", "MEDIUM",
                                  f"Person loitering for {Config.LOITERING_THRESHOLD}s+", image_path=screenshot_path)
                alert_cooldown.append(alert_key)
                play_beep()
        
        previous_person_count = len(faces)
        previous_line_crossed = line_crossed
        
        # Display info
        cv2.putText(frame, "ATM SECURITY SYSTEM", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        
        cv2.putText(frame, "<<< RESTRICTED ZONE (ABOVE) >>>",
                   (10, RESTRICTED_LINE_Y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                   (0, 0, 255), 2)
        
        cv2.putText(frame, f"Persons: {person_count}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Status
        status_bg_y = height - 50
        cv2.rectangle(frame, (0, status_bg_y), (width, height), (40, 40, 40), -1)
        
        if panic_alert_active:
            status = "PANIC ALERT ACTIVE!"
            status_color = (0, 0, 255)
        elif loitering_alert_triggered:
            status = "LOITERING DETECTED"
            status_color = (0, 0, 255)
        elif person_count >= 2:
            status = "MULTIPLE PERSONS"
            status_color = (0, 0, 255)
        elif line_crossed:
            status = "LINE CROSSED"
            status_color = (0, 165, 255)
        elif person_count > 0:
            status = "Monitoring"
            status_color = (0, 255, 0)
        else:
            status = "No Activity"
            status_color = (128, 128, 128)
        
        cv2.putText(frame, f"Status: {status}", (20, status_bg_y + 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        
        cv2.putText(frame, "[Q] Quit | [P] Panic | [R] Record", (width - 300, status_bg_y + 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        cv2.imshow(window_name, frame)
        
        if video_recorder.recording:
            video_recorder.write_frame(frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q') or key == ord('Q'):
            print("\nQuitting...")
            break
        
        elif key == ord('p') or key == ord('P'):
            if not panic_alert_active:
                panic_alert_active = True
                capture_screenshot(frame, "panic_alert")
        
        elif key == ord('c') or key == ord('C'):
            panic_alert_active = False
        
        elif key == ord('r') or key == ord('R'):
            if not video_recorder.recording:
                video_recorder.start_recording(frame)
            else:
                video_recorder.stop_recording()
        
        elif key == ord('s') or key == ord('S'):
            capture_snapshot = capture_screenshot(frame, "snapshot")
    
    print("\nCleaning up...")
    cap.release()
    cv2.destroyAllWindows()
    
    if video_recorder.recording:
        video_recorder.stop_recording()
    
    print("System stopped.")


if __name__ == "__main__":
    main()