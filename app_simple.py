from flask import Flask, render_template
import os

app = Flask(__name__)

@app.route('/')
def dashboard():
    return render_template('dashboard_pro.html')

if __name__ == "__main__":
    print("=" * 60)
    print("ATM SECURITY DASHBOARD")
    print("=" * 60)
    print("Open browser: http://localhost:5000")
    print("=" * 60)
    app.run(debug=False, host='0.0.0.0', port=5000)