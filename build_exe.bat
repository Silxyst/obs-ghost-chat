@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --noconsole --onefile --name "OBSGhostChat" --add-data "themes.py;." --add-data "overlay_core.py;." --add-data "settings_ui.py;." chat_overlay.py
echo.
echo Build complete: dist\OBSGhostChat.exe
pause
