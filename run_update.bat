@echo off
rem SA Remote Jobs auto-update — scheduled via Windows Task Scheduler.
rem Logs to logs\update.log. UTF-8 stdout to avoid cp1252 crashes.
cd /d "C:\Users\DELL\OneDrive\Desktop\Jobs Board"
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
echo === UPDATE %date% %time% === >> logs\update.log
"C:\Users\DELL\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" scripts\update_pipeline.py >> logs\update.log 2>&1
set PIPELINE_EXIT=%errorlevel%
echo Exit code: %PIPELINE_EXIT% >> logs\update.log
exit /b %PIPELINE_EXIT%
