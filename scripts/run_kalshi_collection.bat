@echo off
setlocal

cd /d "%~dp0.."
if errorlevel 1 exit /b 1

if not exist "logs" mkdir "logs"

set "LOG=logs\kalshi_collection.log"

echo. >> "%LOG%"
echo ============================================================ >> "%LOG%"
echo START: %date% %time% >> "%LOG%"

python -m src.kalshi.collect_events >> "%LOG%" 2>&1
if errorlevel 1 goto collection_failed

python -m src.kalshi.build_research_calendar >> "%LOG%" 2>&1
if errorlevel 1 goto calendar_failed

echo SUCCESS: %date% %time% >> "%LOG%"
exit /b 0

:collection_failed
echo ERROR: Collector returned a failure. Calendar build skipped. >> "%LOG%"
exit /b 1

:calendar_failed
echo ERROR: Calendar builder returned a failure. >> "%LOG%"
exit /b 1