from flask import Flask, render_template
import os


app = Flask(__name__)

base_dir = os.path.dirname(os.path.abspath(__file__))
log_file = os.path.join(base_dir, "alert_log.txt")


@app.route('/')
def dashboard():
    alerts = read_alerts()
    return render_template('dashboard.html', alerts=alerts)


def read_alerts():
    alerts = []
    log_file_path = get_log_file_path()
    
    if not os.path.exists(log_file_path):
        return []
    
    try:
        with open(log_file_path, "r") as f:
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


def get_log_file_path():
    return log_file


def main():
    print("=" * 60)
    print("ATM SECURITY DASHBOARD")
    print("=" * 60)
    print("Starting Flask dashboard...")
    print()
    print("Open your browser and go to: http://localhost:5000")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    
    app.run(debug=False, host='0.0.0.0', port=5000)


if __name__ == "__main__":
    main()