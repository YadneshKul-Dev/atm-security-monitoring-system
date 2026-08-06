"""
ATM Security System - DEMO MODE (No Camera Required)
Shows what the system output looks like
"""

import os
import sqlite3
from datetime import datetime
from collections import deque


def simulate_system():
    print("\n" + "=" * 60)
    print("ADVANCED ATM SECURITY & SAFETY MONITORING SYSTEM")
    print("Version 2.0 - DEMO MODE")
    print("=" * 60)
    print()
    print("Initializing system...")
    print()
    
    db_path = "atm_security.db"
    log_file = "alert_log.txt"
    
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS alerts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  timestamp TEXT, alert_type TEXT, severity TEXT,
                  description TEXT, location TEXT)''')
    conn.commit()
    
    print("[OK] Database initialized")
    print("[OK] Face detection module loaded")
    print("[OK] Motion detection module loaded")
    print("[OK] Video recording ready")
    print("[OK] Email alerts ready")
    print("[OK] SMS alerts ready")
    print()
    
    print("=" * 60)
    print("SIMULATION STARTED")
    print("=" * 60)
    print()
    
    alert_cooldown = deque(maxlen=10)
    
    demo_scenarios = [
        {"time": "08:00:00", "event": "No Activity", "persons": 0},
        {"time": "08:05:23", "event": "PERSON_DETECTED", "persons": 1},
        {"time": "08:05:45", "event": "RESTRICTED_LINE_CROSSED", "persons": 1},
        {"time": "08:08:12", "event": "LOITERING DETECTED", "persons": 1},
        {"time": "08:15:00", "event": "Person left zone", "persons": 0},
        {"time": "09:30:15", "event": "MULTIPLE_PERSONS", "persons": 2},
        {"time": "09:30:20", "event": "Recording started", "persons": 2},
        {"time": "09:32:00", "event": "Recording stopped", "persons": 0},
        {"time": "12:45:00", "event": "PERSON_DETECTED", "persons": 1},
        {"time": "14:20:00", "event": "PANIC ALERT", "persons": 1},
        {"time": "14:20:30", "event": "Panic alert cleared", "persons": 0},
    ]
    
    for scenario in demo_scenarios:
        timestamp = f"2024-04-20 {scenario['time']}"
        
        print(f"[{scenario['time']}] {scenario['event']}")
        
        if scenario['event'] in ['PERSON_DETECTED', 'RESTRICTED_LINE_CROSSED', 'LOITERING', 'MULTIPLE_PERSONS']:
            severity = "INFO"
            if scenario['event'] == 'RESTRICTED_LINE_CROSSED':
                severity = "WARNING"
            elif scenario['event'] == 'MULTIPLE_PERSONS':
                severity = "HIGH"
            elif scenario['event'] == 'LOITERING':
                severity = "MEDIUM"
            
            c.execute('''INSERT INTO alerts (timestamp, alert_type, severity, description, location)
                         VALUES (?, ?, ?, ?, ?)''',
                     (timestamp, scenario['event'], severity,
                      f"{scenario['persons']} person(s) detected", "ATM-01"))
            conn.commit()
            
            log_entry = f"[{timestamp}] - {scenario['event']}: {scenario['persons']} person(s) detected\n"
            with open(log_file, "a") as f:
                f.write(log_entry)
    
    print()
    print("=" * 60)
    print("SIMULATION COMPLETE - Generating Report")
    print("=" * 60)
    print()
    
    c.execute("SELECT COUNT(*) FROM alerts")
    total = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM alerts WHERE severity='CRITICAL'")
    critical = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='PERSON_DETECTED'")
    persons = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM alerts WHERE alert_type='LOITERING'")
    loitering = c.fetchone()[0]
    
    c.execute("SELECT alert_type, COUNT(*) FROM alerts GROUP BY alert_type")
    breakdown = c.fetchall()
    
    print("-" * 60)
    print("STATISTICS REPORT")
    print("-" * 60)
    print(f"Total Alerts:        {total}")
    print(f"Critical Alerts:     {critical}")
    print(f"Person Detections:   {persons}")
    print(f"Loitering Events:   {loitering}")
    print()
    print("Alert Breakdown:")
    for alert_type, count in breakdown:
        print(f"  {alert_type:<25} {count}")
    
    print()
    print("-" * 60)
    print("RECENT ALERTS (Last 5)")
    print("-" * 60)
    
    c.execute("SELECT timestamp, alert_type, severity, description FROM alerts ORDER BY id DESC LIMIT 5")
    alerts = c.fetchall()
    
    for alert in alerts:
        print(f"[{alert[0]}] {alert[1]}")
        print(f"  Severity: {alert[2]}")
        print(f"  Description: {alert[3]}")
        print()
    
    conn.close()
    
    print("=" * 60)
    print("SYSTEM READY FOR PRODUCTION")
    print("=" * 60)
    print()
    print("To run with webcam:")
    print("  python advanced_main.py")
    print()
    print("To run dashboard:")
    print("  python advanced_app.py")
    print("  Then open: http://localhost:5000")
    print()
    print("=" * 60)


if __name__ == "__main__":
    simulate_system()