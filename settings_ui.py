"""Tabbed Settings dialog with live preview for OBS Ghost Chat."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from overlay_core import HOTKEY_MAP, detect_obs_twitch_channel
from themes import THEMES


class SettingsDialog(QDialog):
    """Modern dark tabbed settings dialog with real-time live preview."""

    def __init__(self, parent, cfg: dict, preview_callback=None):
        super().__init__(parent)
        self.setWindowTitle("OBS Ghost Chat — Configurações")
        self.setMinimumWidth(500)
        self.original_cfg = dict(cfg)
        self.cfg = dict(cfg)
        self.preview_callback = preview_callback

        self.setStyleSheet("""
            QDialog {
                background: #0f1117;
                color: #e6edf3;
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
            }
            QTabWidget::pane {
                border: 1px solid #262b36;
                border-radius: 6px;
                background: #151821;
                padding: 8px;
            }
            QTabBar::tab {
                background: #151821;
                color: #8b949e;
                padding: 8px 16px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 3px;
                font-weight: 600;
            }
            QTabBar::tab:selected {
                background: #1f6feb;
                color: #ffffff;
            }
            QGroupBox {
                border: 1px solid #262b36;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #8b949e;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLineEdit, QComboBox {
                background: #0d1117;
                color: #e6edf3;
                border: 1px solid #30363d;
                border-radius: 5px;
                padding: 6px 8px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #388bfd;
            }
            QPushButton {
                background: #21262d;
                color: #e6edf3;
                border: 1px solid #30363d;
                border-radius: 5px;
                padding: 7px 14px;
            }
            QPushButton:hover {
                background: #30363d;
            }
            QPushButton#primary {
                background: #1f6feb;
                border: none;
                font-weight: bold;
            }
            QPushButton#primary:hover {
                background: #388bfd;
            }
            QCheckBox {
                spacing: 8px;
            }
        """)

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        tabs.addTab(self._build_chat_tab(), "Canal")
        tabs.addTab(self._build_look_tab(), "Aparência")
        tabs.addTab(self._build_controls_tab(), "Posição e Atalhos")
        root.addWidget(tabs)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Salvar e Aplicar")
        btn_save.setObjectName("primary")
        btn_save.clicked.connect(self.accept)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        root.addLayout(btn_row)

        self.rejected.connect(self._restore_original)
        self._on_platform_change(self.platform_cb.currentText())

    def _build_chat_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp = QGroupBox("Fonte do Chat")
        form = QFormLayout(grp)

        self.platform_cb = QComboBox()
        self.platform_cb.addItems(["Twitch", "YouTube", "Kick", "URL Customizada"])
        self.platform_cb.setCurrentText(self.cfg.get("platform", "Twitch"))
        self.platform_cb.currentTextChanged.connect(self._on_platform_change)
        form.addRow("Plataforma:", self.platform_cb)

        ch_row = QHBoxLayout()
        self.channel_input = QLineEdit(self.cfg.get("channel", ""))
        self.channel_input.setPlaceholderText("Nome do canal ou ID da live")
        self.btn_detect = QPushButton("Detectar do OBS")
        self.btn_detect.clicked.connect(self._detect_obs)
        ch_row.addWidget(self.channel_input)
        ch_row.addWidget(self.btn_detect)
        self.lbl_channel = QLabel("Canal / ID:")
        form.addRow(self.lbl_channel, ch_row)

        self.custom_input = QLineEdit(self.cfg.get("custom_url", ""))
        self.custom_input.setPlaceholderText("https://...")
        self.lbl_custom = QLabel("URL Completa:")
        form.addRow(self.lbl_custom, self.custom_input)

        layout.addWidget(grp)

        info = QLabel(
            "Dica: Você não precisa adicionar nada nas cenas do OBS.\n"
            "O overlay usa uma janela própria invisível para capturas de tela."
        )
        info.setStyleSheet("color: #8b949e; padding: 8px;")
        layout.addWidget(info)
        layout.addStretch()
        return tab

    def _build_look_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp = QGroupBox("Tema e Leitura (Preview em Tempo Real)")
        form = QFormLayout(grp)

        self.theme_cb = QComboBox()
        for name, meta in THEMES.items():
            self.theme_cb.addItem(f"{name} — {meta['description']}", name)
        idx = self.theme_cb.findData(self.cfg.get("theme", "Ghost Glass"))
        if idx >= 0:
            self.theme_cb.setCurrentIndex(idx)
        self.theme_cb.currentIndexChanged.connect(self._emit_live_preview)
        form.addRow("Tema Visual:", self.theme_cb)

        self.bg_alpha_slider = QSlider(Qt.Horizontal)
        self.bg_alpha_slider.setRange(5, 90)
        self.bg_alpha_slider.setValue(int(self.cfg.get("bg_alpha", 45)))
        self.bg_alpha_lbl = QLabel(f"{self.bg_alpha_slider.value()}%")
        self.bg_alpha_slider.valueChanged.connect(self._on_look_slider)
        bga_row = QHBoxLayout()
        bga_row.addWidget(self.bg_alpha_slider)
        bga_row.addWidget(self.bg_alpha_lbl)
        form.addRow("Escuridão do Fundo:", bga_row)

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(25, 100)
        self.opacity_slider.setValue(int(self.cfg.get("opacity", 0.95) * 100))
        self.opacity_lbl = QLabel(f"{self.opacity_slider.value()}%")
        self.opacity_slider.valueChanged.connect(self._on_look_slider)
        op_row = QHBoxLayout()
        op_row.addWidget(self.opacity_slider)
        op_row.addWidget(self.opacity_lbl)
        form.addRow("Opacidade Geral:", op_row)

        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(60, 200)
        self.zoom_slider.setValue(int(self.cfg.get("zoom", 1.0) * 100))
        self.zoom_lbl = QLabel(f"{self.zoom_slider.value()}%")
        self.zoom_slider.valueChanged.connect(self._on_look_slider)
        zm_row = QHBoxLayout()
        zm_row.addWidget(self.zoom_slider)
        zm_row.addWidget(self.zoom_lbl)
        form.addRow("Tamanho do Texto:", zm_row)

        self.hide_chrome_cb = QCheckBox("Ocultar barra de digitação e cabeçalho")
        self.hide_chrome_cb.setChecked(self.cfg.get("hide_chrome", True))
        self.hide_chrome_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_chrome_cb)

        self.hide_badges_cb = QCheckBox("Ocultar insígnias/badges (chat mais limpo)")
        self.hide_badges_cb.setChecked(self.cfg.get("hide_badges", False))
        self.hide_badges_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_badges_cb)

        self.mentions_cb = QCheckBox("Destacar mensagens com @seu_canal")
        self.mentions_cb.setChecked(self.cfg.get("highlight_mentions", True))
        self.mentions_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.mentions_cb)

        self.shadow_cb = QCheckBox("Sombra forte nas letras")
        self.shadow_cb.setChecked(self.cfg.get("text_shadow", True))
        self.shadow_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.shadow_cb)

        layout.addWidget(grp)
        layout.addStretch()
        return tab

    def _build_controls_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp_pos = QGroupBox("Alinhamento Rápido na Tela")
        pos_row = QHBoxLayout(grp_pos)
        for label, corner in [
            ("↖ Sup. Esq", "tl"),
            ("↙ Inf. Esq", "bl"),
            ("↗ Sup. Dir", "tr"),
            ("↘ Inf. Dir", "br"),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, c=corner: self._apply_corner(c))
            pos_row.addWidget(btn)
        layout.addWidget(grp_pos)

        grp_hk = QGroupBox("Atalhos Globais e Privacidade")
        form = QFormLayout(grp_hk)

        self.hk_lock_cb = QComboBox()
        self.hk_lock_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_lock_cb.setCurrentText(self.cfg.get("hotkey_lock", "F8"))
        form.addRow("Travar / Destravar (Click-through):", self.hk_lock_cb)

        self.hk_hide_cb = QComboBox()
        self.hk_hide_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_hide_cb.setCurrentText(self.cfg.get("hotkey_hide", "F9"))
        form.addRow("Mostrar / Esconder Overlay:", self.hk_hide_cb)

        self.hk_interact_cb = QComboBox()
        self.hk_interact_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_interact_cb.setCurrentText(self.cfg.get("hotkey_interact", "F10"))
        form.addRow("Modo Interativo (digitar/rolar):", self.hk_interact_cb)

        self.exclude_cb = QCheckBox("Invisível na captura do OBS (WDA_EXCLUDEFROMCAPTURE)")
        self.exclude_cb.setChecked(self.cfg.get("exclude_from_capture", True))
        form.addRow(self.exclude_cb)

        self.osd_cb = QCheckBox("Mostrar aviso rápido na tela ao usar atalhos")
        self.osd_cb.setChecked(self.cfg.get("show_osd", True))
        form.addRow(self.osd_cb)

        self.start_locked_cb = QCheckBox("Já iniciar travado (pronto para jogar)")
        self.start_locked_cb.setChecked(self.cfg.get("start_locked", False))
        form.addRow(self.start_locked_cb)

        layout.addWidget(grp_hk)
        layout.addStretch()
        return tab

    def _on_platform_change(self, plat: str):
        is_custom = plat == "URL Customizada"
        self.lbl_channel.setVisible(not is_custom)
        self.channel_input.setVisible(not is_custom)
        self.btn_detect.setVisible(plat == "Twitch")
        self.lbl_custom.setVisible(is_custom)
        self.custom_input.setVisible(is_custom)

    def _detect_obs(self):
        ch = detect_obs_twitch_channel()
        if ch:
            self.channel_input.setText(ch)

    def _on_look_slider(self):
        self.bg_alpha_lbl.setText(f"{self.bg_alpha_slider.value()}%")
        self.opacity_lbl.setText(f"{self.opacity_slider.value()}%")
        self.zoom_lbl.setText(f"{self.zoom_slider.value()}%")
        self._emit_live_preview()

    def _emit_live_preview(self):
        if self.preview_callback:
            self.preview_callback(self.get_config())

    def _apply_corner(self, corner: str):
        parent = self.parent()
        screen = parent.screen().availableGeometry() if parent.screen() else QGuiApplication.primaryScreen().availableGeometry()
        w, h = parent.width(), parent.height()
        margin = 24
        if corner == "tl":
            x, y = screen.left() + margin, screen.top() + 80
        elif corner == "bl":
            x, y = screen.left() + margin, screen.bottom() - h - margin
        elif corner == "tr":
            x, y = screen.right() - w - margin, screen.top() + 80
        else:
            x, y = screen.right() - w - margin, screen.bottom() - h - margin
        parent.move(x, y)

    def _restore_original(self):
        if self.preview_callback:
            self.preview_callback(self.original_cfg)

    def get_config(self) -> dict:
        self.cfg["platform"] = self.platform_cb.currentText()
        self.cfg["channel"] = self.channel_input.text().strip()
        self.cfg["custom_url"] = self.custom_input.text().strip()
        self.cfg["theme"] = self.theme_cb.currentData()
        self.cfg["bg_alpha"] = self.bg_alpha_slider.value()
        self.cfg["opacity"] = self.opacity_slider.value() / 100.0
        self.cfg["zoom"] = self.zoom_slider.value() / 100.0
        self.cfg["hide_chrome"] = self.hide_chrome_cb.isChecked()
        self.cfg["hide_badges"] = self.hide_badges_cb.isChecked()
        self.cfg["highlight_mentions"] = self.mentions_cb.isChecked()
        self.cfg["text_shadow"] = self.shadow_cb.isChecked()
        self.cfg["hotkey_lock"] = self.hk_lock_cb.currentText()
        self.cfg["hotkey_hide"] = self.hk_hide_cb.currentText()
        self.cfg["hotkey_interact"] = self.hk_interact_cb.currentText()
        self.cfg["exclude_from_capture"] = self.exclude_cb.isChecked()
        self.cfg["show_osd"] = self.osd_cb.isChecked()
        self.cfg["start_locked"] = self.start_locked_cb.isChecked()
        return self.cfg
