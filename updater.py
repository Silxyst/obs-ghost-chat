"""GitHub release check + verified download/install for OBS Ghost Chat."""

import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from dataclasses import dataclass

from overlay_core import APP_VERSION, BASE_DIR, GITHUB_LATEST_API, OFFICIAL_RELEASE_URL

APP_NAME = "OBSGhostChat"
EXE_ASSET = "OBSGhostChat.exe"
SHA_ASSET = "OBSGhostChat.exe.sha256.txt"


@dataclass
class ReleaseInfo:
    version: str          # e.g. "1.3.2" (no leading v)
    tag: str              # e.g. "v1.3.2"
    name: str
    notes: str
    html_url: str
    exe_url: str
    sha_url: str


def _parse_version(v: str) -> tuple[int, ...]:
    v = (v or "").strip().lstrip("vV")
    parts = []
    for p in v.replace("-", ".").split("."):
        try:
            parts.append(int(p))
        except ValueError:
            break
    # Pad so (1, 3) compares correctly with (1, 3, 0).
    parts = (parts or [0]) + [0] * (3 - len(parts or [0]))
    return tuple(parts)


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
        a.get("name"): a.get("browser_download_url")
        for a in data.get("assets", [])
        if a.get("name")
    }
    exe_url = assets.get(EXE_ASSET, "")
    sha_url = assets.get(SHA_ASSET, "")
    if not version or not exe_url:
        raise RuntimeError(
            "Release incompleta: não encontrei o arquivo necessário (EXE)."
        )
    return ReleaseInfo(
        version=version,
        tag=tag,
        name=data.get("name") or tag,
        notes=(data.get("body") or "").strip(),
        html_url=data.get("html_url") or OFFICIAL_RELEASE_URL,
        exe_url=exe_url,
        sha_url=sha_url,
    )


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 256), b""):
            h.update(chunk)
    return h.hexdigest()


def read_sha256_text(content: str) -> str:
    # accepts "HASH  filename" or just "HASH"
    token = (content or "").strip().split()
    if not token:
        raise RuntimeError("Arquivo SHA256 vazio/inválido.")
    return token[0].lower()


def download_file(url: str, dest: str, progress_cb=None, timeout: int = 30) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": f"OBSGhostChat/{APP_VERSION}"})
    parent = os.path.dirname(os.path.abspath(dest))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        with open(tmp, "wb") as f:
            while True:
                chunk = resp.read(1024 * 128)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if progress_cb:
                    progress_cb(downloaded, total)
    os.replace(tmp, dest)


def updates_dir() -> str:
    d = os.path.join(BASE_DIR, "updates")
    os.makedirs(d, exist_ok=True)
    return d


def stage_update(release: ReleaseInfo, progress_cb=None) -> str:
    """Download release exe (and verify SHA256 when available). Returns path to staged exe."""
    d = updates_dir()
    sha_path = os.path.join(d, SHA_ASSET)
    exe_path = os.path.join(d, EXE_ASSET)

    expected = ""
    if release.sha_url:
        download_file(release.sha_url, sha_path, progress_cb=None)
        with open(sha_path, "r", encoding="utf-8", errors="ignore") as f:
            expected = read_sha256_text(f.read())

    download_file(release.exe_url, exe_path, progress_cb=progress_cb)

    if expected:
        actual = sha256_file(exe_path)
        if actual.lower() != expected.lower():
            try:
                os.remove(exe_path)
            except OSError:
                pass
            raise RuntimeError("Falha na verificação SHA256 do download. Atualização cancelada.")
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
    # Re-verify immediately before the swap (TOCTOU) when a SHA256 file exists.
    sha_path = os.path.join(updates_dir(), SHA_ASSET)
    if os.path.exists(sha_path):
        try:
            with open(sha_path, "r", encoding="utf-8", errors="ignore") as f:
                expected = read_sha256_text(f.read())
            if expected and sha256_file(staged_exe).lower() != expected.lower():
                raise RuntimeError(
                    "A atualização foi alterada após o download. Instalação cancelada."
                )
        except OSError:
            # Sem SHA256 legível, não bloqueia a instalação.
            pass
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
    # In a .cmd file a literal % starts variable expansion; double it so a
    # path containing % doesn't get mangled.
    def _bat(value: str) -> str:
        return str(value).replace("%", "%%")

    # Bat waits for PID to exit, swaps, relaunches.
    content = f"""@echo off
setlocal
set "PID={pid}"
set "TARGET={_bat(target)}"
set "STAGED={_bat(staged_exe)}"
set "BACKUP={_bat(backup)}"
set "LOG={_bat(log)}"
:waitloop
tasklist /FI "PID eq %PID%" | findstr /I "%PID%" >nul
if not errorlevel 1 (
  timeout /t 1 /nobreak >nul
  goto waitloop
)
move /Y "%TARGET%" "%BACKUP%" > "%LOG%" 2>&1
if errorlevel 1 goto fail
move /Y "%STAGED%" "%TARGET%" >> "%LOG%" 2>&1
if errorlevel 1 goto restore
start "" "%TARGET%"
del "%~f0"
exit /b 0
:restore
move /Y "%BACKUP%" "%TARGET%" >> "%LOG%" 2>&1
:fail
echo Update failed >> "%LOG%"
exit /b 1
"""
    with open(script, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(content)
    creationflags = 0x08000000  # CREATE_NO_WINDOW
    subprocess.Popen(["cmd.exe", "/c", script], creationflags=creationflags, close_fds=True)
