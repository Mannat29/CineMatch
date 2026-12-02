@echo off
cd /d %~dp0
echo [1/4] Installing packages...
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env >nul
  echo Paste your TMDB key in .env, save, then run run_all.bat again.
  notepad .env
  pause
  exit /b
)
findstr /c:"your_key_here" .env >nul && (
  echo Key not set in .env yet. Paste it, save, run again.
  notepad .env
  pause
  exit /b
)
echo [2/4] Fetching titles from TMDB (can take several minutes)...
python src\fetch_data.py
if not exist data\raw\titles.jsonl (
  echo Fetch failed - check internet / see README troubleshooting.
  pause
  exit /b
)
echo [3/4] Running PySpark pipeline...
python src\pipeline.py
echo [4/4] Starting app at http://localhost:5000
start http://localhost:5000
python api\app.py
