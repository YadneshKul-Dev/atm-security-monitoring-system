from flask import Flask, render_template, jsonify, request, Response
import sqlite3
import os
import json
import time
from datetime import datetime
from collections import defaultdict

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "atm_security.db")
LOG_PATH = os.path.join(BASE_DIR, "alert_log.txt")

# ========================================
# DATABASE HELPERS
# ========================================

def init_db():
    """Initialize database"""
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS alerts
                     (id INTEGER PRIMARY KEY, timestamp TEXT, alert_type TEXT,
                      severity TEXT, description TEXT, location TEXT, image_path TEXT)''')
        conn.commit()
        conn.close()

def get_alerts(limit=50):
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
        c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='PERSON_DETECTED'")
        stats['persons'] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='LOITERING'")
        stats['loitering'] = c.fetchone()[0]
    except:
        pass
    conn.close()
    return stats

def get_day_wise():
    if not os.path.exists(DB_PATH):
        return {}
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT DATE(timestamp) as day, COUNT(*) as count
                 FROM alerts GROUP BY DATE(timestamp) ORDER BY day DESC LIMIT 7''')
    results = c.fetchall()
    conn.close()
    return {r[0]: r[1] for r in results}

# ========================================
# ROUTES
# ========================================

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/dashboard')
def dashboard():
    """Alternative dashboard route"""
    return render_template('dashboard.html')

# ========================================
# API ENDPOINTS
# ========================================

@app.route('/api/stats')
def api_stats():
    """Get system statistics"""
    return jsonify(get_stats())

@app.route('/api/alerts')
def api_alerts():
    """Get recent alerts"""
    limit = request.args.get('limit', 20, type=int)
    alerts = get_alerts(limit)
    return jsonify([{
        'id': a[0], 'timestamp': a[1], 'type': a[2], 
        'severity': a[3], 'description': a[4], 'location': a[5]
    } for a in alerts])

@app.route('/api/alerts/add', methods=['POST'])
def api_add_alert():
    """Add new alert"""
    data = request.json
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''INSERT INTO alerts (timestamp, alert_type, severity, description, location)
                 VALUES (?, ?, ?, ?, ?)''',
              (timestamp, data.get('type', 'SYSTEM'), data.get('severity', 'INFO'),
               data.get('description', ''), data.get('location', 'ATM-001')))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})

@app.route('/api/day-wise')
def api_day_wise():
    """Get day-wise alert counts"""
    return jsonify(get_day_wise())

@app.route('/api/status')
def api_status():
    """Get current system status"""
    return jsonify({
        'status': 'ACTIVE',
        'camera': 'ONLINE',
        'ai_detection': 'ENABLED',
        'location': 'ATM-001',
        'latitude': '19.0760',
        'longitude': '72.8777'
    })

@app.route('/api/threat-level')
def api_threat_level():
    """Get threat assessment"""
    stats = get_stats()
    if stats['critical'] > 0:
        return jsonify({'level': 'HIGH', 'score': 80})
    elif stats['loitering'] > 0:
        return jsonify({'level': 'MEDIUM', 'score': 50})
    else:
        return jsonify({'level': 'LOW', 'score': 10})

# ========================================
# MAIN
# ========================================

if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("ATM SECURITY DASHBOARD - BACKEND READY")
    print("=" * 60)
    print("Server running at: http://localhost:5000")
    print("API Endpoints:")
    print("  - /api/stats        - System statistics")
    print("  - /api/alerts       - Recent alerts")
    print("  - /api/status       - Current status")
    print("  - /api/threat-level - Threat level")
    print("  - /api/day-wise     - Daily breakdown")
    print("=" * 60)
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)