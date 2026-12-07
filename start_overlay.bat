@echo off
cd /d "%~dp0"
where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "%~dp0chat_overlay.py"
) else (
    start "" pyw -3 "%~dp0chat_overlay.py"
)
