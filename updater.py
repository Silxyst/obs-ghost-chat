"""GitHub release checker, downloader, and atomic self-updater for OBS Ghost Chat."""

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from dataclasses import dataclass

from overlay_core import APP_VERSION, BASE_DIR, GITHUB_LATEST_API, OFFICIAL_RELEASE_URL

try:
    import requests
except ImportError:
    requests = None

APP_NAME = "OBSGhostChat"
EXE_ASSET = "OBSGhostChat.exe"
MIN_EXE_BYTES = 1024 * 1024  # 1 MB sanity floor


@dataclass
class ReleaseInfo:
    version: str          # e.g. "1.4.0" (no leading v)
    tag: str              # e.g. "v1.4.0"
    name: str
    notes: str
    html_url: str
    exe_url: str
    exe_size: int = 0
    sha_url: str = ""     # optional .sha256 asset


def _parse_version(v: str) -> tuple[int, ...]:
    v = (v or "").strip().lstrip("vV")
    parts: list[int] = []
    for p in v.replace("-", ".").split("."):
        try:
            parts.append(int(p))
        except ValueError:
            break
    if not parts:
        parts = [0]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:4])


def is_newer(latest: str, current: str = APP_VERSION) -> bool:
    return _parse_version(latest) > _parse_version(current)


def can_self_update() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_target_exe_path() -> str:
    return sys.executable if can_self_update() else ""


def updates_dir() -> str:
    d = os.path.join(BASE_DIR, "updates")
    os.makedirs(d, exist_ok=True)
    return d


def cleanup_old_backup() -> None:
    """Remove leftover .bak executable after a successful self-update."""
    if not can_self_update():
        return
    bak = get_target_exe_path() + ".bak"
    if os.path.exists(bak):
        try:
            os.remove(bak)
        except OSError:
            pass


def _http_get_json(url: str, timeout: int = 12) -> dict:
    headers = {
        "User-Agent": f"{APP_NAME}/{APP_VERSION}",
        "Accept": "application/vnd.github+json",
    }
    if requests is not None:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get_text(url: str, timeout: int = 12) -> str:
    headers = {"User-Agent": f"{APP_NAME}/{APP_VERSION}"}
    if requests is not None:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp.text
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def fetch_latest_release(timeout: int = 12) -> ReleaseInfo:
    """Fetch the latest GitHub release metadata and locate the Windows EXE asset."""
    data = _http_get_json(GITHUB_LATEST_API, timeout=timeout)

    tag = (data.get("tag_name") or "").strip()
    version = tag.lstrip("vV")
    exe_url = ""
    exe_size = 0
    sha_url = ""

    for asset in data.get("assets", []):
        name = (asset.get("name") or "").strip()
        url = (asset.get("browser_download_url") or "").strip()
        if not name or not url:
            continue
        lower = name.lower()
        if name == EXE_ASSET or (not exe_url and lower.endswith(".exe")):
            exe_url = url
            exe_size = int(asset.get("size") or 0)
        elif lower.endswith(".sha256") or "sha256" in lower:
            sha_url = url

    if not version or not exe_url:
        raise RuntimeError(
            "Release incompleta no GitHub: não encontrei o arquivo OBSGhostChat.exe."
        )

    return ReleaseInfo(
        version=version,
        tag=tag,
        name=data.get("name") or tag,
        notes=(data.get("body") or "").strip(),
        html_url=data.get("html_url") or OFFICIAL_RELEASE_URL,
        exe_url=exe_url,
        exe_size=exe_size,
        sha_url=sha_url,
    )


def _is_valid_windows_exe(path: str, expected_size: int = 0) -> bool:
    try:
        size = os.path.getsize(path)
        if size < MIN_EXE_BYTES:
            return False
        if expected_size > 0 and size != expected_size:
            return False
        with open(path, "rb") as f:
            return f.read(2) == b"MZ"
    except OSError:
        return False


def _verify_optional_sha256(exe_path: str, sha_url: str) -> None:
    """Verify SHA256 if the release provides a .sha256 asset; never fails if absent."""
    if not sha_url:
        return
    try:
        text = _http_get_text(sha_url, timeout=10).strip()
    except Exception:
        return
    expected = ""
    for token in text.replace("\r", "\n").split():
        clean = token.strip().lower()
        if len(clean) == 64 and all(c in "0123456789abcdef" for c in clean):
            expected = clean
            break
    if not expected:
        return
    h = hashlib.sha256()
    with open(exe_path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 256), b""):
            h.update(chunk)
    if h.hexdigest().lower() != expected:
        raise RuntimeError("Verificação SHA256 falhou: o download pode estar corrompido.")


def download_file(
    url: str,
    dest: str,
    progress_cb=None,
    cancel_event: threading.Event | None = None,
    timeout: int = 30,
    retries: int = 3,
) -> None:
    """Download a file atomically with progress reporting, retries, and cancellation."""
    parent = os.path.dirname(os.path.abspath(dest))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = dest + ".download"
    headers = {"User-Agent": f"{APP_NAME}/{APP_VERSION}"}
    last_err: Exception | None = None

    for attempt in range(1, retries + 1):
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Download cancelado.")
        try:
            if requests is not None:
                with requests.get(url, headers=headers, stream=True, timeout=timeout) as resp:
                    resp.raise_for_status()
                    total = int(resp.headers.get("Content-Length") or 0)
                    downloaded = 0
                    with open(tmp, "wb") as f:
                        for chunk in resp.iter_content(chunk_size=1024 * 256):
                            if cancel_event and cancel_event.is_set():
                                raise RuntimeError("Download cancelado.")
                            if not chunk:
                                continue
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress_cb:
                                progress_cb(downloaded, total)
            else:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    total = int(resp.headers.get("Content-Length") or 0)
                    downloaded = 0
                    with open(tmp, "wb") as f:
                        while True:
                            if cancel_event and cancel_event.is_set():
                                raise RuntimeError("Download cancelado.")
                            chunk = resp.read(1024 * 256)
                            if not chunk:
                                break
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress_cb:
                                progress_cb(downloaded, total)

            os.replace(tmp, dest)
            return
        except Exception as exc:
            last_err = exc
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            if cancel_event and cancel_event.is_set():
                raise RuntimeError("Download cancelado.") from exc
            if attempt < retries:
                time.sleep(1.5 * attempt)

    raise RuntimeError(f"Falha ao baixar atualização após {retries} tentativas: {last_err}")


def stage_update(
    release: ReleaseInfo,
    progress_cb=None,
    cancel_event: threading.Event | None = None,
) -> str:
    """Download and validate the release EXE. Returns the staged file path."""
    if not release or not release.exe_url:
        raise RuntimeError("URL do EXE de atualização não encontrada.")
    d = updates_dir()
    exe_path = os.path.join(d, EXE_ASSET)
    download_file(
        release.exe_url,
        exe_path,
        progress_cb=progress_cb,
        cancel_event=cancel_event,
    )
    if not _is_valid_windows_exe(exe_path, expected_size=release.exe_size):
        try:
            os.remove(exe_path)
        except OSError:
            pass
        raise RuntimeError("Download inválido ou incompleto: o arquivo EXE não passou na validação.")
    _verify_optional_sha256(exe_path, release.sha_url)
    return exe_path


def _can_write_target_dir(target: str) -> bool:
    try:
        d = os.path.dirname(target)
        probe = os.path.join(d, ".obsghostchat_write_test.tmp")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def launch_swap_and_restart(staged_exe: str) -> None:
    """Spawn a detached Windows .cmd to wait for both PyInstaller parent & child PIDs,
    atomically swap OBSGhostChat.exe with retries, and relaunch."""
    if not can_self_update():
        raise RuntimeError("Auto-instalação só está disponível no executável (.exe).")

    target = get_target_exe_path()
    if not target or not os.path.exists(target):
        raise RuntimeError("Não foi possível localizar o executável atual para atualizar.")
    if not os.path.exists(staged_exe):
        raise RuntimeError("Arquivo de atualização não encontrado.")
    if not _is_valid_windows_exe(staged_exe):
        raise RuntimeError("Arquivo de atualização inválido. Baixe novamente.")
    if not _can_write_target_dir(target):
        raise RuntimeError(
            "Sem permissão para atualizar nesta pasta (ex.: Arquivos de Programas). "
            "Execute como Administrador ou mova o OBSGhostChat.exe para outra pasta."
        )

    d = updates_dir()
    script = os.path.join(d, "apply_update.cmd")
    backup = target + ".bak"
    log = os.path.join(d, "update.log")
    child_pid = os.getpid()
    parent_pid = os.getppid()

    def _bat(value: str) -> str:
        return str(value).replace("%", "%%")

    content = f"""@echo off
setlocal enableextensions enabledelayedexpansion
set "CHILD_PID={child_pid}"
set "PARENT_PID={parent_pid}"
set "TARGET={_bat(target)}"
set "STAGED={_bat(staged_exe)}"
set "BACKUP={_bat(backup)}"
set "LOG={_bat(log)}"

echo [%date% %time%] Starting update (child=%CHILD_PID% parent=%PARENT_PID%)> "%LOG%"

set /a WAIT_TRIES=0
:wait_child
tasklist /FI "PID eq %CHILD_PID%" /NH 2>nul | findstr /R /C:" %CHILD_PID% " >nul
if not errorlevel 1 (
  set /a WAIT_TRIES+=1
  if !WAIT_TRIES! GEQ 25 goto do_swap
  timeout /t 1 /nobreak >nul
  goto wait_child
)

set /a WAIT_P=0
:wait_parent
tasklist /FI "PID eq %PARENT_PID%" /NH 2>nul | findstr /R /C:" %PARENT_PID% " >nul
if not errorlevel 1 (
  set /a WAIT_P+=1
  if !WAIT_P! GEQ 15 goto do_swap
  timeout /t 1 /nobreak >nul
  goto wait_parent
)

:do_swap
timeout /t 1 /nobreak >nul
if not exist "%STAGED%" (
  echo [%date% %time%] Staged file missing>> "%LOG%"
  exit /b 1
)

if exist "%BACKUP%" del /F /Q "%BACKUP%" >> "%LOG%" 2>&1

set /a SWAP_TRIES=0
:retry_backup
move /Y "%TARGET%" "%BACKUP%" >> "%LOG%" 2>&1
if errorlevel 1 (
  set /a SWAP_TRIES+=1
  if !SWAP_TRIES! GEQ 15 (
    echo [%date% %time%] Failed to move current exe after retries>> "%LOG%"
    goto fail
  )
  timeout /t 1 /nobreak >nul
  goto retry_backup
)

set /a COPY_TRIES=0
:retry_stage
move /Y "%STAGED%" "%TARGET%" >> "%LOG%" 2>&1
if errorlevel 1 (
  set /a COPY_TRIES+=1
  if !COPY_TRIES! GEQ 10 (
    echo [%date% %time%] Failed to move staged exe, restoring backup>> "%LOG%"
    move /Y "%BACKUP%" "%TARGET%" >> "%LOG%" 2>&1
    goto fail
  )
  timeout /t 1 /nobreak >nul
  goto retry_stage
)

echo [%date% %time%] Swap succeeded, launching new version>> "%LOG%"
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
