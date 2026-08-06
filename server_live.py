from flask import Flask, render_template, jsonify, request, Response, stream_with_context
import sqlite3
import os
import cv2
import time
import threading
import numpy as np
from datetime import datetime

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "atm_security.db")

# Global variables for camera
camera = None
frame_global = None
detection_data = {'persons': 0, 'alert': False, 'status': 'SECURE'}

# ========================================
# CAMERA THREAD
# ========================================

class CameraThread:
    def __init__(self):
        self.cap = None
        self.running = False
        self.thread = None
        
    def start(self):
        if not self.running:
            self.running = True
            self.cap = cv2.VideoCapture(0)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.thread = threading.Thread(target=self._capture_loop)
            self.thread.daemon = True
            self.thread.start()
            
    def _capture_loop(self):
        global frame_global, detection_data
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        RESTRICTED_LINE_Y = 180
        ATM_ZONE_TOP = 30
        ATM_ZONE_BOTTOM = 130
        ATM_ZONE_LEFT = 220
        ATM_ZONE_RIGHT = 420
        
        while self.running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.resize(frame, (640, 480))
                height, width = frame.shape[:2]
                
                # Face detection
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))
                
                # Draw ATM box
                cv2.rectangle(frame, (ATM_ZONE_LEFT, ATM_ZONE_TOP), (ATM_ZONE_RIGHT, ATM_ZONE_BOTTOM), (0, 255, 255), 3)
                overlay = frame.copy()
                cv2.rectangle(overlay, (ATM_ZONE_LEFT, ATM_ZONE_TOP), (ATM_ZONE_RIGHT, ATM_ZONE_BOTTOM), (0, 255, 255), -1)
                cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
                cv2.putText(frame, "ATM", (ATM_ZONE_LEFT + 10, ATM_ZONE_TOP + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
                
                # Draw restricted line
                cv2.line(frame, (0, RESTRICTED_LINE_Y), (width, RESTRICTED_LINE_Y), (0, 0, 255), 3)
                cv2.putText(frame, "<<< RESTRICTED ZONE >>>", (10, RESTRICTED_LINE_Y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
                # Draw face boxes
                line_crossed = False
                for (x, y, w, h) in faces:
                    face_bottom = y + h
                    color = (0, 255, 0)
                    if face_bottom > RESTRICTED_LINE_Y:
                        color = (0, 0, 255)
                        line_crossed = True
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(frame, "Person", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
                
                # GPS
                cv2.putText(frame, "Lat: 19.0760 | Long: 72.8777", (400, 460), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                
                # Update detection data
                detection_data['persons'] = len(faces)
                detection_data['alert'] = line_crossed
                detection_data['status'] = 'ALERT' if line_crossed else 'SECURE'
                
                frame_global = cv2.imencode('.jpg', frame)[1].tobytes()
            time.sleep(0.03)
    
    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()

camera_thread = CameraThread()

# ========================================
# VIDEO STREAM
# ========================================

def generate_frames():
    global frame_global
    while True:
        if frame_global:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_global + b'\r\n')
        time.sleep(0.03)

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# ========================================
# DATABASE
# ========================================

def init_db():
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS alerts
                     (id INTEGER PRIMARY KEY, timestamp TEXT, alert_type TEXT,
                      severity TEXT, description TEXT, location TEXT)''')
        conn.commit()
        conn.close()

def get_alerts(limit=20):
    if not os.path.exists(DB_PATH):
        return []
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM alerts ORDER BY id DESC LIMIT ?', (limit,))
    alerts = c.fetchall()
    conn.close()
    return alerts

def get_stats():
    if not os.path.exists(DB_PATH):
        return {'total': 0, 'critical': 0, 'persons': 0, 'loitering': 0}
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    stats = {'total': 0, 'critical': 0, 'persons': 0, 'loitering': 0}
    try:
        c.execute("SELECT COUNT(*) FROM alerts")
        stats['total'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE severity='CRITICAL'")
        stats['critical'] = c.fetchone()[0]
    except: pass
    conn.close()
    return stats

# ========================================
# ROUTES
# ========================================

@app.route('/')
def index():
    return render_template('dashboard_live.html')

@app.route('/api/stats')
def api_stats():
    stats = get_stats()
    stats['persons'] = detection_data['persons']
    stats['active'] = 1 if detection_data['alert'] else 0
    return jsonify(stats)

@app.route('/api/alerts')
def api_alerts():
    alerts = get_alerts(20)
    return jsonify([{
        'id': a[0], 'timestamp': a[1], 'type': a[2], 
        'severity': a[3], 'description': a[4], 'location': a[5]
    } for a in alerts])

@app.route('/api/status')
def api_status():
    return jsonify({
        'status': detection_data['status'],
        'camera': 'ONLINE',
        'persons': detection_data['persons'],
        'latitude': '19.0760',
        'longitude': '72.8777'
    })

@app.route('/api/threat-level')
def api_threat_level():
    if detection_data['alert']:
        return jsonify({'level': 'HIGH', 'score': 80})
    elif detection_data['persons'] > 0:
        return jsonify({'level': 'MEDIUM', 'score': 40})
    return jsonify({'level': 'LOW', 'score': 10})

@app.route('/api/alert', methods=['POST'])
def api_alert():
    data = request.json
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''INSERT INTO alerts (timestamp, alert_type, severity, description, location)
                 VALUES (?, ?, ?, ?, ?)''',
              (timestamp, data.get('type', 'ALERT'), data.get('severity', 'WARNING'),
               data.get('description', ''), data.get('location', 'ATM-001')))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})

# ========================================
# MAIN
# ========================================

if __name__ == '__main__':
    init_db()
    camera_thread.start()
    
    print("=" * 60)
    print("ATM SECURITY SYSTEM - LIVE DASHBOARD")
    print("=" * 60)
    print("Dashboard: http://localhost:5000")
    print("Video Feed: http://localhost:5000/video_feed")
    print("=" * 60)
    
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)