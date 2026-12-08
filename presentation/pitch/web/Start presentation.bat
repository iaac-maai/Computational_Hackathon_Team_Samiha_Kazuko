@echo off
rem Lux Map pitch - opens the presentation in your browser (works offline).
cd /d "%~dp0"
start "" http://localhost:8800/
py -3 -m http.server 8800
