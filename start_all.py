# Complete ATM Security Backend
# Run this to start everything

print("=" * 60)
print("SMART ATM SECURITY & SAFETY MONITORING SYSTEM")
print("=" * 60)
print()
print("Starting backend services...")
print()

# Start Flask server in background
import subprocess
import time
import os

# Change to project directory (uses the folder this script lives in,
# instead of a hardcoded personal path, so it works on any machine/OS)
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Start Flask server
print("[1/2] Starting Flask Dashboard Server...")
flask_process = subprocess.Popen(
    ["python", "-m", "flask", "run", "--host=0.0.0.0", "--port=5000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)

time.sleep(2)

print("[2/2] Starting Security Monitoring System...")
security_process = subprocess.Popen(
    ["python", "advanced_main.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)

print()
print("=" * 60)
print("ALL SERVICES STARTED!")
print("=" * 60)
print()
print("Dashboard: http://localhost:5000")
print("Security System: Running (check new window)")
print()
print("Press Ctrl+C to stop all services")
print("=" * 60)

# Keep script running
try:
    flask_process.wait()
except KeyboardInterrupt:
    flask_process.terminate()
    security_process.terminate()
    print("\nAll services stopped.")