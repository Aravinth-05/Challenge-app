@echo off
REM One-command setup on Windows: venv, dependencies, frontend build, tests.
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0manage.py" setup
) else (
    python "%~dp0manage.py" setup
)
