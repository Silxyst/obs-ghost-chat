"""GitHub release check + download/install for OBS Ghost Chat (EXE-only updater)."""

import json
import os
import subprocess
import sys
import urllib.request
from dataclasses import dataclass

from overlay_core import APP_VERSION, BASE_DIR, GITHUB_LATEST_API, OFFICIAL_RELEASE_URL

APP_NAME = "OBSGhostChat"
EXE_ASSET = "OBSGhostChat.exe"


@dataclass
class ReleaseInfo:
    version: str          # e.g. "1.3.7" (no leading v)
    tag: str              # e.g. "v1.3.7"
    name: str
    notes: str
    html_url: str
    exe_url: str
    sha_url: str = ""     # kept for backward compatibility (unused)


def _parse_version(v: str) -> tuple[int, ...]:
    v = (v or "").strip().lstrip("vV")
    parts = []
    for p in v.replace("-", ".").split("."):
        try:
            parts.append(int(p))
        except ValueError:
            break
    parts = (parts or [0]) + [0] * (3 - len(parts or [0]))
    return tuple(parts[:4])


def is_newer(latest: str, current: str = APP_VERSION) -> bool:
    return _parse_version(latest) > _parse_version(current)


def can_self_update() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_target_exe_path() -> str:
    return sys.executable if can_self_update() else ""


def fetch_latest_release(timeout: int = 10) -> ReleaseInfo:
    req = urllib.request.Request(
        GITHUB_LATEST_API,
        headers={
            "User-Agent": f"OBSGhostChat/{APP_VERSION}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    tag = (data.get("tag_name") or "").strip()
    version = tag.lstrip("vV")
    assets = {
        (a.get("name") or ""): (a.get("browser_download_url") or "")
        for a in data.get("assets", [])
        if a.get("name")
    }

    exe_url = assets.get(EXE_ASSET, "")
    if not exe_url:
        # Fallback: pick the first .exe asset from the release.
        for name, url in assets.items():
            if name.lower().endswith(".exe") and url:
                exe_url = url
                break

    if not version or not exe_url:
        raise RuntimeError("Release incompleta: não encontrei o arquivo EXE para atualização.")

    return ReleaseInfo(
        version=version,
        tag=tag,
        name=data.get("name") or tag,
        notes=(data.get("body") or "").strip(),
        html_url=data.get("html_url") or OFFICIAL_RELEASE_URL,
        exe_url=exe_url,
        sha_url="",
    )


def updates_dir() -> str:
    d = os.path.join(BASE_DIR, "updates")
    os.makedirs(d, exist_ok=True)
    return d


def _is_valid_windows_exe(path: str) -> bool:
    try:
        if os.path.getsize(path) < 1024 * 1024:  # sanity: app exe is much larger
            return False
        with open(path, "rb") as f:
            return f.read(2) == b"MZ"
    except Exception:
        return False


def download_file(url: str, dest: str, progress_cb=None, timeout: int = 30) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": f"OBSGhostChat/{APP_VERSION}"})
    parent = os.path.dirname(os.path.abspath(dest))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = dest + ".download"
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            downloaded = 0
            with open(tmp, "wb") as f:
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        progress_cb(downloaded, total)
        os.replace(tmp, dest)
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def stage_update(release: ReleaseInfo, progress_cb=None) -> str:
    """Download release EXE and do basic validation. Returns path to staged exe."""
    if not release.exe_url:
        raise RuntimeError("URL do EXE de atualização não encontrada.")
    d = updates_dir()
    exe_path = os.path.join(d, EXE_ASSET)
    download_file(release.exe_url, exe_path, progress_cb=progress_cb)
    if not _is_valid_windows_exe(exe_path):
        try:
            os.remove(exe_path)
        except OSError:
            pass
        raise RuntimeError("Download inválido: o arquivo EXE não passou na validação.")
    return exe_path


def _can_write_target_dir(target: str) -> bool:
    try:
        d = os.path.dirname(target)
        probe = os.path.join(d, ".obsghostchat_write_test.tmp")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except Exception:
        return False


def launch_swap_and_restart(staged_exe: str) -> None:
    """Spawn a detached Windows .cmd to swap the frozen exe after exit, then relaunch."""
    if not can_self_update():
        raise RuntimeError("Auto-instalação só está disponível no app instalado (EXE).")

    target = get_target_exe_path()
    if not target or not os.path.exists(target):
        raise RuntimeError("Não foi possível localizar o executável atual para atualizar.")
    if not os.path.exists(staged_exe):
        raise RuntimeError("Arquivo de atualização não encontrado.")
    if not _is_valid_windows_exe(staged_exe):
        raise RuntimeError("Arquivo de atualização inválido. Baixe novamente.")
    if not _can_write_target_dir(target):
        raise RuntimeError(
            "Sem permissão para atualizar nesta pasta (ex.: Program Files). "
            "Feche o app e execute como Administrador, ou mova o OBSGhostChat.exe para uma pasta com permissão de escrita."
        )

    d = updates_dir()
    script = os.path.join(d, "apply_update.cmd")
    backup = target + ".bak"
    log = os.path.join(d, "update.log")
    pid = os.getpid()

    # Escape % for .cmd expansion.
    def _bat(value: str) -> str:
        return str(value).replace("%", "%%")

    content = f"""@echo off
setlocal enableextensions
set "PID={pid}"
set "TARGET={_bat(target)}"
set "STAGED={_bat(staged_exe)}"
set "BACKUP={_bat(backup)}"
set "LOG={_bat(log)}"

echo [%date% %time%] Starting update> "%LOG%"

:waitloop
tasklist /FI "PID eq %PID%" 2>nul | findstr /I "%PID%" >nul
if not errorlevel 1 (
  timeout /t 1 /nobreak >nul
  goto waitloop
)

if not exist "%STAGED%" (
  echo [%date% %time%] Staged file missing>> "%LOG%"
  exit /b 1
)

if exist "%BACKUP%" del /F /Q "%BACKUP%" >> "%LOG%" 2>&1
move /Y "%TARGET%" "%BACKUP%" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [%date% %time%] Failed to move current exe>> "%LOG%"
  goto fail
)

move /Y "%STAGED%" "%TARGET%" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [%date% %time%] Failed to move staged exe, restoring backup>> "%LOG%"
  move /Y "%BACKUP%" "%TARGET%" >> "%LOG%" 2>&1
  goto fail
)

start "" "%TARGET%"
del "%~f0"
exit /b 0

:fail
echo [%date% %time%] Update failed>> "%LOG%"
exit /b 1
"""
    with open(script, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(content)

    creationflags = 0x08000000  # CREATE_NO_WINDOW
    subprocess.Popen(
        ["cmd.exe", "/c", script],
        creationflags=creationflags,
        close_fds=True,
        cwd=d,
    )
