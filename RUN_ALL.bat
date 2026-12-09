@echo off
REM Runs the experiments. Double-click runs the 2-minute test. "RUN_ALL.bat all" runs everything (most of a day, GPU).
REM First install the environment: see SETUP.md. Nothing here changes the saved results.
cd /d "%~dp0"
python run_all.py check
if errorlevel 1 goto :fail
if "%~1"=="" (python run_all.py quick) else (python run_all.py %*)
if errorlevel 1 goto :fail
echo ===== DONE =====
pause
exit /b 0
:fail
echo ===== FAILED: see the message above and the troubleshooting section of SETUP.md =====
pause
exit /b 1
