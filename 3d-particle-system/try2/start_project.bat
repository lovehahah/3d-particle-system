@echo off

REM Set current directory
set "CURRENT_DIR=%~dp0"

REM Start frontend HTTP server
start "Frontend HTTP Server" cmd /k "cd /d "%CURRENT_DIR%" && python -m http.server 8000"
echo Frontend HTTP Server started: http://localhost:8000

REM Start backend gesture server
set "BACKEND_DIR=%CURRENT_DIR%backend"
start "Backend Gesture Server" cmd /k "cd /d "%BACKEND_DIR%" && python gesture_server.py"
echo Backend Gesture Server started: http://localhost:5000

echo ================================
echo Project started successfully!
echo Frontend URL: http://localhost:8000/test.html
echo ================================
echo Do not close these command windows!
echo To stop the services, close all command windows.
echo ================================

REM Open browser preview
start http://localhost:8000/test.html

REM Exit the script
exit
