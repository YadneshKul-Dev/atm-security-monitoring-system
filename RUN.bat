@echo off
title ATM Security System - Multi-ATM Dashboard
cd /d "%~dp0"
echo ============================================
echo   ATM SECURITY SYSTEM - MULTI-ATM
echo ============================================
echo.

if not exist ".env" (
    echo [SETUP REQUIRED] No .env file found.
    echo Copy .env.example to .env and set your own
    echo ATM_ADMIN_USER / ATM_ADMIN_PASS / ATM_SECRET_KEY first.
    echo.
    pause
    exit /b 1
)

echo  Login with the username/password you set in .env
echo.
echo  ATMs:
echo    ATM-001: Main Entrance (Camera)
echo    ATM-002: Side Lobby    (Simulated)
echo    ATM-003: Parking Area  (Simulated)
echo.
python server_final.py
if %errorlevel% neq 0 (
    echo [ERROR] Failed to start. Try: cd "%~dp0" ^&^& python server_final.py
    pause
)
pause
