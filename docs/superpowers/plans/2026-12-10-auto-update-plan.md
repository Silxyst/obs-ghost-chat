# Auto-Update Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a modern in-app auto-update flow that checks GitHub Releases, lets the user install with one click, downloads+verifies the new EXE, and safely swaps/restarts the app.

**Architecture:** A small stdlib `updater.py` module owns version comparison, GitHub release lookup, SHA256-verified download, and Windows onefile swap/relaunch. `chat_overlay.py` integrates it with a tray action, a delayed startup check, and a simple QDialog showing status/progress; work runs off the UI thread via a QObject worker moved to a QThread.

**Tech Stack:** Python 3 / PySide6 (Qt Widgets, QThread, Signal), stdlib (`urllib.request`, `json`, `hashlib`, `subprocess`, `tempfile`, `os`, `sys`, `threading` not needed), PyInstaller onefile (Windows).

**Spec:** `docs/superpowers/specs/2026-12-10-auto-update-design.md` (approved by user in chat: option 2; "parecido com os updates de apps que temos atualmente" = auto-check, notify, 1-click update+restart, progress, SHA256; not silent).

## Global Constraints

- Windows only; target runtime is PyInstaller `--onefile --noconsole` EXE (see `build_exe.bat`).
- No new dependencies. Use only stdlib + PySide6 already in `requirements.txt`.
- Official source only: `https://api.github.com/repos/Silxyst/obs-ghost-chat/releases/latest` and release assets from `github.com/Silxyst/obs-ghost-chat`.
- Verify downloaded EXE SHA256 against the release's `OBSGhostChat.exe.sha256.txt` before replacing anything.
- Never self-overwrite the running EXE in place; use detached swap script after app exit.
- Source-mode (`not getattr(sys, "frozen", False)`) must not attempt self-install; it may check and open the release page.
- Do not interrupt gameplay silently: auto-check notifies; install happens only on explicit user click.

## Review Focus

- **GitHub API/asset missing or renamed:** app must show a clear error and leave current EXE untouched (no crash).
- **SHA256 mismatch or partial download:** must refuse install and delete/ignore bad file.
- **Swap script failure / locked path:** must not delete current EXE before new one is verified and in place; keep `.bak` for manual recovery.
- **Running from source / non-frozen:** "Atualizar e reiniciar" must not try to replace python.exe; show/open release link instead.
- **UI thread blocking:** network/download must not freeze overlay; progress updates must be marshalled via Qt signal.

---

### Task 1: Version source of truth + updater core (check/compare)

**Files:**
- Modify: `overlay_core.py`
- Create: `updater.py`
- Test: manual smoke via `python -c ...` (no pytest infra in this repo)

**Interfaces:**
- Consumes: `overlay_core.APP_VERSION`, `overlay_core.OFFICIAL_RELEASE_URL`, `overlay_core.resource_path` (existing).
- Produces: `APP_VERSION = "1.3.2"`, `GITHUB_REPO = "Silxyst/obs-ghost-chat"`, `GITHUB_LATEST_API = "https://api.github.com/repos/Silxyst/obs-ghost-chat/releases/latest"` in `overlay_core.py`; `updater.ReleaseInfo`/functions used by Tasks 2-4.

- [ ] **Step 1: Add version constants to `overlay_core.py`**

Add near `OFFICIAL_RELEASE_URL`:

```python
APP_VERSION = "1.3.2"
GITHUB_REPO = "Silxyst/obs-ghost-chat"
GITHUB_LATEST_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
```

Keep `OFFICIAL_RELEASE_URL` as-is.

- [ ] **Step 2: Create `updater.py` with version/check helpers**

Create `updater.py` with these exact names/signatures:

```python
"""GitHub release check + verified download/install for OBS Ghost Chat."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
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
    return tuple(parts or [0])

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
    assets = {a.get("name"): a.get("browser_download_url") for a in data.get("assets", []) if a.get("name")}
    exe_url = assets.get(EXE_ASSET, "")
    sha_url = assets.get(SHA_ASSET, "")
    if not version or not exe_url or not sha_url:
        raise RuntimeError("Release incompleta: não encontrei os arquivos necessários (EXE + SHA256).")
    return ReleaseInfo(
        version=version,
        tag=tag,
        name=data.get("name") or tag,
        notes=(data.get("body") or "").strip(),
        html_url=data.get("html_url") or OFFICIAL_RELEASE_URL,
        exe_url=exe_url,
        sha_url=sha_url,
    )
```

- [ ] **Step 3: Smoke-check module imports and version comparison**

Run:
```bash
python -c "from overlay_core import APP_VERSION,GITHUB_LATEST_API; print(APP_VERSION); print(GITHUB_LATEST_API)"
python -c "from updater import is_newer,_parse_version; print(_parse_version('v1.3.2')); print(is_newer('1.3.2','1.3.1')); print(is_newer('1.3.1','1.3.1')); print(is_newer('1.2.0','1.3.1'))"
python -m py_compile overlay_core.py updater.py
```
Expected: prints `1.3.2`, the API URL, `(1, 3, 2)`, `True`, `False`, `False`; py_compile exits 0.

- [ ] **Step 4: Commit**

```bash
git add overlay_core.py updater.py
git commit -m "feat: add app version and updater core"
```

### Task 2: Verified download + safe Windows swap install

**Files:**
- Modify: `updater.py`
- Test: manual smoke via `python -m py_compile` and local hash/download logic check

**Interfaces:**
- Consumes: `ReleaseInfo`, `can_self_update()`, `get_target_exe_path()`, `BASE_DIR`, `APP_NAME`.
- Produces: `sha256_file(path) -> str`, `download_file(url, dest, progress_cb=None) -> None`, `read_sha256_text(text_or_bytes) -> str`, `stage_update(release, progress_cb=None) -> str` (returns verified new exe path), `launch_swap_and_restart(new_exe_path) -> None`.

- [ ] **Step 1: Add download/hash/staging functions to `updater.py`**

Append:

```python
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
    os.makedirs(os.path.dirname(dest), exist_ok=True)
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
    """Download release exe+sha and verify. Returns path to verified staged exe."""
    d = updates_dir()
    sha_path = os.path.join(d, SHA_ASSET)
    exe_path = os.path.join(d, EXE_ASSET)
    download_file(release.sha_url, sha_path, progress_cb=None)
    expected = read_sha256_text(open(sha_path, "r", encoding="utf-8", errors="ignore").read())
    download_file(release.exe_url, exe_path, progress_cb=progress_cb)
    actual = sha256_file(exe_path)
    if actual.lower() != expected.lower():
        try:
            os.remove(exe_path)
        except OSError:
            pass
        raise RuntimeError("Falha na verificação SHA256 do download. Atualização cancelada.")
    return exe_path
```

- [ ] **Step 2: Add detached Windows swap+relaunch function**

Append:

```python
def launch_swap_and_restart(staged_exe: str) -> None:
    """Spawn a detached Windows .cmd to swap the frozen exe after exit, then relaunch."""
    if not can_self_update():
        raise RuntimeError("Auto-instalação só está disponível no app instalado (EXE).")
    target = get_target_exe_path()
    if not target or not os.path.exists(target):
        raise RuntimeError("Não foi possível localizar o executável atual para atualizar.")
    if not os.path.exists(staged_exe):
        raise RuntimeError("Arquivo de atualização não encontrado.")

    d = updates_dir()
    script = os.path.join(d, "apply_update.cmd")
    backup = target + ".bak"
    log = os.path.join(d, "update.log")
    pid = os.getpid()
    # Bat waits for PID to exit, swaps, relaunches.
    content = f"""@echo off
setlocal
set "PID={pid}"
set "TARGET={target}"
set "STAGED={staged_exe}"
set "BACKUP={backup}"
set "LOG={log}"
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
```

Note: keep script simple and only reference verified staged EXE + current target.

- [ ] **Step 3: Smoke-check compile and hash helper**

Run:
```bash
python -m py_compile updater.py
python -c "from updater import read_sha256_text, sha256_file; print(read_sha256_text('abc123  OBSGhostChat.exe')); open('_t.bin','wb').write(b'hi'); print(len(sha256_file('_t.bin')))"
```
Expected: exits 0; prints `abc123` and `64`. (Remove `_t.bin` after.)

- [ ] **Step 4: Commit**

```bash
git add updater.py
git commit -m "feat: add verified update download and Windows swap installer"
```

### Task 3: Update dialog + background worker

**Files:**
- Modify: `chat_overlay.py` (imports + new dialog/worker classes)
- Test: `python -m py_compile chat_overlay.py`

**Interfaces:**
- Consumes: `updater.fetch_latest_release`, `is_newer`, `can_self_update`, `stage_update`, `launch_swap_and_restart`, `APP_VERSION`, `OFFICIAL_RELEASE_URL`.
- Produces: `UpdateCheckWorker(QObject)` with signals, `UpdateDialog(QDialog)` with `start_check(auto=False)`, used by Task 4.

- [ ] **Step 1: Add imports in `chat_overlay.py`**

Add `QThread`, `Signal`, `QObject` (from PySide6.QtCore) and `QProgressBar`, `QTextBrowser` (from QtWidgets) as needed. Also import:

```python
from overlay_core import APP_VERSION, OFFICIAL_RELEASE_URL
from updater import (
    can_self_update,
    fetch_latest_release,
    is_newer,
    launch_swap_and_restart,
    stage_update,
)
```

(Keep existing overlay_core import block consolidated.)

- [ ] **Step 2: Add worker and dialog classes (above `ChatOverlay`)**

Add:

```python
class _UpdateWorker(QObject):
    progress = Signal(int, int)      # downloaded, total
    status = Signal(str)
    done = Signal(object)            # ReleaseInfo or None
    error = Signal(str)

    def __init__(self, mode: str, release=None):
        super().__init__()
        self.mode = mode  # "check" | "install"
        self.release = release

    def run(self):
        try:
            if self.mode == "check":
                self.status.emit("Verificando atualizações...")
                rel = fetch_latest_release()
                self.done.emit(rel)
            else:
                self.status.emit("Baixando atualização...")
                staged = stage_update(self.release, progress_cb=self.progress.emit)
                self.status.emit("Instalando...")
                launch_swap_and_restart(staged)
                self.done.emit(staged)
        except Exception as e:
            self.error.emit(str(e))


class UpdateDialog(QDialog):
    def __init__(self, parent=None, auto=False):
        super().__init__(parent)
        self.auto = auto
        self.release = None
        self._thread = None
        self._worker = None
        self.setWindowTitle("Atualização — OBS Ghost Chat")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        self.title = QLabel("Verificando atualizações...")
        self.title.setWordWrap(True)
        self.body = QTextBrowser()
        self.body.setMaximumHeight(160)
        self.body.setOpenExternalLinks(True)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        btns = QHBoxLayout()
        self.btn_later = QPushButton("Depois")
        self.btn_action = QPushButton("Atualizar e reiniciar")
        self.btn_action.setEnabled(False)
        self.btn_later.clicked.connect(self.reject)
        self.btn_action.clicked.connect(self._on_action)
        btns.addStretch(1)
        btns.addWidget(self.btn_later)
        btns.addWidget(self.btn_action)
        lay.addWidget(self.title)
        lay.addWidget(self.body)
        lay.addWidget(self.progress)
        lay.addWidget(self.status)
        lay.addLayout(btns)

    def start_check(self):
        self._start_worker("check")

    def _start_worker(self, mode: str):
        self._thread = QThread(self)
        self._worker = _UpdateWorker(mode, release=self.release)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.status.connect(self.status.setText)
        self._worker.progress.connect(self._on_progress)
        self._worker.error.connect(self._on_error)
        self._worker.done.connect(self._on_done)
        self._worker.done.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_progress(self, done: int, total: int):
        self.progress.setVisible(True)
        if total > 0:
            self.progress.setMaximum(total)
            self.progress.setValue(done)
        else:
            self.progress.setMaximum(0)  # busy

    def _on_done(self, result):
        if isinstance(result, str):
            # install finished, staged path returned; app will quit
            self.status.setText("Reiniciando para concluir a atualização...")
            QTimer.singleShot(600, QApplication.quit)
            return
        rel = result
        self.release = rel
        if not rel or not is_newer(rel.version, APP_VERSION):
            self.title.setText("Você já está na versão mais recente.")
            self.body.setPlainText(f"Versão atual: v{APP_VERSION}")
            self.btn_action.setVisible(False)
            self.btn_later.setText("Fechar")
            return
        self.title.setText(f"Nova versão disponível: v{rel.version}")
        notes = (rel.notes or "Sem notas informadas.").strip()
        self.body.setPlainText(notes[:4000])
        if can_self_update():
            self.btn_action.setText("Atualizar e reiniciar")
            self.btn_action.setEnabled(True)
        else:
            self.btn_action.setText("Abrir página da release")
            self.btn_action.setEnabled(True)
        self.status.setText(f"Versão atual: v{APP_VERSION}")

    def _on_error(self, msg: str):
        self.title.setText("Não foi possível verificar/atualizar agora.")
        self.body.setPlainText(msg)
        self.status.setText("")
        self.progress.setVisible(False)
        self.btn_action.setVisible(False)
        self.btn_later.setText("Fechar")

    def _on_action(self):
        if not self.release:
            return
        if not can_self_update():
            import webbrowser
            webbrowser.open(self.release.html_url or OFFICIAL_RELEASE_URL)
            self.accept()
            return
        self.btn_action.setEnabled(False)
        self.btn_later.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setMaximum(0)
        self._start_worker("install")
```

Use this exact structure; adjust only if needed for imports/signal syntax (PySide6 uses `Signal`).

- [ ] **Step 3: Compile check**

Run: `python -m py_compile chat_overlay.py`
Expected: exit 0.

- [ ] **Step 4: Commit**

```bash
git add chat_overlay.py
git commit -m "feat: add update dialog and background worker"
```

### Task 4: Hook into tray menu and startup

**Files:**
- Modify: `chat_overlay.py` (`_setup_tray`, `__init__` startup timer, new helper method)

- [ ] **Step 1: Add tray action**

In `_setup_tray`, create and wire action:

```python
act_update = QAction("Verificar atualizações...", self)
act_update.triggered.connect(self.open_update_dialog)
```

Add it to menu near reload/settings (before separator/quit), e.g. after `act_reload`:
```python
menu.addAction(act_reload)
menu.addAction(act_update)
```

- [ ] **Step 2: Add methods on `ChatOverlay`**

```python
def open_update_dialog(self):
    dlg = UpdateDialog(self)
    dlg.start_check()
    dlg.exec()

def _start_auto_update_check(self):
    self._upd_thread = QThread(self)
    self._upd_worker = _UpdateWorker("check")
    self._upd_worker.moveToThread(self._upd_thread)
    self._upd_thread.started.connect(self._upd_worker.run)
    self._upd_worker.done.connect(self._on_auto_update_result)
    self._upd_worker.error.connect(self._upd_thread.quit)
    self._upd_worker.done.connect(self._upd_thread.quit)
    self._upd_worker.error.connect(lambda _msg: None)
    self._upd_thread.finished.connect(self._upd_worker.deleteLater)
    self._upd_thread.finished.connect(self._upd_thread.deleteLater)
    self._upd_thread.start()

def _on_auto_update_result(self, rel):
    if not rel or not is_newer(rel.version, APP_VERSION):
        return
    dlg = UpdateDialog(self, auto=True)
    dlg.release = rel
    dlg.title.setText(f"Nova versão disponível: v{rel.version}")
    notes = (rel.notes or "Sem notas informadas.").strip()
    dlg.body.setPlainText(notes[:4000])
    if can_self_update():
        dlg.btn_action.setText("Atualizar e reiniciar")
    else:
        dlg.btn_action.setText("Abrir página da release")
    dlg.btn_action.setEnabled(True)
    dlg.status.setText(f"Versão atual: v{APP_VERSION}")
    dlg.exec()
```

This keeps the check off the UI thread; errors are silently ignored for auto-check. Manual check uses `UpdateDialog.start_check()` and shows errors.

- [ ] **Step 3: Wire startup**

In `__init__` (after tray/hotkeys setup): `QTimer.singleShot(8000, self._start_auto_update_check)`

- [ ] **Step 4: Compile and smoke instantiate**

Run:
```bash
python -m py_compile chat_overlay.py
python -c "from PySide6.QtWidgets import QApplication; import sys; app=QApplication(sys.argv); from chat_overlay import ChatOverlay; print('ok')"
```
Expected: py_compile exit 0, prints `ok`.

- [ ] **Step 5: Commit**

```bash
git add chat_overlay.py
git commit -m "feat: check for updates on startup and from tray menu"
```

### Task 5: Version sync, README, and release metadata

**Files:**
- Modify: `version_info.txt`
- Modify: `README.md`
- Modify: `config.example.json` (no change needed) / none

- [ ] **Step 1: Sync `version_info.txt` to 1.3.2.0**

Update both `filevers`/`prodvers` and `FileVersion`/`ProductVersion` strings to `1.3.2.0` / `1.3.2.0`.

- [ ] **Step 2: Update README**

Add a short mention in Recursos or FAQ: app checks GitHub Releases automatically and can update in 1 click (download + SHA256 verify + restart). Keep it factual.

- [ ] **Step 3: Compile/smoke**

Run:
```bash
python -m py_compile updater.py overlay_core.py chat_overlay.py
python -c "from overlay_core import APP_VERSION; print(APP_VERSION)"
```
Expected: `1.3.2`.

- [ ] **Step 4: Commit**

```bash
git add version_info.txt README.md
git commit -m "chore: bump version to 1.3.2 and document auto-update"
```

## Final verification

- [ ] **Manual runtime smoke (source mode):** `python chat_overlay.py` launches; tray shows "Verificar atualizações..."; clicking it opens dialog and reports status (or shows "already up to date"/network error) without crashing.
- [ ] **Self-update guard:** in source mode, action shows "Abrir página da release" (no self-install).
- [ ] **Build sanity:** `build_exe.bat` builds (or at least PyInstaller command is unchanged/valid); EXE reports version 1.3.2.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-12-10-auto-update-plan.md`. Please review the plan. Does it capture what you want?

I recommend **Native** execution for this plan, because it is small (5 tasks, mostly one module + one UI hook) and the interface is local to this repo. A mid-tier session can follow it directly. Which execution approach should we use?