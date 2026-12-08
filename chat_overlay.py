"""OBS Ghost Chat — Click-through, capture-invisible in-game chat overlay."""

import json
import os
import sys
import tempfile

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

os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", " ".join(_chromium_flags))

from PySide6.QtCore import QByteArray, QDateTime, QPoint, QProcess, QRect, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket, QNetworkCookie
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSizeGrip,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from overlay_core import (
    DEFAULT_CONFIG,
    HOTKEY_HIDE_ID,
    HOTKEY_INTERACT_ID,
    HOTKEY_LOCK_ID,
    HOTKEY_MAP,
    PROFILE_DIR,
    HotkeyFilter,
    bring_to_front,
    build_chat_url,
    load_config,
    play_alert_sound,
    resource_path,
    save_config,
    set_capture_exclusion,
    set_click_through,
    set_windows_autostart,
    user32,
)
from settings_ui import SettingsDialog
from themes import build_injected_css, build_scroll_bottom_js

INSTANCE_SERVER_NAME = "OBSGhostChatSingleInstance"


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


class ChatOverlay(QMainWindow):
    """Main frameless always-on-top chat overlay window."""

    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.locked = False
        self.interactive = False
        self.hidden_by_user = False
        self._drag_pos: QPoint | None = None

        self.setWindowTitle("OBS Ghost Chat")
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setGeometry(
            self.cfg["x"],
            self.cfg["y"],
            self.cfg["width"],
            self.cfg["height"],
        )

        self.container = QWidget(self)
        self.setCentralWidget(self.container)
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # Top control bar (visible when unlocked)
        self.top_bar = QWidget()
        self.top_bar.setFixedHeight(32)
        self.top_bar.setStyleSheet(
            "background-color: rgba(15, 17, 23, 240); border-top-left-radius: 8px; "
            "border-top-right-radius: 8px; border-bottom: 1px solid #262b36;"
        )
        bar = QHBoxLayout(self.top_bar)
        bar.setContentsMargins(10, 2, 6, 2)
        bar.setSpacing(6)

        self.title_lbl = QLabel()
        self.title_lbl.setStyleSheet("color: #e6edf3; font-size: 11px; font-weight: bold;")
        bar.addWidget(self.title_lbl)

        self.obs_badge = QLabel("OBS: INVISÍVEL")
        self.obs_badge.setStyleSheet(
            "color: #3fb950; background: rgba(63, 185, 80, 0.15); "
            "border: 1px solid rgba(63, 185, 80, 0.4); border-radius: 4px; "
            "padding: 1px 5px; font-size: 10px; font-weight: bold;"
        )
        bar.addWidget(self.obs_badge)
        bar.addStretch()

        self.btn_reload = QPushButton("↻")
        self.btn_reload.setToolTip("Recarregar Chat")
        self.btn_reload.setFixedSize(24, 22)
        self.btn_reload.setStyleSheet(
            "QPushButton { background: #21262d; color: #e6edf3; border: 1px solid #30363d; border-radius: 4px; }"
            "QPushButton:hover { background: #30363d; }"
        )
        self.btn_reload.clicked.connect(lambda: self.web.reload())
        bar.addWidget(self.btn_reload)

        self.btn_cfg = QPushButton("Config")
        self.btn_cfg.setFixedSize(54, 22)
        self.btn_cfg.setStyleSheet(
            "QPushButton { background: #21262d; color: #e6edf3; border: 1px solid #30363d; border-radius: 4px; font-size: 11px; }"
            "QPushButton:hover { background: #30363d; }"
        )
        self.btn_cfg.clicked.connect(self.open_settings)
        bar.addWidget(self.btn_cfg)

        self.btn_lock = QPushButton("Travar")
        self.btn_lock.setFixedSize(54, 22)
        self.btn_lock.setStyleSheet(
            "QPushButton { background: #1f6feb; color: #fff; border: none; border-radius: 4px; font-size: 11px; font-weight: bold; }"
            "QPushButton:hover { background: #388bfd; }"
        )
        self.btn_lock.clicked.connect(self.toggle_lock)
        bar.addWidget(self.btn_lock)

        self.main_layout.addWidget(self.top_bar)

        # Floating OSD toast pill
        self.osd_label = QLabel(self.container)
        self.osd_label.setAlignment(Qt.AlignCenter)
        self.osd_label.setStyleSheet(
            "background: rgba(15, 17, 23, 235); color: #ffffff; "
            "border: 1px solid #388bfd; border-radius: 12px; "
            "padding: 5px 14px; font-size: 11px; font-weight: bold;"
        )
        self.osd_label.hide()
        self._osd_timer = QTimer(self)
        self._osd_timer.setSingleShot(True)
        self._osd_timer.timeout.connect(self.osd_label.hide)

        # Persistent WebEngine profile (capped HTTP cache to prevent bloat)
        os.makedirs(PROFILE_DIR, exist_ok=True)
        self.profile = QWebEngineProfile("OBSGhostChat", self)
        self.profile.setPersistentStoragePath(PROFILE_DIR)
        self.profile.setCachePath(os.path.join(PROFILE_DIR, "cache"))
        self.profile.setHttpCacheMaximumSize(25 * 1024 * 1024)

        self.web = QWebEngineView()
        self.web_page = OverlayWebPage(
            self.profile, self.web, self._open_popup_browser, self._on_chat_event
        )
        s = self.web_page.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.TouchIconsEnabled, False)
        self.web.setPage(self.web_page)
        self.web_page.setBackgroundColor(QColor(0, 0, 0, 0))
        self.web.loadFinished.connect(self._on_load_finished)
        self.main_layout.addWidget(self.web)

        # Bottom resize bar (visible when unlocked)
        self.bottom_bar = QWidget()
        self.bottom_bar.setFixedHeight(16)
        self.bottom_bar.setStyleSheet(
            "background-color: rgba(15, 17, 23, 215); "
            "border-bottom-left-radius: 8px; border-bottom-right-radius: 8px;"
        )
        bot = QHBoxLayout(self.bottom_bar)
        bot.setContentsMargins(8, 0, 2, 0)
        hint = QLabel("Arraste a barra acima para mover • Redimensione aqui ↘")
        hint.setStyleSheet("color: #8b949e; font-size: 9px;")
        bot.addWidget(hint)
        bot.addStretch()
        self.grip = QSizeGrip(self.bottom_bar)
        bot.addWidget(self.grip)
        self.main_layout.addWidget(self.bottom_bar)

        self.current_url = ""
        self._css_timer = QTimer(self)
        self._css_timer.setSingleShot(True)
        self._css_timer.timeout.connect(self._inject_css)

        self.apply_config(reload_url=True)
        self._setup_tray()
        self._register_hotkeys()

        if self.cfg.get("start_locked", False):
            QTimer.singleShot(300, self.toggle_lock)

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
        self.tray.setToolTip("OBS Ghost Chat")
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
        act_reload.triggered.connect(lambda: self.web.reload())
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
        if evt in ("mention", "msg"):
            play_alert_sound(evt)

    def _register_hotkeys(self):
        for hk_id in (HOTKEY_LOCK_ID, HOTKEY_HIDE_ID, HOTKEY_INTERACT_ID):
            user32.UnregisterHotKey(None, hk_id)
        used = set()
        bindings = [
            (HOTKEY_LOCK_ID, self.cfg.get("hotkey_lock", "F8"), 0x77),
            (HOTKEY_HIDE_ID, self.cfg.get("hotkey_hide", "F9"), 0x78),
            (HOTKEY_INTERACT_ID, self.cfg.get("hotkey_interact", "F10"), 0x79),
        ]
        for hk_id, key_name, fallback in bindings:
            vk = HOTKEY_MAP.get(key_name, fallback)
            if vk not in used:
                used.add(vk)
                user32.RegisterHotKey(None, hk_id, 0, vk)

    def _show_osd(self, text: str):
        if not self.cfg.get("show_osd", True):
            return
        self.osd_label.setText(text)
        self.osd_label.adjustSize()
        x = max(8, (self.width() - self.osd_label.width()) // 2)
        self.osd_label.move(x, 12)
        self.osd_label.raise_()
        self.osd_label.show()
        self._osd_timer.start(1300)

    def _inject_css(self):
        self.web_page.runJavaScript(build_injected_css(self.cfg, self.interactive))

    def _on_load_finished(self, ok: bool):
        if ok:
            self._inject_css()
            self._css_timer.start(1500)

    def apply_config(self, reload_url: bool = False):
        self.setWindowOpacity(self.cfg.get("opacity", 0.95))
        self.web.setZoomFactor(self.cfg.get("zoom", 1.0))

        hk_lock = self.cfg.get("hotkey_lock", "F8")
        hk_hide = self.cfg.get("hotkey_hide", "F9")
        ch = self.cfg.get("channel", "sil_xyst")
        self.title_lbl.setText(f"{ch}  •  {hk_lock}: Travar  •  {hk_hide}: Ocultar")

        excl = self.cfg.get("exclude_from_capture", True)
        self.obs_badge.setVisible(excl)

        new_url = build_chat_url(self.cfg)
        if reload_url or new_url != self.current_url:
            self.current_url = new_url
            self.web.setUrl(QUrl(new_url))
        else:
            self._inject_css()

        hwnd = int(self.winId())
        set_capture_exclusion(hwnd, excl)
        if self.locked and not self.interactive:
            set_click_through(hwnd, True)

    def _apply_preview(self, preview_cfg: dict):
        self.cfg = dict(preview_cfg)
        self.setWindowOpacity(self.cfg.get("opacity", 0.95))
        self.web.setZoomFactor(self.cfg.get("zoom", 1.0))
        self._inject_css()

    def toggle_lock(self):
        self.locked = not self.locked
        self.interactive = False
        hwnd = int(self.winId())

        if self.locked:
            self.top_bar.hide()
            self.bottom_bar.hide()
            set_click_through(hwnd, True)
            self._save_geometry()
            self.web_page.runJavaScript(build_scroll_bottom_js())
            self._show_osd("🔒 TRAVADO — Cliques passam para o jogo")
        else:
            set_click_through(hwnd, False)
            self.top_bar.show()
            self.bottom_bar.show()
            self._show_osd("🔓 DESTRAVADO — Arraste ou configure")
        self._inject_css()

    def toggle_interactive(self):
        """Temporarily allow clicking/typing in chat without showing window borders."""
        if not self.locked:
            self.toggle_lock()
            return
        self.interactive = not self.interactive
        hwnd = int(self.winId())
        if self.interactive:
            set_click_through(hwnd, False)
            self._show_osd("⌨️ MODO INTERATIVO — Pode rolar/digitar")
        else:
            set_click_through(hwnd, True)
            self.web_page.runJavaScript(build_scroll_bottom_js())
            self._show_osd("🔒 TRAVADO — Cliques no jogo")
        self._inject_css()

    def reveal_from_second_instance(self):
        """Bring the existing overlay into view if launched a second time."""
        self.hidden_by_user = False
        self.show()
        if self.locked:
            self.toggle_lock()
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

        self._login_proc = QProcess(self)
        self._login_proc.finished.connect(
            lambda: self._import_login_cookies(cookie_file)
        )
        if getattr(sys, "frozen", False):
            self._login_proc.start(
                sys.executable, ["--login-helper", url, cookie_file]
            )
        else:
            helper = os.path.join(os.path.dirname(os.path.abspath(__file__)), "login_helper.py")
            py_exe = sys.executable.replace("pythonw.exe", "python.exe")
            self._login_proc.start(py_exe, [helper, url, cookie_file])

    def _import_login_cookies(self, cookie_file: str):
        if not os.path.exists(cookie_file):
            return
        try:
            with open(cookie_file, "r", encoding="utf-8") as f:
                cookies = json.load(f)
            store = self.profile.cookieStore()
            expiry = QDateTime.currentDateTimeUtc().addDays(30)
            for item in cookies:
                qc = QNetworkCookie(
                    QByteArray(item["name"].encode("utf-8")),
                    QByteArray(item["value"].encode("utf-8")),
                )
                domain = item.get("domain") or ".twitch.tv"
                qc.setDomain(domain)
                qc.setPath(item.get("path") or "/")
                qc.setSecure(bool(item.get("secure")))
                qc.setHttpOnly(bool(item.get("httponly")))
                qc.setExpirationDate(expiry)
                origin = QUrl(f"https://{domain.lstrip('.')}/")
                store.setCookie(qc, origin)
            QTimer.singleShot(400, self.web.reload)
            self._show_osd("✅ Conta conectada!")
        except (OSError, json.JSONDecodeError):
            pass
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
        )
        if dlg.exec() == QDialog.Accepted:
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

    def mousePressEvent(self, event):
        if not self.locked and event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if not self.locked and self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        if self._drag_pos is not None:
            self._drag_pos = None
            self._save_geometry()

    def close_app(self):
        self._save_geometry()
        for hk_id in (HOTKEY_LOCK_ID, HOTKEY_HIDE_ID, HOTKEY_INTERACT_ID):
            user32.UnregisterHotKey(None, hk_id)
        self.web.setPage(None)
        self.web_page.deleteLater()
        QApplication.quit()


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "--login-helper":
        from login_helper import run_login

        run_login(sys.argv[2], sys.argv[3])
        return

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
    server.listen(INSTANCE_SERVER_NAME)

    overlay = ChatOverlay()
    overlay.show()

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
    )
    app.installNativeEventFilter(hotkey_filter)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
