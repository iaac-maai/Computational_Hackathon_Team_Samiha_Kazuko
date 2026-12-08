@echo off
rem Lux Map - LED show. Double-click to start. Stand in front of the webcam.
cd /d "%~dp0"
".venv\Scripts\python.exe" "led_wall\webcam\led_show.py" --no-send %*
if errorlevel 1 pause
