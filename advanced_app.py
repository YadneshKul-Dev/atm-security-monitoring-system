from flask import Flask, render_template, jsonify, request
import sqlite3
import os
from datetime import datetime
from collections import defaultdict


app = Flask(__name__)

base_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(base_dir, "atm_security.db")


def get_alerts(limit=50):
    if not os.path.exists(db_path):
        return []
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


def get_day_wise_alerts():
    """Get alerts grouped by day"""
    if not os.path.exists(db_path):
        return {}
    
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Get alerts grouped by date
    c.execute('''SELECT DATE(timestamp) as date, COUNT(*) as count, alert_type 
                 FROM alerts 
                 GROUP BY DATE(timestamp), alert_type
                 ORDER BY date DESC
                 LIMIT 30''')
    
    results = c.fetchall()
    conn.close()
    
    # Group by day
    day_data = defaultdict(lambda: {'total': 0, 'types': {}})
    
    for row in results:
        date = row[0]
        count = row[1]
        alert_type = row[2]
        
        day_data[date]['total'] += count
        day_data[date]['types'][alert_type] = count
    
    return dict(day_data)


def get_weekly_stats():
    """Get last 7 days statistics"""
    if not os.path.exists(db_path):
        return []
    
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    c.execute('''SELECT DATE(timestamp) as date, COUNT(*) as count 
                 FROM alerts 
                 WHERE timestamp >= DATE('now', '-7 days')
                 GROUP BY DATE(timestamp)
                 ORDER BY date''')
    
    results = c.fetchall()
    conn.close()
    
    return [{'date': r[0], 'count': r[1]} for r in results]


@app.route('/')
def dashboard():
    return render_template('dashboard_pro.html', alerts=get_alerts(50), stats=get_statistics(),
                         day_wise=get_day_wise_alerts(),
                         weekly=get_weekly_stats())


@app.route('/api/alerts')
def api_alerts():
    limit = request.args.get('limit', 100, type=int)
    alerts = get_alerts(limit)
    alerts_list = [{'id': a[0], 'timestamp': a[1], 'alert_type': a[2], 'severity': a[3], 'description': a[4], 'location': a[5]} for a in alerts]
    return jsonify(alerts_list)


@app.route('/api/statistics')
def api_statistics():
    return jsonify(get_statistics())


@app.route('/api/day-wise')
def api_day_wise():
    return jsonify(get_day_wise_alerts())


@app.route('/api/weekly')
def api_weekly():
    return jsonify(get_weekly_stats())


@app.route('/api/threat-level')
def api_threat_level():
    return jsonify({'threat_level': 'LOW', 'score': 0})


def main():
    print("=" * 60)
    print("ATM SECURITY DASHBOARD - ENHANCED")
    print("=" * 60)
    print("Open browser: http://localhost:5000")
    print("=" * 60)
    app.run(debug=False, host='0.0.0.0', port=5000)


if __name__ == "__main__":
    main()