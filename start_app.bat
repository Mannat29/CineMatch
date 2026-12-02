@echo off
cd /d %~dp0
echo Starting CineMatch at http://localhost:5000  (uses data already processed in data\output)
start http://localhost:5000
python api\app.py
