@echo off
REM Stop a leftover copy of the app that is still using the port (default 8000).
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0manage.py" stop
) else (
    python "%~dp0manage.py" stop
)
