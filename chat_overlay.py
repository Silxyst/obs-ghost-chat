"""OBS Ghost Chat — Click-through, capture-invisible in-game chat overlay."""

import json
import os
import sys
import tempfile
import threading

from overlay_core import load_config as _preload_config

# Trim unused Chromium background workers & cap V8 heap before QtWebEngine initializes
_chromium_flags = [
    "--js-flags=--max-old-space-size=192",
    "--renderer-process-limit=1",
    "--disable-background-networking",
    "--disable-sync",
    "--disable-extensions",
    "--disable-features=MediaRouter,Translate,OptimizationHints",
]
if _preload_config().get("save_vram", True):
    _chromium_flags.append("--disable-gpu")

# setdefault() left stale flags after a self-update relaunch (the child
# inherits this environment) and ignored changes to "Economia de VRAM".
# Always recompute our managed flags, preserving unrelated user flags.
_MANAGED_FLAGS = set(_chromium_flags) | {"--disable-gpu"}
_extra_flags = [
    flag for flag in os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").split()
    if flag not in _MANAGED_FLAGS
]
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(_chromium_flags + _extra_flags)

from PySide6.QtCore import QAbstractAnimation, QByteArray, QDateTime, QEasingCurve, QObject, QPoint, QProcess, QPropertyAnimation, QRect, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket, QNetworkCookie
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QSystemTrayIcon,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from overlay_core import (
    APP_VERSION,
    DEFAULT_CONFIG,
    HOTKEY_HIDE_ID,
    HOTKEY_INTERACT_ID,
    HOTKEY_LOCK_ID,
    HOTKEY_MAP,
    HOTKEY_SIZE_ID,
    OFFICIAL_RELEASE_URL,
    PROFILE_DIR,
    HotkeyFilter,
    bring_to_front,
    build_chat_url,
    build_dual_chat_url,
    enable_dark_title_bar,
    load_config,
    play_alert_sound,
    resource_path,
    save_config,
    set_capture_exclusion,
    set_click_through,
    set_windows_autostart,
    user32,
)
from updater import (
    can_self_update,
    cleanup_old_backup,
    fetch_latest_release,
    is_newer,
    launch_swap_and_restart,
    stage_update,
)
from settings_ui import SettingsDialog
from themes import build_injected_css, build_scroll_bottom_js

INSTANCE_SERVER_NAME = "OBSGhostChatSingleInstance"

# Smallest usable overlay. The Qt layout itself accepts 120x80; older limits
# (200x180 in settings, 200x100 on handles) were only an interface restriction.
MIN_OVERLAY_WIDTH = 120
MIN_OVERLAY_HEIGHT = 80
SIZE_PRESETS = (
    ("Mini", 120, 80),
    ("Compacto", 200, 140),
    ("Normal", 370, 520),
)


class OverlayWebPage(QWebEnginePage):
    """Custom WebEnginePage that routes login popups and listens for sound events."""

    def __init__(self, profile, parent, popup_handler, event_handler=None):
        super().__init__(profile, parent)
        self._popup_handler = popup_handler
        self._event_handler = event_handler

    def createWindow(self, win_type):
        return self._popup_handler()

    def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):
        if message.startswith("__OBS_GHOST_EVT__:"):
            evt = message.split(":", 1)[1]
            if self._event_handler:
                self._event_handler(evt)
            return
        super().javaScriptConsoleMessage(level, message, lineNumber, sourceID)


class LoginDialog(QDialog):
    """In-app login browser sharing the overlay's persistent QWebEngineProfile."""

    def __init__(self, parent, profile: QWebEngineProfile, url: str):
        super().__init__(parent)
        self.setWindowTitle("OBS Ghost Chat — Conectar Conta")
        self.resize(480, 680)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.web = QWebEngineView(self)
        self.page = QWebEnginePage(profile, self.web)
        self.web.setPage(self.page)
        self.web.setUrl(QUrl(url))
        layout.addWidget(self.web)


class _UpdateWorker(QObject):
    progress = Signal(int, int)      # downloaded, total
    status = Signal(str)
    done = Signal(object)            # ReleaseInfo or staged path
    error = Signal(str)

    def __init__(self, mode: str, release=None, cancel_event: threading.Event | None = None):
        super().__init__()
        self.mode = mode  # "check" | "install"
        self.release = release
        self.cancel_event = cancel_event or threading.Event()

    def run(self):
        try:
            if self.mode == "check":
                self.status.emit("Verificando atualizações...")
                rel = fetch_latest_release()
                self.done.emit(rel)
            else:
                self.status.emit("Baixando atualização...")
                staged = stage_update(
                    self.release,
                    progress_cb=self.progress.emit,
                    cancel_event=self.cancel_event,
                )
                self.status.emit("Preparando instalação...")
                launch_swap_and_restart(staged)
                self.done.emit(staged)
        except Exception as e:
            if not self.cancel_event.is_set():
                self.error.emit(str(e))


class UpdateDialog(QDialog):
    def __init__(self, parent=None, auto=False):
        super().__init__(parent)
        self.auto = auto
        self.release = None
        self._thread = None
        self._worker = None
        self._cancel_event = threading.Event()
        self.setWindowTitle("Atualização — OBS Ghost Chat")
        self.setMinimumWidth(500)
        enable_dark_title_bar(int(self.winId()))
        self.setStyleSheet("""
            QDialog {
                background: #0b0d13;
                color: #e6edf3;
                font-family: 'Segoe UI', 'Inter', sans-serif;
                font-size: 12.5px;
            }
            QLabel#updTitle {
                color: #f8fafc;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#updStatus {
                color: #94a3b8;
                font-size: 11.5px;
            }
            QTextBrowser {
                background: #131722;
                color: #dbe3ee;
                border: 1px solid #1f2636;
                border-radius: 8px;
                padding: 8px;
            }
            QProgressBar {
                background: #1a2030;
                border: none;
                border-radius: 4px;
                height: 8px;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #60a5fa);
                border-radius: 4px;
            }
            QPushButton {
                background: #1c2231;
                color: #e2e8f0;
                border: 1px solid #2a3347;
                border-radius: 7px;
                padding: 7px 14px;
                font-weight: 600;
            }
            QPushButton:hover { background: #252d40; }
            QPushButton#primary {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #3b82f6);
                color: #ffffff;
                border: none;
                font-weight: 700;
            }
            QPushButton#primary:hover { background: #3b82f6; }
            QPushButton:disabled { opacity: 0.5; color: #64748b; }
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 16)
        lay.setSpacing(10)
        self.title = QLabel("Verificando atualizações...")
        self.title.setObjectName("updTitle")
        self.title.setWordWrap(True)
        self.body = QTextBrowser()
        self.body.setMaximumHeight(180)
        self.body.setOpenExternalLinks(True)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.status = QLabel("")
        self.status.setObjectName("updStatus")
        self.status.setWordWrap(True)
        btns = QHBoxLayout()
        self.btn_later = QPushButton("Depois")
        self.btn_action = QPushButton("Atualizar e reiniciar")
        self.btn_action.setObjectName("primary")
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
        self._cancel_event = threading.Event()
        self._thread = QThread(self)
        self._worker = _UpdateWorker(mode, release=self.release, cancel_event=self._cancel_event)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.status.connect(self.status.setText)
        self._worker.progress.connect(self._on_progress)
        self._worker.error.connect(self._on_error)
        self._worker.done.connect(self._on_done)
        self._worker.done.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _on_thread_finished(self):
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None
        self._worker = None

    def _stop_worker_safely(self):
        self._cancel_event.set()
        if self._thread is not None and self._thread.isRunning():
            self._thread.quit()
            self._thread.wait(2500)

    def reject(self):
        self._stop_worker_safely()
        super().reject()

    def closeEvent(self, event):
        self._stop_worker_safely()
        super().closeEvent(event)

    def _on_progress(self, done: int, total: int):
        self.progress.setVisible(True)
        if total > 0:
            pct = min(1000, int((done / total) * 1000))
            self.progress.setMaximum(1000)
            self.progress.setValue(pct)
            done_mb = done / (1024 * 1024)
            total_mb = total / (1024 * 1024)
            self.status.setText(f"Baixando: {done_mb:.1f} MB / {total_mb:.1f} MB ({pct // 10}%)")
        else:
            self.progress.setMaximum(0)
            done_mb = done / (1024 * 1024)
            self.status.setText(f"Baixando: {done_mb:.1f} MB...")

    def _on_done(self, result):
        if isinstance(result, str):
            # install finished, staged path returned; app will quit
            self.status.setText("Reiniciando para concluir a atualização...")
            def _quit_app():
                p = self.parent()
                if p is not None and hasattr(p, 'close_app'):
                    p.close_app()
                else:
                    QApplication.quit()
            QTimer.singleShot(600, _quit_app)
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


class ChatOverlay(QMainWindow):
    """Main frameless always-on-top chat overlay window."""

    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.locked = False
        self.interactive = False
        self.hidden_by_user = False
        self._drag_pos: QPoint | None = None
        self._resize_pos: QPoint | None = None
        self._resize_mode = None
        self._resize_margin = 10  # pixels from edge to start resize
        self._size_preset_index = len(SIZE_PRESETS) - 1  # next F3 press starts at Mini
        self._compact_mode = False

        self.setWindowTitle(f"OBS Ghost Chat v{APP_VERSION}")
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        # The visible toolbar has a wide size hint; without an explicit zero
        # minimum Qt silently clamps compact presets back to that width.
        self.setMinimumSize(0, 0)
        self.setGeometry(
            self.cfg["x"],
            self.cfg["y"],
            self.cfg["width"],
            self.cfg["height"],
        )

        self.container = QWidget(self)
        self.container.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setCentralWidget(self.container)
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # Top control bar (visible when unlocked)
        self.top_bar = QWidget()
        self.top_bar.setFixedHeight(36)
        self.top_bar.setStyleSheet(
            "background-color: rgba(13, 16, 24, 242); border-top-left-radius: 10px; "
            "border-top-right-radius: 10px; border-bottom: 1px solid rgba(255, 255, 255, 0.08);"
        )
        bar = QHBoxLayout(self.top_bar)
        bar.setContentsMargins(12, 4, 8, 4)
        bar.setSpacing(6)

        self.title_lbl = QLabel()
        self.title_lbl.setStyleSheet("color: #f1f5f9; font-size: 11.5px; font-weight: 700; background: transparent;")
        self.title_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.title_lbl.setMinimumWidth(0)
        bar.addWidget(self.title_lbl, 1)

        self.obs_badge = QLabel("● OBS")
        self.obs_badge.setToolTip("Invisível na captura do OBS (WDA_EXCLUDEFROMCAPTURE)")
        self.obs_badge.setStyleSheet(
            "color: #4ade80; background: rgba(34, 197, 94, 0.14); "
            "border: 1px solid rgba(74, 222, 128, 0.32); border-radius: 9px; "
            "padding: 2px 8px; font-size: 9.5px; font-weight: 700;"
        )
        self.obs_badge.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        bar.addWidget(self.obs_badge)

        self.btn_reload = QPushButton()
        self.btn_reload.setToolTip("Recarregar Chat")
        self.btn_reload.setFixedSize(26, 24)
        self.btn_reload.setIcon(self._make_reload_icon())
        self.btn_reload.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.06); color: #cbd5e1; border: 1px solid rgba(255,255,255,0.08); border-radius: 7px; padding: 0px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.13); color: #ffffff; }"
        )
        self.btn_reload.clicked.connect(self.reload_chat)
        bar.addWidget(self.btn_reload)

        self.btn_cfg = QPushButton("Config")
        self.btn_cfg.setFixedSize(58, 24)
        self.btn_cfg.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.07); color: #e2e8f0; border: 1px solid rgba(255,255,255,0.10); border-radius: 7px; font-size: 11px; font-weight: 600; }"
            "QPushButton:hover { background: rgba(255,255,255,0.14); color: #ffffff; }"
        )
        self.btn_cfg.clicked.connect(self.open_settings)
        bar.addWidget(self.btn_cfg)

        self.btn_lock = QPushButton("Travar")
        self.btn_lock.setFixedSize(58, 24)
        self.btn_lock.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #3b82f6); color: #ffffff; border: none; border-radius: 7px; font-size: 11px; font-weight: 700; }"
            "QPushButton:hover { background: #3b82f6; }"
        )
        self.btn_lock.clicked.connect(self.toggle_lock)
        bar.addWidget(self.btn_lock)

        self.main_layout.addWidget(self.top_bar)

        # Floating OSD toast pill
        self.osd_label = QLabel(self.container)
        self.osd_label.setAlignment(Qt.AlignCenter)
        self.osd_label.setStyleSheet(
            "background: rgba(13, 16, 24, 240); color: #f8fafc; "
            "border: 1px solid rgba(96, 165, 250, 0.55); border-radius: 14px; "
            "padding: 6px 16px; font-size: 11.5px; font-weight: 700;"
        )
        self.osd_label.hide()
        self._osd_effect = QGraphicsOpacityEffect(self.osd_label)
        self.osd_label.setGraphicsEffect(self._osd_effect)
        self._osd_effect.setOpacity(1.0)
        self._osd_anim = QPropertyAnimation(self._osd_effect, b"opacity", self)
        self._osd_anim.setDuration(180)
        self._osd_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._osd_timer = QTimer(self)
        self._osd_timer.setSingleShot(True)
        self._osd_timer.timeout.connect(self._hide_osd)

        # Persistent WebEngine profile (capped HTTP cache to prevent bloat)
        os.makedirs(PROFILE_DIR, exist_ok=True)
        self.profile = QWebEngineProfile("OBSGhostChat", self)
        self.profile.setPersistentStoragePath(PROFILE_DIR)
        self.profile.setCachePath(os.path.join(PROFILE_DIR, "cache"))
        self.profile.setHttpCacheMaximumSize(25 * 1024 * 1024)

        self.splitter = QSplitter(Qt.Vertical, self.container)
        self.splitter.setHandleWidth(4)
        self.splitter.setStyleSheet("QSplitter::handle { background: rgba(56, 139, 253, 0.35); }")

        self.web = QWebEngineView()
        self.web_page = OverlayWebPage(
            self.profile, self.web, self._open_popup_browser, self._on_chat_event
        )
        self._configure_web_settings(self.web_page)
        self.web.setPage(self.web_page)
        self.web_page.setBackgroundColor(QColor(0, 0, 0, 0))
        self.web.loadFinished.connect(self._on_main_load_finished)
        self.web_page.renderProcessTerminated.connect(self._on_main_render_terminated)
        self.splitter.addWidget(self.web)

        self.web2 = QWebEngineView()
        self.web2_page = OverlayWebPage(
            self.profile, self.web2, self._open_popup_browser, self._on_chat_event
        )
        self._configure_web_settings(self.web2_page)
        self.web2.setPage(self.web2_page)
        self.web2_page.setBackgroundColor(QColor(0, 0, 0, 0))
        self.web2.loadFinished.connect(self._on_dual_load_finished)
        self.web2_page.renderProcessTerminated.connect(self._on_dual_render_terminated)
        self.web2.hide()
        self.splitter.addWidget(self.web2)

        self.main_layout.addWidget(self.splitter)

        # Bottom resize bar with corner and center handles (visible when unlocked)
        self.bottom_bar = QWidget()
        self.bottom_bar.setFixedHeight(26)
        self.bottom_bar.setStyleSheet(
            "background-color: rgba(13, 16, 24, 242); "
            "border-top: 1px solid rgba(255, 255, 255, 0.08); "
            "border-bottom-left-radius: 10px; border-bottom-right-radius: 10px;"
        )
        bot = QHBoxLayout(self.bottom_bar)
        bot.setContentsMargins(10, 2, 8, 2)
        bot.setSpacing(6)
        
        # Connection/message stats (visible when unlocked)
        self._stats_label = QLabel("● ...")
        self._stats_label.setStyleSheet(
            "color: #94a3b8; font-size: 10px; font-weight: 600; background: transparent; border: none;"
        )
        self._stats_label.setFixedHeight(18)
        self._stats_effect = QGraphicsOpacityEffect(self._stats_label)
        self._stats_label.setGraphicsEffect(self._stats_effect)
        self._stats_effect.setOpacity(1.0)
        self._stats_pulse = QPropertyAnimation(self._stats_effect, b"opacity", self)
        self._stats_pulse.setDuration(900)
        self._stats_pulse.setStartValue(0.45)
        self._stats_pulse.setEndValue(1.0)
        self._stats_pulse.setEasingCurve(QEasingCurve.InOutSine)
        self._stats_pulse.setLoopCount(-1)
        bot.addWidget(self._stats_label)

        bot.addStretch()
        
        # Height resize handle (centered)
        self._height_handle = QLabel("↕")
        self._height_handle.setToolTip("Arrastar para ajustar altura")
        self._height_handle.setFixedSize(26, 18)
        self._height_handle.setAlignment(Qt.AlignCenter)
        self._height_handle.setStyleSheet("""
            QLabel {
                color: #94a3b8;
                font-size: 12px;
                font-weight: 700;
                background: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 6px;
            }
            QLabel:hover {
                color: #ffffff;
                background: rgba(59, 130, 246, 0.25);
                border-color: rgba(96, 165, 250, 0.55);
            }
        """)
        self._height_handle.setCursor(Qt.SizeVerCursor)
        self._height_handle.installEventFilter(self)
        bot.addWidget(self._height_handle)
        
        # Right corner handle — resize width (↔)
        self._width_right_handle = QLabel("↔")
        self._width_right_handle.setToolTip("Arrastar para ajustar largura")
        self._width_right_handle.setFixedSize(26, 18)
        self._width_right_handle.setAlignment(Qt.AlignCenter)
        self._width_right_handle.setStyleSheet("""
            QLabel {
                color: #94a3b8;
                font-size: 12px;
                font-weight: 700;
                background: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 6px;
            }
            QLabel:hover {
                color: #ffffff;
                background: rgba(59, 130, 246, 0.25);
                border-color: rgba(96, 165, 250, 0.55);
            }
        """)
        self._width_right_handle.setCursor(Qt.SizeHorCursor)
        self._width_right_handle.installEventFilter(self)
        bot.addWidget(self._width_right_handle)
        
        self.main_layout.addWidget(self.bottom_bar)

        # Instalar event filter para capturar eventos de mouse em todo o container
        self.container.installEventFilter(self)
        self.web.installEventFilter(self)
        if self.web2:
            self.web2.installEventFilter(self)

        self.current_url = ""
        self.current_url2 = ""
        self._css_timer = QTimer(self)
        self._css_timer.setSingleShot(True)
        self._css_timer.timeout.connect(self._inject_css)

        # Debounced auto-reload while the settings dialog previews chat-source changes
        self._preview_reload_timer = QTimer(self)
        self._preview_reload_timer.setSingleShot(True)
        self._preview_reload_timer.timeout.connect(self._on_preview_reload)

        # Connection/message stats
        self._msg_count = 0
        self._last_msg_count = 0
        self._last_msg_at = None
        self._connected = False
        self._main_retry_count = 0
        self._dual_retry_count = 0
        self._login_running = False

        self._stats_timer = QTimer(self)
        self._stats_timer.setInterval(5000)
        self._stats_timer.timeout.connect(self._refresh_stats)
        self._stats_timer.start()

        # Auto-reconnect / health
        self._main_retry_timer = QTimer(self)
        self._main_retry_timer.setSingleShot(True)
        self._main_retry_timer.timeout.connect(self._retry_main_chat)
        self._dual_retry_timer = QTimer(self)
        self._dual_retry_timer.setSingleShot(True)
        self._dual_retry_timer.timeout.connect(self._retry_dual_chat)
        self._css_keepalive_timer = QTimer(self)
        self._css_keepalive_timer.setInterval(15000)
        self._css_keepalive_timer.timeout.connect(self._inject_css)
        self._css_keepalive_timer.start()

        # Resize state
        self._resize_active = False
        self._resize_type = None  # "width" or "height"
        self._resize_side = None  # "left" or "right" for width resize
        self._resize_start_pos = None
        self._resize_start_geo = None

        self.apply_config(reload_url=True)
        self._setup_tray()
        self._register_hotkeys()

        if self.cfg.get("start_locked", False):
            QTimer.singleShot(300, self.toggle_lock)
        if self.cfg.get("auto_check_updates", True):
            QTimer.singleShot(8000, self._start_auto_update_check)

    def _create_tray_icon(self) -> QIcon:
        ico = resource_path(os.path.join("assets", "icon.ico"))
        if os.path.exists(ico):
            return QIcon(ico)
        pm = QPixmap(32, 32)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#1f6feb"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(2, 2, 28, 28, 7, 7)
        p.setPen(QColor("#ffffff"))
        p.drawText(QRect(0, 0, 32, 32), Qt.AlignCenter, "OBS")
        p.end()
        return QIcon(pm)

    def _setup_tray(self):
        icon = self._create_tray_icon()
        self.setWindowIcon(icon)
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip(f"OBS Ghost Chat v{APP_VERSION}")
        menu = QMenu()
        act_toggle = QAction("Travar / Destravar", self)
        act_toggle.triggered.connect(self.toggle_lock)
        act_interact = QAction("Modo Interativo (Digitar/Rolar)", self)
        act_interact.triggered.connect(self.toggle_interactive)
        act_hide = QAction("Mostrar / Esconder", self)
        act_hide.triggered.connect(self.toggle_visibility)
        act_cfg = QAction("Configurações", self)
        act_cfg.triggered.connect(self.open_settings)
        act_login = QAction("Conectar Conta (Login)", self)
        act_login.triggered.connect(self.open_login)
        act_reload = QAction("Recarregar Chat", self)
        act_reload.triggered.connect(self.reload_chat)
        act_update = QAction("Verificar atualizações...", self)
        act_update.triggered.connect(self.open_update_dialog)
        act_quit = QAction("Sair", self)
        act_quit.triggered.connect(self.close_app)

        menu.addAction(act_toggle)
        menu.addAction(act_interact)
        menu.addAction(act_hide)
        menu.addSeparator()
        self.profiles_menu = menu.addMenu("Perfis Rápidos")
        self._rebuild_profiles_menu()
        menu.addAction(act_cfg)
        menu.addAction(act_login)
        menu.addAction(act_reload)
        menu.addAction(act_update)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.show()

    def _rebuild_profiles_menu(self):
        self.profiles_menu.clear()
        profiles = self.cfg.get("saved_profiles", {})
        if not profiles:
            empty = QAction("(Salve perfis em Config)", self)
            empty.setEnabled(False)
            self.profiles_menu.addAction(empty)
            return
        for name in sorted(profiles.keys()):
            act = QAction(name, self)
            act.triggered.connect(lambda _, n=name: self._switch_profile(n))
            self.profiles_menu.addAction(act)

    def _switch_profile(self, name: str):
        profiles = self.cfg.get("saved_profiles", {})
        if name not in profiles:
            return
        saved = dict(profiles)
        self.cfg = {**DEFAULT_CONFIG, **profiles[name], "saved_profiles": saved}
        self.setGeometry(self.cfg["x"], self.cfg["y"], self.cfg["width"], self.cfg["height"])
        save_config(self.cfg)
        self._register_hotkeys()
        self.apply_config(reload_url=False)
        self._show_osd(f"🎮 Perfil: {name}")

    def _on_chat_event(self, evt: str):
        # The console bridge can be spoofed by page scripts, so re-check the
        # user's sound settings (and throttle) instead of trusting the event.
        import time
        if evt == "mention" and not self.cfg.get("sound_on_mention", True):
            return
        if evt == "msg" and not self.cfg.get("sound_on_message", False):
            return
        now = time.monotonic()
        if now - getattr(self, "_last_alert_at", 0.0) < 0.4:
            return
        self._last_alert_at = now
        play_alert_sound(evt)

    def _register_hotkeys(self):
        for hk_id in (HOTKEY_LOCK_ID, HOTKEY_HIDE_ID, HOTKEY_INTERACT_ID, HOTKEY_SIZE_ID):
            user32.UnregisterHotKey(None, hk_id)
        used = set()
        bindings = [
            (HOTKEY_LOCK_ID, self.cfg.get("hotkey_lock", "F8"), 0x77),
            (HOTKEY_HIDE_ID, self.cfg.get("hotkey_hide", "F9"), 0x78),
            (HOTKEY_INTERACT_ID, self.cfg.get("hotkey_interact", "F10"), 0x79),
            (HOTKEY_SIZE_ID, self.cfg.get("hotkey_size", "F3"), 0x72),
        ]
        for hk_id, key_name, fallback in bindings:
            vk = HOTKEY_MAP.get(key_name, fallback)
            if vk not in used:
                used.add(vk)
                user32.RegisterHotKey(None, hk_id, 0, vk)

    def _make_reload_icon(self, size: int = 16, color: str = "#d0d7de") -> QIcon:
        pm = QPixmap(size, size)
        pm.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(color))
        pen.setWidthF(1.8)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        margin = 2
        rect = QRect(margin, margin, size - margin * 2, size - margin * 2)
        painter.drawArc(rect, 40 * 16, 280 * 16)
        # arrow head
        painter.drawLine(size - 5, 3, size - 3, 5)
        painter.drawLine(size - 5, 3, size - 7, 5)
        painter.end()
        return QIcon(pm)

    def _show_osd(self, text: str):
        if not self.cfg.get("show_osd", True):
            return
        self.osd_label.setText(text)
        self.osd_label.adjustSize()
        x = max(8, (self.width() - self.osd_label.width()) // 2)
        self.osd_label.move(x, 12)
        self.osd_label.raise_()
        self._osd_anim.stop()
        self._osd_effect.setOpacity(0.0)
        self.osd_label.show()
        self._osd_anim.setStartValue(0.0)
        self._osd_anim.setEndValue(1.0)
        self._osd_anim.start()
        self._osd_timer.start(1500)

    def _hide_osd(self):
        if not self.osd_label.isVisible():
            return
        self._osd_anim.stop()
        try:
            self._osd_anim.finished.disconnect()
        except Exception:
            pass
        self._osd_anim.setStartValue(self._osd_effect.opacity())
        self._osd_anim.setEndValue(0.0)

        def _on_finished():
            try:
                self._osd_anim.finished.disconnect(_on_finished)
            except Exception:
                pass
            if self._osd_effect.opacity() <= 0.05:
                self.osd_label.hide()
                self._osd_effect.setOpacity(1.0)

        self._osd_anim.finished.connect(_on_finished)
        self._osd_anim.start()

    def _configure_web_settings(self, page: QWebEnginePage):
        s = page.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.TouchIconsEnabled, False)

    def _inject_css(self):
        js = build_injected_css(self.cfg, self.interactive)
        self.web_page.runJavaScript(js)
        if self.cfg.get("dual_enabled", False):
            self.web2_page.runJavaScript(js)

    def _on_main_load_finished(self, ok: bool):
        if ok:
            # The page recovered (possibly after a renderer restart): cancel a
            # pending retry so a healthy chat is not reloaded needlessly.
            self._main_retry_timer.stop()
            self._connected = True
            self._main_retry_count = 0
            self._inject_css()
            self._css_timer.start(1500)
        else:
            self._connected = False
            if hasattr(self, '_stats_label'):
                self._stats_label.setText("↻ reconectando chat...")
            self._show_osd("Falha ao carregar chat. Tentando reconectar...")
            self._schedule_main_retry()
        self._update_stats_label()

    def _on_dual_load_finished(self, ok: bool):
        if not self.cfg.get("dual_enabled", False):
            return
        if ok:
            self._dual_retry_timer.stop()
            self._dual_retry_count = 0
            self._inject_css()
        else:
            self._show_osd("Chat secundário falhou. Tentando reconectar...")
            self._schedule_dual_retry()

    def _schedule_main_retry(self):
        if self._main_retry_timer.isActive():
            return
        delay = [5000, 15000, 30000, 60000][min(self._main_retry_count, 3)]
        self._main_retry_count += 1
        self._main_retry_timer.start(delay)

    def _schedule_dual_retry(self):
        if not self.cfg.get("dual_enabled", False):
            return
        if self._dual_retry_timer.isActive():
            return
        delay = [5000, 15000, 30000, 60000][min(self._dual_retry_count, 3)]
        self._dual_retry_count += 1
        self._dual_retry_timer.start(delay)

    def _retry_main_chat(self):
        if not self.current_url:
            return
        self._show_osd("Reconectando chat...")
        try:
            self.web.setUrl(QUrl(self.current_url))
        except Exception:
            try:
                self.web.reload()
            except Exception:
                pass

    def _retry_dual_chat(self):
        if not self.cfg.get("dual_enabled", False) or not self.current_url2:
            return
        try:
            self.web2.setUrl(QUrl(self.current_url2))
        except Exception:
            try:
                self.web2.reload()
            except Exception:
                pass

    def _on_main_render_terminated(self, termination_status, exit_code):
        self._connected = False
        self._show_osd("Chat reiniciando (renderer).")
        self._schedule_main_retry()
        self._update_stats_label()

    def _on_dual_render_terminated(self, termination_status, exit_code):
        if self.cfg.get("dual_enabled", False):
            self._show_osd("Chat secundário reiniciando (renderer).")
            self._schedule_dual_retry()

    def _refresh_stats(self):
        """Poll the chat DOM for approximate message count (best-effort)."""
        # Count messages in main webview
        js = r"""
        (function() {
            try {
                const sels = [
                    '[data-a-target="chat-line-message"]',
                    '.chat-line__message',
                    'yt-live-chat-text-message-renderer',
                    'yt-live-chat-paid-message-renderer',
                    '[data-testid="chat-message"]',
                    '.chat-entry',
                    'div[class*="message"]'
                ];
                let count = 0;
                for (const s of sels) { count = Math.max(count, document.querySelectorAll(s).length); }
                return count;
            } catch(e) { return -1; }
        })();
        """
        def _handle_count(count):
            try:
                if count is None or count == -1:
                    return
                count = int(count)
                # If count decreased (chat cleared/reloaded), reset baseline
                if count < self._last_msg_count:
                    self._last_msg_count = count
                if count > self._last_msg_count:
                    self._msg_count += (count - self._last_msg_count)
                    self._last_msg_at = __import__('time').time()
                    self._last_msg_count = count
                self._update_stats_label()
            except Exception:
                pass

        try:
            if hasattr(self, 'web') and self.web:
                self.web.page().runJavaScript(js, 0, _handle_count)
        except Exception:
            pass

        # Always refresh label (updates "ago" time)
        self._update_stats_label()

    def _update_stats_label(self):
        if not hasattr(self, '_stats_label'):
            return
        import time
        reconnecting = bool(getattr(self, '_main_retry_timer', None) and self._main_retry_timer.isActive())
        if not self._connected:
            if reconnecting:
                self._stats_label.setText("↻ reconectando...")
                if hasattr(self, '_stats_pulse') and self._stats_pulse.state() != QAbstractAnimation.Running:
                    self._stats_pulse.start()
            else:
                self._stats_label.setText("● desconectado")
                if hasattr(self, '_stats_pulse'):
                    self._stats_pulse.stop()
                    self._stats_effect.setOpacity(1.0)
            return
        if hasattr(self, '_stats_pulse'):
            self._stats_pulse.stop()
            self._stats_effect.setOpacity(1.0)
        if self._last_msg_at is None:
            ago = "--"
        else:
            delta = int(time.time() - self._last_msg_at)
            if delta < 60:
                ago = f"{delta}s"
            else:
                ago = f"{delta // 60}m"
        self._stats_label.setText(f"✓ conectado | msgs: {self._msg_count} | última: {ago}")

    def reload_chat(self):
        """Manual reconnect/reload for main (and dual when enabled)."""
        self._main_retry_count = 0
        self._dual_retry_count = 0
        self._main_retry_timer.stop()
        self._dual_retry_timer.stop()
        self._show_osd("Recarregando chat...")
        if self.current_url:
            self.web.setUrl(QUrl(self.current_url))
        else:
            self.web.reload()
        if self.cfg.get("dual_enabled", False) and self.current_url2:
            self.web2.setUrl(QUrl(self.current_url2))

    def apply_config(self, reload_url: bool = False):
        self.setWindowOpacity(self.cfg.get("opacity", 0.95))
        zoom = self.cfg.get("zoom", 1.0)
        self.web.setZoomFactor(zoom)
        self.web2.setZoomFactor(zoom)

        hk_lock = self.cfg.get("hotkey_lock", "F8")
        hk_hide = self.cfg.get("hotkey_hide", "F9")
        ch = (self.cfg.get("channel") or "").strip() or "OBS Ghost Chat"
        dual_on = self.cfg.get("dual_enabled", False)
        ch2 = self.cfg.get("dual_channel", "").strip()
        title_ch = f"{ch} + {ch2}" if (dual_on and ch2) else ch
        self.title_lbl.setText(f"{title_ch}  •  {hk_lock}: Travar  •  {hk_hide}: Ocultar")

        excl = self.cfg.get("exclude_from_capture", True)
        self.obs_badge.setVisible(excl)

        new_url = build_chat_url(self.cfg)
        if reload_url or new_url != self.current_url:
            self._main_retry_count = 0
            self._main_retry_timer.stop()
            self.current_url = new_url
            self.web.setUrl(QUrl(new_url))
        else:
            self._inject_css()

        if dual_on:
            orient = Qt.Horizontal if self.cfg.get("dual_layout") == "horizontal" else Qt.Vertical
            self.splitter.setOrientation(orient)
            self.web2.show()
            new_url2 = build_dual_chat_url(self.cfg)
            if reload_url or new_url2 != self.current_url2:
                self._dual_retry_count = 0
                self._dual_retry_timer.stop()
                self.current_url2 = new_url2
                self.web2.setUrl(QUrl(new_url2))
        else:
            self._dual_retry_timer.stop()
            self._dual_retry_count = 0
            self.web2.hide()
            if self.current_url2:
                self.current_url2 = ""
                self.web2.setUrl(QUrl("about:blank"))

        hwnd = int(self.winId())
        set_capture_exclusion(hwnd, excl)
        if self.locked and not self.interactive:
            set_click_through(hwnd, True)

    def _apply_preview(self, preview_cfg: dict):
        self.cfg = dict(preview_cfg)
        self.setWindowOpacity(self.cfg.get("opacity", 0.95))
        zoom = self.cfg.get("zoom", 1.0)
        self.web.setZoomFactor(zoom)
        
        dual_on = self.cfg.get("dual_enabled", False)
        if dual_on:
            self.web2.show()
            zoom2 = self.cfg.get("zoom", 1.0)
            self.web2.setZoomFactor(zoom2)
        else:
            self.web2.hide()
            
        # Set orientation for dual chat
        if dual_on:
            orient = Qt.Horizontal if self.cfg.get("dual_layout") == "horizontal" else Qt.Vertical
            self.splitter.setOrientation(orient)
        
        self._inject_css()

        # Settings that need a fresh page (channel/platform/URL/dual) reload
        # automatically shortly after the user stops editing — no Save needed.
        try:
            new_url = build_chat_url(self.cfg)
            new_url2 = build_dual_chat_url(self.cfg) if dual_on else ""
        except Exception:
            return
        if new_url != self.current_url or new_url2 != self.current_url2:
            self._preview_reload_timer.start(700)
        else:
            self._preview_reload_timer.stop()

    def _on_preview_reload(self):
        """Apply the previewed chat-source changes after a short idle delay."""
        self._show_osd("Recarregando chat...")
        self.apply_config(reload_url=True)

    def toggle_lock(self):
        self.locked = not self.locked
        self.interactive = False
        hwnd = int(self.winId())

        if self.locked:
            self.top_bar.hide()
            self.bottom_bar.hide()
            self._width_right_handle.hide()
            self._height_handle.hide()
            set_click_through(hwnd, True)
            self._save_geometry()
            scroll_js = build_scroll_bottom_js()
            self.web_page.runJavaScript(scroll_js)
            if self.cfg.get("dual_enabled", False):
                self.web2_page.runJavaScript(scroll_js)
            self._show_osd("🔒 TRAVADO — Cliques passam para o jogo")
        else:
            set_click_through(hwnd, False)
            self.top_bar.show()
            self.bottom_bar.show()
            self._width_right_handle.show()
            self._height_handle.show()
            self._width_right_handle.raise_()
            self._height_handle.raise_()
            self._show_osd("🔓 DESTRAVADO — Arraste ou configure")
        self._inject_css()
        self._update_compact_mode()

    def toggle_interactive(self):
        """Temporarily allow clicking/typing in chat without showing window borders."""
        # If overlay is hidden, show it first
        if self.hidden_by_user:
            self.hidden_by_user = False
            self.show()

        # If unlocked, lock first so we enter a clean interactive state
        if not self.locked:
            self.locked = True
            self.interactive = False
            # hide bars like locked mode
            self.top_bar.hide()
            self.bottom_bar.hide()
            self._width_right_handle.hide()
            self._height_handle.hide()
            self._save_geometry()

        self.interactive = not self.interactive
        hwnd = int(self.winId())

        if self.interactive:
            # Interactive mode: allow mouse/keyboard input, keep bars hidden
            self.top_bar.hide()
            self.bottom_bar.hide()
            self._width_right_handle.hide()
            self._height_handle.hide()
            set_click_through(hwnd, False)
            bring_to_front(hwnd)
            self.raise_()
            self.activateWindow()
            self._show_osd("⌨️ MODO INTERATIVO — Pode rolar/digitar")
        else:
            # Return to locked/pass-through mode
            set_click_through(hwnd, True)
            scroll_js = build_scroll_bottom_js()
            try:
                self.web_page.runJavaScript(scroll_js)
            except Exception:
                pass
            if self.cfg.get("dual_enabled", False):
                try:
                    self.web2_page.runJavaScript(scroll_js)
                except Exception:
                    pass
            self._show_osd("🔒 TRAVADO — Cliques no jogo")

        self._inject_css()

    def reveal_from_second_instance(self):
        """Bring the existing overlay into view if launched a second time."""
        self.hidden_by_user = False
        self.show()
        # Visibility and lock state are independent: a second launch must not
        # silently unlock an overlay the user deliberately locked.
        bring_to_front(int(self.winId()))
        self.raise_()
        self.activateWindow()
        self._show_osd("⚡ Já está aberto")

    def toggle_visibility(self):
        self.hidden_by_user = not self.hidden_by_user
        if self.hidden_by_user:
            self.hide()
        else:
            self.show()
            hwnd = int(self.winId())
            set_capture_exclusion(hwnd, self.cfg.get("exclude_from_capture", True))
            if self.locked and not self.interactive:
                set_click_through(hwnd, True)
            self._show_osd("👁️ OVERLAY VISÍVEL")

    def _open_popup_browser(self):
        """Handle target=_blank / window.open() login popups inside the app."""
        dlg = LoginDialog(self, self.profile, "about:blank")
        dlg.finished.connect(lambda _: self.web.reload())
        dlg.show()
        return dlg.page

    def open_login(self):
        """Open Edge WebView2 login window and import session cookies into QtWebEngine."""
        if getattr(self, "_login_running", False):
            self._show_osd("Login já está em andamento...")
            return
        plat = self.cfg.get("platform", "Twitch")
        login_urls = {
            "Twitch": "https://www.twitch.tv/login",
            "YouTube": "https://accounts.google.com/ServiceLogin?service=youtube",
            "Kick": "https://kick.com/",
        }
        url = login_urls.get(plat, "https://www.twitch.tv/login")

        fd, cookie_file = tempfile.mkstemp(prefix="obs_ghost_cookies_", suffix=".json")
        os.close(fd)
        if os.path.exists(cookie_file):
            os.remove(cookie_file)

        self._login_running = True
        self._login_proc = QProcess(self)
        self._login_proc.finished.connect(
            lambda: self._import_login_cookies(cookie_file)
        )
        self._login_proc.errorOccurred.connect(lambda _e: setattr(self, "_login_running", False))
        if getattr(sys, "frozen", False):
            self._login_proc.start(
                sys.executable, ["--login-helper", url, cookie_file]
            )
        else:
            helper = os.path.join(os.path.dirname(os.path.abspath(__file__)), "login_helper.py")
            py_exe = sys.executable.replace("pythonw.exe", "python.exe")
            self._login_proc.start(py_exe, [helper, url, cookie_file])

    def _import_login_cookies(self, cookie_file: str):
        self._login_running = False
        if not os.path.exists(cookie_file):
            return
        try:
            with open(cookie_file, "r", encoding="utf-8") as f:
                cookies = json.load(f)
            if not isinstance(cookies, list):
                raise ValueError("Lista de cookies inválida.")
            store = self.profile.cookieStore()
            fallback_expiry = QDateTime.currentDateTimeUtc().addDays(30)
            imported = 0
            for item in cookies:
                # A partially written cookie file used to raise KeyError and
                # abort mid-import, leaving only some cookies installed.
                if not isinstance(item, dict):
                    continue
                name = item.get("name")
                value = item.get("value")
                if not isinstance(name, str) or not isinstance(value, str) or not name:
                    continue
                qc = QNetworkCookie(
                    QByteArray(name.encode("utf-8")),
                    QByteArray(value.encode("utf-8")),
                )
                domain = item.get("domain") or ".twitch.tv"
                if not isinstance(domain, str) or not domain:
                    domain = ".twitch.tv"
                path = item.get("path")
                qc.setDomain(domain)
                qc.setPath(path if isinstance(path, str) and path else "/")
                qc.setSecure(bool(item.get("secure")))
                qc.setHttpOnly(bool(item.get("httponly")))
                # Honour the real expiry: expires<=0 means a session cookie.
                expires = item.get("expires")
                if expires is None:
                    qc.setExpirationDate(fallback_expiry)
                else:
                    try:
                        exp = float(expires)
                    except (TypeError, ValueError, OverflowError):
                        exp = 0.0
                    if exp > 0:
                        qc.setExpirationDate(QDateTime.fromSecsSinceEpoch(int(exp), Qt.UTC))
                origin = QUrl(f"https://{domain.lstrip('.')}/")
                store.setCookie(qc, origin)
                imported += 1
            if not imported:
                raise ValueError("Nenhum cookie válido encontrado.")

            def _reload_after_login():
                try:
                    self.web.reload()
                except Exception:
                    pass
                if self.cfg.get("dual_enabled", False):
                    try:
                        self.web2.reload()
                    except Exception:
                        pass

            QTimer.singleShot(400, _reload_after_login)
            self._show_osd("Conta conectada. Recarregando chat...")
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            self._show_osd("Falha ao importar login.")
        finally:
            try:
                os.remove(cookie_file)
            except OSError:
                pass

    def open_settings(self):
        was_locked = self.locked
        if was_locked:
            self.toggle_lock()
        dlg = SettingsDialog(
            self,
            self.cfg,
            preview_callback=self._apply_preview,
            login_callback=self.open_login,
            update_callback=self.open_update_dialog,
        )
        if dlg.exec() == QDialog.Accepted:
            self._preview_reload_timer.stop()
            self.cfg = dlg.get_config()
            self._save_geometry()
            save_config(self.cfg)
            set_windows_autostart(self.cfg.get("auto_start", False))
            self._rebuild_profiles_menu()
            self._register_hotkeys()
            self.apply_config(reload_url=False)
        if was_locked:
            self.toggle_lock()

    def _save_geometry(self):
        geo = self.geometry()
        self.cfg["x"] = geo.x()
        self.cfg["y"] = geo.y()
        self.cfg["width"] = geo.width()
        self.cfg["height"] = geo.height()
        save_config(self.cfg)

    def _update_compact_mode(self, width=None, height=None):
        """Hide chrome on small windows so the saved pixels become chat space."""
        if not hasattr(self, "top_bar"):
            return
        # Locked and interactive modes manage bar visibility themselves.
        if self.locked or self.interactive:
            return
        geo = self.geometry()
        width = geo.width() if width is None else width
        height = geo.height() if height is None else height
        compact = width < 200 or height < 160
        self._compact_mode = compact
        self.top_bar.setVisible(not compact)
        self._stats_label.setVisible(not compact)
        self.bottom_bar.setFixedHeight(14 if compact else 20)
        self._width_right_handle.setVisible(True)
        self._height_handle.setVisible(True)
        self._width_right_handle.raise_()
        self._height_handle.raise_()

    def _cycle_size(self):
        """F3: cycle Mini -> Compacto -> Normal."""
        self._size_preset_index = (self._size_preset_index + 1) % len(SIZE_PRESETS)
        name, width, height = SIZE_PRESETS[self._size_preset_index]
        # First hide the chrome to avoid layout minimum constraints from
        # the top bar (which can force the window to stay >= ~200 px wide).
        compact = width < 200 or height < 160
        self._compact_mode = compact
        self.top_bar.setVisible(not compact)
        self._stats_label.setVisible(not compact)
        self.bottom_bar.setFixedHeight(14 if compact else 20)
        # Now resize - use resize() rather than setGeometry() to avoid
        # layout recalculations that can clamp to minimum size hints.
        self.resize(width, height)
        self._save_geometry()
        self._show_osd(f"📐 {name}: {width}×{height}")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_compact_mode()
        # Layout handles positioning automatically via QHBoxLayout with stretches
        # Just ensure they stay on top
        if hasattr(self, '_width_right_handle') and self._width_right_handle:
            self._width_right_handle.raise_()
        if hasattr(self, '_height_handle') and self._height_handle:
            self._height_handle.raise_()

    def eventFilter(self, source, event):
        from PySide6.QtCore import QEvent
        
        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            pos = event.globalPosition().toPoint()
            
            # Check if click is on height handle (bottom center)
            if source is self._height_handle:
                self._resize_active = True
                self._resize_type = "height"
                self._resize_start_pos = pos
                geo = self.geometry()
                self._resize_start_geo = QRect(geo.x(), geo.y(), geo.width(), geo.height())
                event.accept()
                return True
            
            
            # Check if click is on right corner handle (width resize from right)
            if source is self._width_right_handle:
                self._resize_active = True
                self._resize_type = "width"
                self._resize_side = "right"
                self._resize_start_pos = pos
                geo = self.geometry()
                self._resize_start_geo = QRect(geo.x(), geo.y(), geo.width(), geo.height())
                event.accept()
                return True
            
            # Drag window from top bar or bottom bar (not from chat area)
            if not self.locked and source in (self.top_bar, self.bottom_bar, self.container):
                local_pos = self.mapFromGlobal(pos)
                if local_pos.y() < 40 or local_pos.y() > self.container.height() - 20:
                    self._drag_pos = pos - self.frameGeometry().topLeft()
                    event.accept()
                    return True
        
        elif event.type() == QEvent.MouseMove:
            pos = event.globalPosition().toPoint()
            
            # Active resize - width handle (right side)
            if self._resize_active and self._resize_type == "width":
                if self._resize_start_pos is not None:
                    dx = pos.x() - self._resize_start_pos.x()
                    geo = self._resize_start_geo
                    new_w = max(MIN_OVERLAY_WIDTH, geo.width() + dx)
                    self.setGeometry(geo.x(), geo.y(), new_w, geo.height())
                event.accept()
                return True
            
            # Active resize - height handle
            if self._resize_active and self._resize_type == "height":
                if self._resize_start_pos is not None:
                    dy = pos.y() - self._resize_start_pos.y()
                    geo = self._resize_start_geo
                    new_h = geo.height() + dy
                    if new_h >= MIN_OVERLAY_HEIGHT:
                        self.setGeometry(geo.x(), geo.y(), geo.width(), new_h)
                event.accept()
                return True
            
            # Drag window
            if self._drag_pos and (event.buttons() & Qt.LeftButton):
                new_pos = pos - self._drag_pos
                geo = self.geometry()
                self.setGeometry(new_pos.x(), new_pos.y(), geo.width(), geo.height())
                event.accept()
                return True
            
            # Update cursor when hovering handles
            if source is self._height_handle:
                self._height_handle.setCursor(Qt.SizeVerCursor)
                event.accept()
                return True
            if source is self._width_right_handle:
                self._width_right_handle.setCursor(Qt.SizeHorCursor)
                event.accept()
                return True
        
        elif event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
            if self._resize_active:
                self._resize_active = False
                self._resize_type = None
                self._resize_side = None
                self._resize_start_pos = None
                self._resize_start_geo = None
                self._save_geometry()
                event.accept()
                return True
            if self._drag_pos is not None:
                self._drag_pos = None
                self._save_geometry()
                event.accept()
                return True
        
        return super().eventFilter(source, event)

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
        self._upd_worker.error.connect(self._on_auto_update_error)
        self._upd_worker.done.connect(self._upd_thread.quit)
        self._upd_thread.finished.connect(self._upd_worker.deleteLater)
        self._upd_thread.finished.connect(self._upd_thread.deleteLater)
        self._upd_thread.start()

    def _on_auto_update_error(self, message):
        # A silent failure made "no update" indistinguishable from an
        # unreachable GitHub / bad release assets.
        self._upd_thread.quit()
        print(f"[auto-update] falha: {message}", file=sys.stderr)
        if self.cfg.get("show_osd", True):
            self._show_osd("Falha ao verificar atualizações.")

    def _on_auto_update_result(self, rel):
        try:
            if not rel or not is_newer(rel.version, APP_VERSION):
                return
        except Exception:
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

    def close_app(self):
        self._save_geometry()
        for hk_id in (HOTKEY_LOCK_ID, HOTKEY_HIDE_ID, HOTKEY_INTERACT_ID, HOTKEY_SIZE_ID):
            user32.UnregisterHotKey(None, hk_id)
        if hasattr(self, "tray") and self.tray:
            self.tray.hide()
        self.web.setPage(None)
        self.web_page.deleteLater()
        self.web2.setPage(None)
        self.web2_page.deleteLater()
        QApplication.quit()


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "--login-helper":
        from login_helper import run_login

        run_login(sys.argv[2], sys.argv[3])
        return

    cleanup_old_backup()

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Single-instance check
    probe = QLocalSocket()
    probe.connectToServer(INSTANCE_SERVER_NAME)
    if probe.waitForConnected(250):
        probe.write(b"SHOW")
        probe.waitForBytesWritten(250)
        probe.disconnectFromServer()
        sys.exit(0)

    QLocalServer.removeServer(INSTANCE_SERVER_NAME)
    server = QLocalServer()
    if not server.listen(INSTANCE_SERVER_NAME):
        race_probe = QLocalSocket()
        race_probe.connectToServer(INSTANCE_SERVER_NAME)
        if race_probe.waitForConnected(250):
            race_probe.write(b"SHOW")
            race_probe.waitForBytesWritten(250)
            race_probe.disconnectFromServer()
            sys.exit(0)
        print(
            f"[single-instance] aviso: {server.errorString()} (iniciando mesmo assim)",
            file=sys.stderr,
        )
        server = None

    overlay = ChatOverlay()
    overlay.show()

    if server is not None:
        def on_new_connection():
            conn = server.nextPendingConnection()
            if conn:
                conn.close()
            overlay.reveal_from_second_instance()

        server.newConnection.connect(on_new_connection)

    hotkey_filter = HotkeyFilter(
        overlay.toggle_lock,
        overlay.toggle_visibility,
        overlay.toggle_interactive,
        overlay._cycle_size,
    )
    app.installNativeEventFilter(hotkey_filter)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
