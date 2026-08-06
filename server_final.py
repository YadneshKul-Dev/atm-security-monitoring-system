import os, cv2, time, sqlite3, threading, numpy as np, secrets
from datetime import datetime, timedelta

# Load variables from a local .env file if python-dotenv is installed.
# This keeps ATM_ADMIN_PASS / ATM_SECRET_KEY out of the code and out of git.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from functools import wraps
from flask import Flask, render_template, jsonify, request, Response, session, redirect

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")
RECORDING_DIR = os.path.join(BASE_DIR, "recordings")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
os.makedirs(RECORDING_DIR, exist_ok=True)
app = Flask(__name__, template_folder=BASE_DIR)
# Secret key and login credentials are now read from environment variables
# instead of being hardcoded, so they never end up in the GitHub repo.
# Set these in a local .env file (see .env.example) before running.
app.secret_key = os.environ.get('ATM_SECRET_KEY', secrets.token_hex(16))
DB_PATH = os.path.join(BASE_DIR, "atm_security.db")

VALID_USER = os.environ.get('ATM_ADMIN_USER', 'Admin')
VALID_PASS = os.environ.get('ATM_ADMIN_PASS')
if not VALID_PASS:
    raise RuntimeError(
        "ATM_ADMIN_PASS environment variable is not set. "
        "Create a .env file from .env.example and set your own password."
    )

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

def login_required_page(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated

ATM_CONFIGS = {
    'ATM-001': {'name': 'Main Entrance', 'camera_index': 0, 'use_demo': False, 'location': 'Building A - Ground Floor'},
    'ATM-002': {'name': 'Side Lobby',   'camera_index': -1, 'use_demo': True,  'location': 'Building A - First Floor'},
    'ATM-003': {'name': 'Parking Area', 'camera_index': -1, 'use_demo': True,  'location': 'Building B - Parking Lot'},
}

class ATMCamera:
    def __init__(self, atm_id, config):
        self.atm_id = atm_id
        self.name = config['name']
        self.location = config['location']
        self.camera_index = config['camera_index']
        self.use_demo = config.get('use_demo', True)
        self.cap = None
        self.running = False
        self.thread = None
        self.frame = None
        self.demo_t = 0
        self.recording = False
        self.rec_frames = []
        self.rec_start_time = None
        self.prev_alert = False
        self.data = {'persons': 0, 'alert': False, 'status': 'OFFLINE', 'threat_level': 'LOW', 'threat_score': 0}

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.thread.start()

    def _demo_frame(self):
        t = self.demo_t
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (20, 20, 40)
        y_pos = int(180 + 80 * np.sin(t * 0.5))
        x_pos = int(320 + 100 * np.cos(t * 0.3))
        cv2.circle(frame, (x_pos, y_pos), 60, (60, 120, 200), -1)
        cv2.circle(frame, (x_pos-15, y_pos-10), 15, (80, 140, 220), -1)
        cv2.circle(frame, (x_pos+15, y_pos-10), 15, (80, 140, 220), -1)
        cv2.rectangle(frame, (220, 30), (420, 130), (0, 255, 255), 3)
        cv2.rectangle(frame, (220, 30), (420, 130), (0, 255, 255), -1)
        cv2.putText(frame, self.atm_id, (230, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        cv2.putText(frame, "DEMO", (550, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        cv2.line(frame, (0, 180), (640, 180), (0, 0, 255), 3)
        cv2.putText(frame, "<<< RESTRICTED >>>", (10, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        gps_map = {'ATM-001': 'Lat: 19.0760 | Long: 72.8777', 'ATM-002': 'Lat: 19.0765 | Long: 72.8780', 'ATM-003': 'Lat: 19.0755 | Long: 72.8770'}
        gps = gps_map.get(self.atm_id, '')
        cv2.rectangle(frame, (380, 450), (640, 480), (0, 0, 0), -1)
        cv2.putText(frame, gps, (390, 468), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        return frame

    def _capture_loop(self):
        if not self.use_demo:
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                self.use_demo = True

        face_cascade = None
        if not self.use_demo:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

        while self.running:
            if self.use_demo:
                self.demo_t += 0.05
                frame = self._demo_frame()
                self.data['persons'] = 1 if int(self.demo_t * 10) % 20 != 0 else 2
                self.data['alert'] = (int(self.demo_t) % 8 == 0)
                self.data['status'] = 'ALERT' if self.data['alert'] else 'SECURE'
                self.data['threat_level'] = 'HIGH' if self.data['alert'] else ('MEDIUM' if self.data['persons'] > 1 else 'LOW')
                self.data['threat_score'] = 80 if self.data['alert'] else (50 if self.data['persons'] > 1 else 10)
                if self.data['alert'] and not self.prev_alert:
                    self.save_screenshot()
                    add_alert('LINE_CROSS', 'CRITICAL', 'Person crossed restricted line!', self.atm_id)
                    if not self.recording:
                        self.start_recording()
                elif not self.data['alert'] and self.prev_alert and self.recording:
                    self.stop_recording()
                self.prev_alert = self.data['alert']
                _, buf = cv2.imencode('.jpg', frame)
                self.frame = buf.tobytes()
                if self.recording:
                    self.rec_frames.append(self.frame)
                time.sleep(0.05)
                continue

            ret, frame = self.cap.read()
            if not ret:
                continue
            frame = cv2.resize(frame, (640, 480))
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = []
            if face_cascade and not face_cascade.empty():
                faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(60,60), maxSize=(300,300))
            cv2.rectangle(frame, (220, 30), (420, 130), (0, 255, 255), 3)
            cv2.rectangle(frame, (220, 30), (420, 130), (0, 255, 255), -1)
            cv2.putText(frame, self.atm_id, (230, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
            cv2.line(frame, (0, 180), (640, 180), (0, 0, 255), 3)
            line_crossed = False
            for (x, y, w, h) in faces:
                color = (0, 0, 255) if y + h > 180 else (0, 255, 0)
                if y + h > 180:
                    line_crossed = True
                cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            self.data['persons'] = len(faces)
            self.data['alert'] = line_crossed
            self.data['status'] = 'ALERT' if line_crossed else 'SECURE'
            self.data['threat_level'] = 'HIGH' if line_crossed else ('MEDIUM' if len(faces) > 1 else 'LOW')
            self.data['threat_score'] = 80 if line_crossed else (50 if len(faces) > 1 else 10)
            if line_crossed and not self.prev_alert:
                self.save_screenshot()
                add_alert('LINE_CROSS', 'CRITICAL', 'Person crossed restricted line!', self.atm_id)
                if not self.recording:
                    self.start_recording()
            elif not line_crossed and self.prev_alert and self.recording:
                self.stop_recording()
            self.prev_alert = line_crossed
            _, buf = cv2.imencode('.jpg', frame)
            self.frame = buf.tobytes()
            if self.recording:
                self.rec_frames.append(self.frame)
            time.sleep(0.033)

    def save_screenshot(self):
        if self.frame is None:
            return None
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(SCREENSHOT_DIR, f"{self.atm_id}_{ts}.jpg")
        with open(path, 'wb') as f:
            f.write(self.frame)
        return path

    def start_recording(self):
        if self.recording:
            return False
        self.recording = True
        self.rec_frames = []
        self.rec_start_time = datetime.now()
        return True

    def stop_recording(self):
        if not self.recording:
            return None
        self.recording = False
        if not self.rec_frames:
            self.rec_frames = []
            return None
        ts = self.rec_start_time.strftime("%Y%m%d_%H%M%S")
        path = os.path.join(RECORDING_DIR, f"{self.atm_id}_{ts}.avi")
        first = cv2.imdecode(np.frombuffer(self.rec_frames[0], np.uint8), cv2.IMREAD_COLOR)
        if first is None:
            self.rec_frames = []
            return None
        h, w = first.shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(path, fourcc, 20.0, (w, h))
        for fdata in self.rec_frames:
            frame = cv2.imdecode(np.frombuffer(fdata, np.uint8), cv2.IMREAD_COLOR)
            if frame is not None:
                out.write(frame)
        out.release()
        self.rec_frames = []
        return path

    def stop(self):
        if self.recording:
            self.stop_recording()
        self.running = False
        if self.cap:
            self.cap.release()

class CameraManager:
    def __init__(self):
        self.cameras = {}
    def add(self, atm_id, config):
        self.cameras[atm_id] = ATMCamera(atm_id, config)
    def get(self, atm_id):
        return self.cameras.get(atm_id)
    def ensure_running(self, atm_id):
        cam = self.get(atm_id)
        if cam and not cam.running:
            cam.start()
    def all(self):
        return list(self.cameras.values())

manager = CameraManager()
for aid, cfg in ATM_CONFIGS.items():
    manager.add(aid, cfg)


def init_database():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, alert_type TEXT,
        severity TEXT, description TEXT, location TEXT, resolved INTEGER DEFAULT 0
    )''')
    try:
        c.execute("SELECT resolved FROM alerts LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE alerts ADD COLUMN resolved INTEGER DEFAULT 0")
        print("[+] Migrated database: added resolved column")
    conn.commit()
    conn.close()

def add_alert(alert_type, severity, description, location='ATM-001'):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('INSERT INTO alerts (timestamp, alert_type, severity, description, location) VALUES (?,?,?,?,?)',
              (ts, alert_type, severity, description, location))
    conn.commit()
    conn.close()

def get_alerts(limit=20, location=None, resolved=None):
    if not os.path.exists(DB_PATH):
        return []
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    query = 'SELECT * FROM alerts WHERE 1=1'
    params = []
    if location:
        query += ' AND location=?'
        params.append(location)
    if resolved is not None:
        query += ' AND resolved=?'
        params.append(resolved)
    query += ' ORDER BY id DESC LIMIT ?'
    params.append(limit)
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows

def get_stats():
    if not os.path.exists(DB_PATH):
        return {}
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    stats = {}
    for atm in ATM_CONFIGS:
        s = {'total': 0, 'critical': 0, 'active': 0}
        c.execute("SELECT COUNT(*) FROM alerts WHERE location=?", (atm,))
        s['total'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE location=? AND severity='CRITICAL'", (atm,))
        s['critical'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE location=? AND resolved=0", (atm,))
        s['active'] = c.fetchone()[0]
        stats[atm] = s
    conn.close()
    return stats

def get_analytics(days=7):
    if not os.path.exists(DB_PATH):
        return {}
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    result = {'daily': {}, 'by_type': {}, 'by_atm': {}, 'total': 0}
    for i in range(days-1, -1, -1):
        d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        c.execute("SELECT COUNT(*) FROM alerts WHERE DATE(timestamp)=?", (d,))
        result['daily'][d] = c.fetchone()[0]
    c.execute("SELECT alert_type, COUNT(*) FROM alerts GROUP BY alert_type")
    result['by_type'] = dict(c.fetchall())
    c.execute("SELECT location, COUNT(*) FROM alerts GROUP BY location")
    result['by_atm'] = dict(c.fetchall())
    c.execute("SELECT COUNT(*) FROM alerts")
    result['total'] = c.fetchone()[0]
    conn.close()
    return result

def generate_video(atm_id):
    cam = manager.get(atm_id)
    placeholder = None
    while True:
        if cam and cam.frame is not None:
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + cam.frame + b'\r\n')
        else:
            if placeholder is None:
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(blank, f"{atm_id} - No Feed", (180, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
                _, buf = cv2.imencode('.jpg', blank)
                placeholder = buf.tobytes()
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + placeholder + b'\r\n')
        time.sleep(0.033)

@app.route('/')
def index():
    return render_template('dashboard_live.html')

@app.route('/video_feed/<atm_id>')
@login_required
def video_feed(atm_id):
    manager.ensure_running(atm_id)
    return Response(generate_video(atm_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/atms')
@login_required
def api_atms():
    data = []
    for aid, cfg in ATM_CONFIGS.items():
        cam = manager.get(aid)
        d = {'id': aid, 'name': cfg['name'], 'location': cfg['location']}
        if cam:
            d['status'] = cam.data.get('status', 'OFFLINE')
            d['persons'] = cam.data.get('persons', 0)
            d['threat_level'] = cam.data.get('threat_level', 'LOW')
            d['threat_score'] = cam.data.get('threat_score', 0)
            d['online'] = cam.running
        else:
            d.update({'status': 'OFFLINE', 'persons': 0, 'threat_level': 'LOW', 'threat_score': 0, 'online': False})
        data.append(d)
    return jsonify(data)

@app.route('/api/atm/<atm_id>')
@login_required
def api_atm(atm_id):
    cam = manager.get(atm_id)
    if not cam:
        return jsonify({'error': 'Not found'}), 404
    return jsonify({'id': atm_id, 'name': cam.name, 'location': cam.location,
        'status': cam.data.get('status', 'OFFLINE'), 'persons': cam.data.get('persons', 0),
        'threat_level': cam.data.get('threat_level', 'LOW'), 'threat_score': cam.data.get('threat_score', 0),
        'online': cam.running})

@app.route('/api/alerts')
@login_required
def api_alerts():
    location = request.args.get('atm')
    limit = request.args.get('limit', 30, type=int)
    resolved = request.args.get('resolved')
    if resolved is not None:
        resolved = int(resolved)
    rows = get_alerts(limit=limit, location=location, resolved=resolved)
    return jsonify([{'id': r[0], 'timestamp': r[1], 'type': r[2], 'severity': r[3],
        'description': r[4], 'location': r[5], 'resolved': bool(r[6])} for r in rows])

@app.route('/api/alerts/active')
@login_required
def api_alerts_active():
    rows = get_alerts(limit=50, resolved=0)
    return jsonify([{'id': r[0], 'timestamp': r[1], 'type': r[2], 'severity': r[3],
        'description': r[4], 'location': r[5], 'resolved': bool(r[6])} for r in rows])

@app.route('/api/stats')
@login_required
def api_stats():
    stats = get_stats()
    for cam in manager.all():
        if cam.atm_id in stats:
            stats[cam.atm_id]['persons'] = cam.data.get('persons', 0)
            stats[cam.atm_id]['status'] = cam.data.get('status', 'OFFLINE')
            stats[cam.atm_id]['online'] = cam.running
    return jsonify(stats)

@app.route('/api/analytics')
@login_required
def api_analytics():
    return jsonify(get_analytics())

@app.route('/api/alert', methods=['POST'])
@login_required
def api_alert():
    data = request.json
    add_alert(data.get('type', 'ALERT'), data.get('severity', 'WARNING'),
              data.get('description', ''), data.get('location', 'ATM-001'))
    return jsonify({'status': 'success'})

@app.route('/api/alert/<int:alert_id>/resolve', methods=['POST'])
@login_required
def api_alert_resolve(alert_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE alerts SET resolved=1 WHERE id=?", (alert_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})

@app.route('/login')
def login_page():
    return render_template('dashboard_live.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    if data and data.get('username') == VALID_USER and data.get('password') == VALID_PASS:
        session['logged_in'] = True
        return jsonify({'status': 'ok'})
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.pop('logged_in', None)
    return jsonify({'status': 'ok'})

@app.route('/api/check-auth')
def api_check_auth():
    return jsonify({'logged_in': session.get('logged_in', False)})

@app.route('/api/alerts/date')
@login_required
def api_alerts_date():
    start = request.args.get('start')
    end = request.args.get('end')
    atm = request.args.get('atm')
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    query = 'SELECT * FROM alerts WHERE 1=1'
    params = []
    if start:
        query += ' AND DATE(timestamp) >= ?'
        params.append(start)
    if end:
        query += ' AND DATE(timestamp) <= ?'
        params.append(end)
    if atm:
        query += ' AND location=?'
        params.append(atm)
    query += ' ORDER BY id DESC LIMIT 200'
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return jsonify([{'id':r[0],'timestamp':r[1],'type':r[2],'severity':r[3],'description':r[4],'location':r[5],'resolved':bool(r[6])} for r in rows])

if __name__ == '__main__':
    init_database()
    for cam in manager.all():
        cam.start()
    print("="*60)
    print("ATM SECURITY SYSTEM - MULTI-ATM MONITORING")
    print("="*60)
    print("  Login: Admin / admin@123")
    for aid, cfg in ATM_CONFIGS.items():
        mode = "CAMERA" if not cfg['use_demo'] else "SIMULATED"
        print(f"  {aid}: {cfg['name']} [{mode}]")
    print()
    print("  Dashboard: http://localhost:5000")
    print("="*60)
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
