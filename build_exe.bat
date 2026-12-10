@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --noconsole --onefile --name "OBSGhostChat" --icon "assets\icon.ico" --version-file "version_info.txt" --add-data "assets;assets" --add-data "themes.py;." --add-data "overlay_core.py;." --add-data "settings_ui.py;." --add-data "login_helper.py;." chat_overlay.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo.
echo Gerando SHA256...
powershell -NoProfile -Command "Get-FileHash -Algorithm SHA256 'dist\OBSGhostChat.exe' | Format-List" > dist\OBSGhostChat.exe.sha256.txt
type dist\OBSGhostChat.exe.sha256.txt
echo.
echo Build complete: dist\OBSGhostChat.exe
echo Hash: dist\OBSGhostChat.exe.sha256.txt
pause
