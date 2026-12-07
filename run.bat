@echo off
REM Start the app on Windows (runs setup first on a new machine).
REM To use another port:  set PORT=9000 && run.bat
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0manage.py" run
) else (
    python "%~dp0manage.py" run
)
