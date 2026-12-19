@echo off
cd /d "%~dp0"
REM Build from the spec so the size optimizations (excludes, locale/debug pruning) actually apply.
python -m PyInstaller --noconfirm --clean OBSGhostChat.spec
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
