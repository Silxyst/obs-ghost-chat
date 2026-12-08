@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --noconsole --onefile --name "OBSGhostChat" --icon "assets\icon.ico" --version-file "version_info.txt" --add-data "assets;assets" --add-data "themes.py;." --add-data "overlay_core.py;." --add-data "settings_ui.py;." --add-data "login_helper.py;." chat_overlay.py
echo.
echo Build complete: dist\OBSGhostChat.exe
pause
