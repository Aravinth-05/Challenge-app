@echo off
REM Start the app plus a public tunnel link for friends (needs cloudflared).
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0manage.py" share
) else (
    python "%~dp0manage.py" share
)
