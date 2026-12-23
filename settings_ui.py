"""Tabbed Settings dialog with full color/layout customization and live preview."""

import json

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox as _QtCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from overlay_core import APP_VERSION, DEFAULT_CONFIG, HOTKEY_MAP, detect_obs_twitch_channel, enable_dark_title_bar
from themes import THEMES, safe_float, safe_hex, safe_int


class ToggleSwitch(_QtCheckBox):
    """Crisp vector-drawn pill toggle switch with sliding white knob."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w, h = 36, 20
        y = (self.height() - h) // 2
        track_rect = QRectF(0, y, w, h)

        if self.isChecked():
            p.setBrush(QColor("#2563eb"))
            p.setPen(QPen(QColor("#60a5fa"), 1))
        else:
            p.setBrush(QColor("#232a3b"))
            p.setPen(QPen(QColor("#364159"), 1))
        p.drawRoundedRect(track_rect, h / 2, h / 2)

        knob_d = 14
        knob_x = (w - knob_d - 3) if self.isChecked() else 3
        knob_y = y + (h - knob_d) / 2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(knob_x, knob_y, knob_d, knob_d))

        p.setPen(QColor("#dbe3ee"))
        text_rect = QRectF(w + 10, 0, self.width() - w - 10, self.height())
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, self.text())
        p.end()


QCheckBox = ToggleSwitch


class ColorButton(QPushButton):
    """Clickable swatch button that opens a QColorDialog."""

    def __init__(self, hex_color: str, on_change=None):
        super().__init__()
        self._color = safe_hex(hex_color, "#0c0e12")
        self._on_change = on_change
        self.setFixedSize(64, 24)
        self.setCursor(Qt.PointingHandCursor)
        self._update_style()
        self.clicked.connect(self._pick)

    def color(self) -> str:
        return self._color

    def set_color(self, hex_color: str):
        # Config values come from user-editable JSON; never let a bad value
        # reach .upper()/the stylesheet and crash a Qt slot.
        self._color = safe_hex(hex_color, "#0c0e12")
        self._update_style()

    def _update_style(self):
        self.setText(self._color.upper())
        self.setStyleSheet(
            f"background-color: {self._color}; color: #ffffff; "
            "border: 1px solid #4b5563; border-radius: 4px; font-size: 10px; font-weight: bold;"
        )

    def _pick(self):
        chosen = QColorDialog.getColor(QColor(self._color), self, "Escolher Cor")
        if chosen.isValid():
            self._color = chosen.name()
            self._update_style()
            if self._on_change:
                self._on_change()


class SettingsDialog(QDialog):
    """Modern dark tabbed settings dialog with real-time live preview."""

    def __init__(self, parent, cfg: dict, preview_callback=None, login_callback=None, update_callback=None):
        super().__init__(parent)
        self.setWindowTitle(f"OBS Ghost Chat v{APP_VERSION} — Configurações")
        self.setMinimumSize(780, 560)
        self.resize(840, 620)
        enable_dark_title_bar(int(self.winId()))
        self.original_cfg = dict(cfg)
        self.cfg = dict(cfg)
        self.preview_callback = preview_callback
        self.login_callback = login_callback
        self.update_callback = update_callback
        self._loading = True

        self.setStyleSheet("""
            QDialog {
                background: #0b0d13;
                color: #e6edf3;
                font-family: 'Segoe UI', 'Inter', sans-serif;
                font-size: 12.5px;
            }
            QFrame#sidebar {
                background: #0f121b;
                border-right: 1px solid #1e2433;
            }
            QLabel#brandTitle {
                color: #f8fafc;
                font-size: 15px;
                font-weight: 800;
                letter-spacing: 0.3px;
            }
            QLabel#brandVer {
                color: #60a5fa;
                background: rgba(59, 130, 246, 0.14);
                border: 1px solid rgba(59, 130, 246, 0.32);
                border-radius: 9px;
                padding: 2px 8px;
                font-size: 10px;
                font-weight: 700;
            }
            QLabel#pageTitle {
                color: #f8fafc;
                font-size: 17px;
                font-weight: 700;
            }
            QLabel#pageSub {
                color: #8b949e;
                font-size: 12px;
            }
            QListWidget#navList {
                background: transparent;
                border: none;
                outline: none;
                padding: 4px 10px;
            }
            QListWidget#navList::item {
                color: #94a3b8;
                padding: 10px 14px;
                margin: 3px 0px;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 600;
            }
            QListWidget#navList::item:hover {
                background: rgba(255, 255, 255, 0.05);
                color: #e2e8f0;
            }
            QListWidget#navList::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #3b82f6);
                color: #ffffff;
            }
            QScrollArea {
                background: transparent;
                border: none;
            }
            QWidget#scrollPage {
                background: transparent;
            }
            QGroupBox {
                background: #131722;
                border: 1px solid #1f2636;
                border-radius: 10px;
                margin-top: 22px;
                padding: 14px 14px 12px 14px;
                font-size: 12px;
                font-weight: 700;
                color: #93c5fd;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 6px;
                top: 2px;
                padding: 0 4px;
            }
            QLineEdit, QComboBox, QSpinBox {
                background: #0b0e16;
                color: #f1f5f9;
                border: 1px solid #262f42;
                border-radius: 7px;
                padding: 6px 10px;
                min-height: 18px;
            }
            QLineEdit:hover, QComboBox:hover, QSpinBox:hover {
                border: 1px solid #3b4761;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 1px solid #3b82f6;
                background: #0d1220;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background: #131722;
                color: #e6edf3;
                border: 1px solid #262f42;
                selection-background-color: #2563eb;
                outline: none;
            }
            QPushButton {
                background: #1c2231;
                color: #e2e8f0;
                border: 1px solid #2a3347;
                border-radius: 7px;
                padding: 7px 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #252d40;
                border-color: #3b4761;
            }
            QPushButton:pressed {
                background: #171c29;
            }
            QPushButton#primary {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #3b82f6);
                color: #ffffff;
                border: none;
                padding: 8px 18px;
                font-weight: 700;
            }
            QPushButton#primary:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b82f6, stop:1 #60a5fa);
            }
            QPushButton#ghost {
                background: transparent;
                color: #94a3b8;
                border: 1px solid transparent;
                padding: 6px 10px;
            }
            QPushButton#ghost:hover {
                background: rgba(255, 255, 255, 0.05);
                color: #e2e8f0;
            }
            QCheckBox {
                spacing: 10px;
                color: #dbe3ee;
                padding: 3px 0px;
            }
            QCheckBox::indicator {
                width: 34px;
                height: 18px;
                border-radius: 9px;
                background: #232a3b;
                border: 1px solid #323c54;
            }
            QCheckBox::indicator:hover {
                border-color: #4b5a7a;
            }
            QCheckBox::indicator:checked {
                background: #2563eb;
                border: 1px solid #60a5fa;
            }
            QSlider::groove:horizontal {
                height: 5px;
                background: #22293a;
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #60a5fa);
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 2px solid #3b82f6;
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 8px;
            }
            QSlider::handle:horizontal:hover {
                background: #e0f2fe;
                border-color: #60a5fa;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 7px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #2a3347;
                border-radius: 3px;
                min-height: 28px;
            }
            QScrollBar::handle:vertical:hover {
                background: #3d4a66;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QFrame#footerBar {
                background: #0f121b;
                border-top: 1px solid #1e2433;
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        # Left Navigation Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        sb_lay = QVBoxLayout(sidebar)
        sb_lay.setContentsMargins(0, 18, 0, 14)
        sb_lay.setSpacing(10)

        brand_box = QVBoxLayout()
        brand_box.setContentsMargins(18, 0, 18, 8)
        brand_box.setSpacing(6)
        brand_lbl = QLabel("OBS Ghost Chat")
        brand_lbl.setObjectName("brandTitle")
        ver_row = QHBoxLayout()
        ver_pill = QLabel(f"v{APP_VERSION}")
        ver_pill.setObjectName("brandVer")
        ver_row.addWidget(ver_pill)
        ver_row.addStretch()
        brand_box.addWidget(brand_lbl)
        brand_box.addLayout(ver_row)
        sb_lay.addLayout(brand_box)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("navList")
        self.nav_list.setCursor(Qt.PointingHandCursor)
        nav_pages = [
            ("📡  Canal & Collab", "Canal & Fontes", "Configure Twitch, YouTube, Kick ou Chat Duplo"),
            ("🎨  Aparência & Cores", "Aparência & Cores", "Temas, cores, bordas e prévia em tempo real"),
            ("💬  Chat & Alertas", "Chat & Leitura", "Filtros de bots, comandos, sons e auto-fade"),
            ("⚙️  Posição & Sistema", "Posição & Sistema", "Atalhos globais, perfis por jogo e atualizações"),
        ]
        for label, _, _ in nav_pages:
            self.nav_list.addItem(QListWidgetItem(label))
        sb_lay.addWidget(self.nav_list, 1)

        hint_lbl = QLabel("Prévia ao vivo ativa")
        hint_lbl.setStyleSheet("color: #3fb950; font-size: 11px; font-weight: 600; padding: 0 18px;")
        sb_lay.addWidget(hint_lbl)
        body.addWidget(sidebar)

        # Right Stacked Content Area
        right_wrap = QWidget()
        right_lay = QVBoxLayout(right_wrap)
        right_lay.setContentsMargins(22, 18, 22, 12)
        right_lay.setSpacing(10)

        self.page_title = QLabel(nav_pages[0][1])
        self.page_title.setObjectName("pageTitle")
        self.page_sub = QLabel(nav_pages[0][2])
        self.page_sub.setObjectName("pageSub")
        right_lay.addWidget(self.page_title)
        right_lay.addWidget(self.page_sub)

        self.stack = QStackedWidget()
        for builder in (
            self._build_chat_tab,
            self._build_look_tab,
            self._build_behavior_tab,
            self._build_controls_tab,
        ):
            page = builder()
            page.setObjectName("scrollPage")
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        right_lay.addWidget(self.stack, 1)
        body.addWidget(right_wrap, 1)
        outer.addLayout(body, 1)

        def _on_nav_change(idx: int):
            if 0 <= idx < len(nav_pages):
                self.stack.setCurrentIndex(idx)
                self.page_title.setText(nav_pages[idx][1])
                self.page_sub.setText(nav_pages[idx][2])

        self.nav_list.currentRowChanged.connect(_on_nav_change)
        self.nav_list.setCurrentRow(0)

        # Bottom Action Footer
        footer = QFrame()
        footer.setObjectName("footerBar")
        btn_row = QHBoxLayout(footer)
        btn_row.setContentsMargins(18, 12, 18, 12)
        btn_row.setSpacing(8)
        btn_reset = QPushButton("Restaurar Padrão")
        btn_reset.setObjectName("ghost")
        btn_reset.clicked.connect(self._reset_defaults)
        btn_import = QPushButton("Importar")
        btn_import.setObjectName("ghost")
        btn_import.clicked.connect(self._import_profile)
        btn_export = QPushButton("Exportar")
        btn_export.setObjectName("ghost")
        btn_export.clicked.connect(self._export_profile)
        btn_row.addWidget(btn_reset)
        btn_row.addWidget(btn_import)
        btn_row.addWidget(btn_export)
        btn_row.addStretch()

        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Salvar e Aplicar")
        btn_save.setObjectName("primary")
        btn_save.clicked.connect(self.accept)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        outer.addWidget(footer)

        self.rejected.connect(self._restore_original)
        self._load_into_widgets(self.cfg)
        self._loading = False

    def _build_chat_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp = QGroupBox("Fonte do Chat")
        form = QFormLayout(grp)

        self.platform_cb = QComboBox()
        self.platform_cb.addItems(["Twitch", "YouTube", "Kick", "URL Customizada"])
        self.platform_cb.currentTextChanged.connect(self._on_platform_change)
        self.platform_cb.currentTextChanged.connect(lambda _: self._emit_live_preview())
        form.addRow("Plataforma:", self.platform_cb)

        ch_row = QHBoxLayout()
        self.channel_input = QLineEdit()
        self.channel_input.setPlaceholderText("Nome do canal ou ID/link da live")
        self.channel_input.textChanged.connect(self._auto_detect_platform_from_text)
        self.channel_input.textChanged.connect(lambda _: self._emit_live_preview())
        self.btn_detect = QPushButton("Detectar do OBS")
        self.btn_detect.clicked.connect(self._detect_obs)
        self.btn_test_url = QPushButton("Testar URL")
        self.btn_test_url.clicked.connect(self._test_chat_url)
        ch_row.addWidget(self.channel_input)
        ch_row.addWidget(self.btn_detect)
        ch_row.addWidget(self.btn_test_url)
        self.lbl_channel = QLabel("Canal / ID:")
        form.addRow(self.lbl_channel, ch_row)

        self.custom_input = QLineEdit()
        self.custom_input.setPlaceholderText("https://...")
        self.custom_input.textChanged.connect(lambda _: self._emit_live_preview())
        self.lbl_custom = QLabel("URL Completa:")
        form.addRow(self.lbl_custom, self.custom_input)

        self.btn_login = QPushButton("Conectar Conta (Fazer Login para responder no chat)")
        self.btn_login.clicked.connect(lambda: self.login_callback() if self.login_callback else None)
        form.addRow("Sessão:", self.btn_login)

        layout.addWidget(grp)

        grp_dual = QGroupBox("Chat Duplo (Collab / Co-Stream)")
        dual_form = QFormLayout(grp_dual)

        self.dual_enabled_cb = QCheckBox("Ativar segundo chat (juntar 2 canais na mesma tela)")
        self.dual_enabled_cb.stateChanged.connect(lambda _: self._emit_live_preview())
        dual_form.addRow(self.dual_enabled_cb)

        self.dual_layout_cb = QComboBox()
        self.dual_layout_cb.addItem("Empilhado (Em cima / Embaixo)", "vertical")
        self.dual_layout_cb.addItem("Lado a Lado (Esquerda / Direita)", "horizontal")
        self.dual_layout_cb.currentIndexChanged.connect(lambda _: self._emit_live_preview())
        dual_form.addRow("Divisão:", self.dual_layout_cb)

        self.dual_plat_cb = QComboBox()
        self.dual_plat_cb.addItems(["Twitch", "YouTube", "Kick", "URL Customizada"])
        self.dual_plat_cb.currentTextChanged.connect(self._on_dual_platform_change)
        self.dual_plat_cb.currentTextChanged.connect(lambda _: self._emit_live_preview())
        dual_form.addRow("Plataforma 2:", self.dual_plat_cb)

        self.dual_channel_input = QLineEdit()
        self.dual_channel_input.setPlaceholderText("Canal ou ID da live do amigo")
        self.dual_channel_input.textChanged.connect(lambda _: self._emit_live_preview())
        self.lbl_dual_ch = QLabel("Canal / ID 2:")
        dual_form.addRow(self.lbl_dual_ch, self.dual_channel_input)

        self.dual_custom_input = QLineEdit()
        self.dual_custom_input.setPlaceholderText("https://...")
        self.dual_custom_input.textChanged.connect(lambda _: self._emit_live_preview())
        self.lbl_dual_custom = QLabel("URL Completa 2:")
        dual_form.addRow(self.lbl_dual_custom, self.dual_custom_input)

        layout.addWidget(grp_dual)

        info = QLabel(
            "Dica: Você não precisa adicionar nada nas cenas do OBS.\n"
            "O overlay usa uma janela própria invisível para capturas de tela."
        )
        info.setStyleSheet("color: #8b949e; padding: 8px;")
        layout.addWidget(info)
        layout.addStretch()
        return tab

    def _make_slider(self, low: int, high: int, suffix: str = "%"):
        slider = QSlider(Qt.Horizontal)
        slider.setRange(low, high)
        lbl = QLabel(f"{low}{suffix}")
        lbl.setFixedWidth(44)
        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        slider.valueChanged.connect(lambda v: (lbl.setText(f"{v}{suffix}"), self._emit_live_preview()))
        row = QHBoxLayout()
        row.addWidget(slider)
        row.addWidget(lbl)
        return slider, lbl, row

    def _build_look_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp = QGroupBox("Estilo Visual (Preview em Tempo Real)")
        form = QFormLayout(grp)

        self.theme_cb = QComboBox()
        for name, meta in THEMES.items():
            self.theme_cb.addItem(f"{name} — {meta['description']}", name)
        self.theme_cb.currentIndexChanged.connect(self._on_theme_preset_selected)
        form.addRow("Preset de Tema:", self.theme_cb)

        color_row = QHBoxLayout()
        self.bg_color_btn = ColorButton("#0c0e12", self._emit_live_preview)
        self.border_color_btn = ColorButton("#ffffff", self._emit_live_preview)
        self.mention_color_btn = ColorButton("#f59e0b", self._emit_live_preview)
        color_row.addWidget(QLabel("Fundo:"))
        color_row.addWidget(self.bg_color_btn)
        color_row.addWidget(QLabel("Borda:"))
        color_row.addWidget(self.border_color_btn)
        color_row.addWidget(QLabel("@Menção:"))
        color_row.addWidget(self.mention_color_btn)
        color_row.addStretch()
        form.addRow("Cores:", color_row)

        # Advanced color customization
        color_row2 = QHBoxLayout()
        self.text_color_btn = ColorButton("#e6edf3", self._emit_live_preview)
        self.author_color_btn = ColorButton("#58a6ff", self._emit_live_preview)
        color_row2.addWidget(QLabel("Texto:"))
        color_row2.addWidget(self.text_color_btn)
        color_row2.addWidget(QLabel("Autor:"))
        color_row2.addWidget(self.author_color_btn)
        color_row2.addStretch()
        form.addRow("Cores Avançadas:", color_row2)

        self.bg_alpha_slider, _, bga_row = self._make_slider(0, 95, "%")
        form.addRow("Opacidade do Fundo:", bga_row)

        self.border_alpha_slider, _, ba_row = self._make_slider(0, 100, "%")
        form.addRow("Opacidade da Borda:", ba_row)

        self.border_width_slider, _, bw_row = self._make_slider(0, 6, "px")
        form.addRow("Espessura da Borda:", bw_row)

        self.radius_slider, _, rad_row = self._make_slider(0, 32, "px")
        form.addRow("Arredondamento:", rad_row)

        self.opacity_slider, _, op_row = self._make_slider(25, 100, "%")
        form.addRow("Opacidade da Janela:", op_row)

        self.zoom_slider, _, zm_row = self._make_slider(60, 200, "%")
        form.addRow("Tamanho do Texto:", zm_row)

        self.spacing_slider, _, sp_row = self._make_slider(0, 14, "px")
        form.addRow("Espaço entre Mensagens:", sp_row)

        # Font family selector
        self.font_family_cb = QComboBox()
        self.font_family_cb.addItems([
            "'IBM Plex Sans', 'Inter', system-ui, sans-serif",
            "'Inter', system-ui, sans-serif",
            "'JetBrains Mono', 'Fira Code', monospace",
            "'Orbitron', 'Rajdhani', sans-serif",
            "'Nunito', 'Quicksand', sans-serif",
            "'DM Sans', 'Outfit', sans-serif",
            "'Poppins', 'Fredoka One', sans-serif",
            "'Share Tech Mono', 'IBM Plex Mono', monospace",
            "'Comfortaa', 'Nunito', sans-serif",
            "'Roboto', 'Source Sans Pro', sans-serif",
            "'Press Start 2P', 'VT323', monospace",
            "'Merriweather', 'Source Serif Pro', serif",
            "'Cinzel', 'Cormorant Garamond', serif",
            "'Helvetica Neue', 'Arial', sans-serif",
            "'VT323', 'Press Start 2P', 'Courier New', monospace",
        ])
        self.font_family_cb.currentTextChanged.connect(self._emit_live_preview)
        form.addRow("Fonte:", self.font_family_cb)

        # Typography sliders
        self.msg_padding_slider, _, mp_row = self._make_slider(0, 20, "px")
        form.addRow("Padding da Mensagem:", mp_row)

        self.author_weight_cb = QComboBox()
        self.author_weight_cb.addItems(["400", "500", "600", "700", "800", "900"])
        self.author_weight_cb.currentTextChanged.connect(self._emit_live_preview)
        form.addRow("Peso do Autor:", self.author_weight_cb)

        self.timestamp_opacity_slider, _, to_row = self._make_slider(0, 100, "%")
        form.addRow("Opacidade Timestamp:", to_row)

        # Effects checkboxes
        self.scanlines_cb = QCheckBox("Scanlines (estilo CRT/Terminal)")
        self.scanlines_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.scanlines_cb)

        self.glow_cb = QCheckBox("Glow Neon (brilho nas letras)")
        self.glow_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.glow_cb)

        self.theme_fx_cb = QCheckBox("Efeitos Exclusivos do Tema (bordas Kuromi, DbD, Aurora, Valorant)")
        self.theme_fx_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.theme_fx_cb)

        self.msg_anim_cb = QComboBox()
        self.msg_anim_cb.addItem("Slide suave (Padrão)", "slide")
        self.msg_anim_cb.addItem("Pop elástico", "pop")
        self.msg_anim_cb.addItem("Fade cinematográfico", "fade")
        self.msg_anim_cb.addItem("Sem animação", "none")
        self.msg_anim_cb.currentIndexChanged.connect(self._emit_live_preview)
        form.addRow("Animação das Mensagens:", self.msg_anim_cb)

        layout.addWidget(grp)

        grp_wp = QGroupBox("Papel de Parede Personalizado do Chat")
        wp_form = QFormLayout(grp_wp)

        wp_row = QHBoxLayout()
        self.wallpaper_input = QLineEdit()
        self.wallpaper_input.setReadOnly(True)
        self.wallpaper_input.setPlaceholderText("Usando fundo padrão do tema (ou escolha PNG/JPG/GIF)")
        btn_wp_pick = QPushButton("Escolher...")
        btn_wp_pick.clicked.connect(self._pick_wallpaper)
        btn_wp_clear = QPushButton("Limpar")
        btn_wp_clear.clicked.connect(self._clear_wallpaper)
        wp_row.addWidget(self.wallpaper_input, 1)
        wp_row.addWidget(btn_wp_pick)
        wp_row.addWidget(btn_wp_clear)
        wp_form.addRow("Imagem:", wp_row)

        self.wp_opacity_slider, _, wpo_row = self._make_slider(5, 100, "%")
        wp_form.addRow("Opacidade do Papel de Parede:", wpo_row)

        layout.addWidget(grp_wp)
        layout.addStretch()
        return tab

    def _build_behavior_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp_clean = QGroupBox("Limpeza e Legibilidade")
        form = QFormLayout(grp_clean)

        self.hide_chrome_cb = QCheckBox("Ocultar barra de digitação e cabeçalho do chat")
        self.hide_chrome_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_chrome_cb)

        self.hide_badges_cb = QCheckBox("Ocultar insígnias/badges (chat mais limpo)")
        self.hide_badges_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_badges_cb)

        self.hide_ts_cb = QCheckBox("Ocultar horários das mensagens")
        self.hide_ts_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_ts_cb)

        self.shadow_cb = QCheckBox("Sombra forte nas letras (melhora leitura no jogo)")
        self.shadow_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.shadow_cb)

        self.mentions_cb = QCheckBox("Destacar mensagens com @seu_canal")
        self.mentions_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.mentions_cb)

        self.hide_bots_cb = QCheckBox("Ocultar mensagens de bots")
        self.hide_bots_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_bots_cb)

        self.hide_twitch_rewards_cb = QCheckBox("Ocultar destaques/bits/presentes do topo (Twitch)")
        self.hide_twitch_rewards_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_twitch_rewards_cb)

        self.ignored_input = QLineEdit()
        self.ignored_input.setPlaceholderText("nightbot, streamelements, moobot")
        form.addRow("Bots ignorados:", self.ignored_input)

        self.hide_cmds_cb = QCheckBox("Ocultar comandos (!discord, !loja, etc.)")
        self.hide_cmds_cb.stateChanged.connect(self._emit_live_preview)
        form.addRow(self.hide_cmds_cb)

        layout.addWidget(grp_clean)

        grp_sound = QGroupBox("Alertas Sonoros")
        snd_form = QFormLayout(grp_sound)
        self.snd_mention_cb = QCheckBox("Tocar bip suave ao receber @menção")
        snd_form.addRow(self.snd_mention_cb)
        self.snd_msg_cb = QCheckBox("Tocar bip discreto em qualquer nova mensagem")
        snd_form.addRow(self.snd_msg_cb)
        layout.addWidget(grp_sound)

        grp_fade = QGroupBox("Auto-Fade (Ocultar Mensagens Antigas)")
        fade_form = QFormLayout(grp_fade)

        self.auto_fade_cb = QCheckBox("Esmaecer mensagens antigas automaticamente")
        self.auto_fade_cb.stateChanged.connect(self._emit_live_preview)
        fade_form.addRow(self.auto_fade_cb)

        self.fade_sec_slider, _, fs_row = self._make_slider(5, 120, "s")
        fade_form.addRow("Tempo até esmaecer:", fs_row)

        layout.addWidget(grp_fade)
        layout.addStretch()
        return tab

    def _build_controls_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        grp_pos = QGroupBox("Posição e Tamanho Exato")
        pos_v = QVBoxLayout(grp_pos)

        preset_row = QHBoxLayout()
        for label, corner in [
            ("↖ Sup. Esq", "tl"),
            ("↙ Inf. Esq", "bl"),
            ("↗ Sup. Dir", "tr"),
            ("↘ Inf. Dir", "br"),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, c=corner: self._apply_corner(c))
            preset_row.addWidget(btn)
        pos_v.addLayout(preset_row)

        geo_row = QHBoxLayout()
        self.spin_x = QSpinBox()
        self.spin_x.setRange(-4000, 8000)
        self.spin_y = QSpinBox()
        self.spin_y.setRange(-4000, 8000)
        self.spin_w = QSpinBox()
        self.spin_w.setRange(120, 2500)
        self.spin_h = QSpinBox()
        self.spin_h.setRange(80, 2200)
        for sp in (self.spin_x, self.spin_y, self.spin_w, self.spin_h):
            sp.valueChanged.connect(self._on_geo_spin_changed)
        for lbl_txt, sp in [("X:", self.spin_x), ("Y:", self.spin_y), ("L:", self.spin_w), ("A:", self.spin_h)]:
            geo_row.addWidget(QLabel(lbl_txt))
            geo_row.addWidget(sp)
        pos_v.addLayout(geo_row)

        preset_sizes = QHBoxLayout()
        for label, w, h in [("Mini 120×80", 120, 80), ("Compacto 200×140", 200, 140), ("Normal 370×520", 370, 520)]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, w=w, h=h: self._apply_size_preset(w, h))
            preset_sizes.addWidget(btn)
        pos_v.addLayout(preset_sizes)
        layout.addWidget(grp_pos)

        grp_hk = QGroupBox("Atalhos Globais e Sistema")
        form = QFormLayout(grp_hk)

        # Hotkey Lock
        hk_lock_row = QHBoxLayout()
        self.hk_lock_cb = QComboBox()
        self.hk_lock_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_lock_btn = QPushButton("...")
        self.hk_lock_btn.setFixedWidth(30)
        self.hk_lock_btn.setToolTip("Capturar tecla para este atalho")
        self.hk_lock_btn.clicked.connect(lambda: self._set_hotkey(self.hk_lock_cb))
        hk_lock_row.addWidget(self.hk_lock_cb)
        hk_lock_row.addWidget(self.hk_lock_btn)
        form.addRow("Travar / Destravar:", hk_lock_row)

        # Hotkey Hide
        hk_hide_row = QHBoxLayout()
        self.hk_hide_cb = QComboBox()
        self.hk_hide_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_hide_btn = QPushButton("...")
        self.hk_hide_btn.setFixedWidth(30)
        self.hk_hide_btn.setToolTip("Capturar tecla para este atalho")
        self.hk_hide_btn.clicked.connect(lambda: self._set_hotkey(self.hk_hide_cb))
        hk_hide_row.addWidget(self.hk_hide_cb)
        hk_hide_row.addWidget(self.hk_hide_btn)
        form.addRow("Mostrar / Esconder:", hk_hide_row)

        # Hotkey Interact
        hk_interact_row = QHBoxLayout()
        self.hk_interact_cb = QComboBox()
        self.hk_interact_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_interact_btn = QPushButton("...")
        self.hk_interact_btn.setFixedWidth(30)
        self.hk_interact_btn.setToolTip("Capturar tecla para este atalho")
        self.hk_interact_btn.clicked.connect(lambda: self._set_hotkey(self.hk_interact_cb))
        hk_interact_row.addWidget(self.hk_interact_cb)
        hk_interact_row.addWidget(self.hk_interact_btn)
        form.addRow("Modo Interativo:", hk_interact_row)

        # Hotkey Size (F3 by default) — cycles Mini/Compacto/Normal
        hk_size_row = QHBoxLayout()
        self.hk_size_cb = QComboBox()
        self.hk_size_cb.addItems(list(HOTKEY_MAP.keys()))
        self.hk_size_btn = QPushButton("...")
        self.hk_size_btn.setFixedWidth(30)
        self.hk_size_btn.setToolTip("Capturar tecla para este atalho")
        self.hk_size_btn.clicked.connect(lambda: self._set_hotkey(self.hk_size_cb))
        hk_size_row.addWidget(self.hk_size_cb)
        hk_size_row.addWidget(self.hk_size_btn)
        form.addRow("Tamanho da aba:", hk_size_row)

        self.exclude_cb = QCheckBox("Invisível na captura do OBS (WDA_EXCLUDEFROMCAPTURE)")
        form.addRow(self.exclude_cb)

        self.vram_cb = QCheckBox("Economia de VRAM (não disputar GPU com o jogo)")
        form.addRow(self.vram_cb)

        self.osd_cb = QCheckBox("Mostrar aviso rápido na tela ao usar atalhos")
        form.addRow(self.osd_cb)

        self.start_locked_cb = QCheckBox("Já iniciar travado (pronto para jogar)")
        form.addRow(self.start_locked_cb)

        self.auto_start_cb = QCheckBox("Iniciar automaticamente junto com o Windows")
        form.addRow(self.auto_start_cb)

        layout.addWidget(grp_hk)

        grp_prof = QGroupBox("Perfis Rápidos por Jogo")
        prof_row = QHBoxLayout(grp_prof)
        self.profile_cb = QComboBox()
        self.btn_save_prof = QPushButton("Salvar Atual como...")
        self.btn_save_prof.clicked.connect(self._save_named_profile)
        self.btn_load_prof = QPushButton("Carregar")
        self.btn_load_prof.clicked.connect(self._load_named_profile)
        self.btn_del_prof = QPushButton("Excluir")
        self.btn_del_prof.clicked.connect(self._delete_named_profile)
        prof_row.addWidget(self.profile_cb, 1)
        prof_row.addWidget(self.btn_load_prof)
        prof_row.addWidget(self.btn_save_prof)
        prof_row.addWidget(self.btn_del_prof)
        layout.addWidget(grp_prof)

        grp_update = QGroupBox("Atualizações")
        upd_layout = QVBoxLayout(grp_update)
        self.lbl_version = QLabel(f"Versão atual: v{APP_VERSION}")
        self.lbl_version.setStyleSheet("color: #8b949e; font-size: 11px;")
        upd_layout.addWidget(self.lbl_version)
        upd_row = QHBoxLayout()
        self.btn_update = QPushButton("Verificar atualizações...")
        self.btn_update.setToolTip("Confere no GitHub se existe uma versão mais nova")
        self.btn_update.clicked.connect(lambda: self.update_callback() if self.update_callback else None)
        self.auto_update_cb = QCheckBox("Verificar atualizações automaticamente ao abrir")
        upd_row.addWidget(self.btn_update)
        upd_row.addStretch()
        upd_layout.addLayout(upd_row)
        upd_layout.addWidget(self.auto_update_cb)
        layout.addWidget(grp_update)

        layout.addStretch()
        return tab

    def _load_into_widgets(self, c: dict):
        self._loading = True
        self.platform_cb.setCurrentText(str(c.get("platform", "Twitch")))
        self.channel_input.setText(str(c.get("channel", "")))
        self.custom_input.setText(str(c.get("custom_url", "")))
        self._on_platform_change(self.platform_cb.currentText())

        self.dual_enabled_cb.setChecked(bool(c.get("dual_enabled", False)))
        dl_idx = self.dual_layout_cb.findData(c.get("dual_layout", "vertical"))
        if dl_idx >= 0:
            self.dual_layout_cb.setCurrentIndex(dl_idx)
        self.dual_plat_cb.setCurrentText(str(c.get("dual_platform", "Twitch")))
        self.dual_channel_input.setText(str(c.get("dual_channel", "")))
        self.dual_custom_input.setText(str(c.get("dual_custom_url", "")))
        self._on_dual_platform_change(self.dual_plat_cb.currentText())

        idx = self.theme_cb.findData(c.get("theme", "Ghost Glass"))
        if idx >= 0:
            self.theme_cb.setCurrentIndex(idx)

        self.bg_color_btn.set_color(c.get("bg_color", "#0c0e12"))
        self.border_color_btn.set_color(c.get("border_color", "#ffffff"))
        self.mention_color_btn.set_color(c.get("mention_color", "#f59e0b"))
        self.text_color_btn.set_color(c.get("text_color", "#e6edf3"))
        self.author_color_btn.set_color(c.get("author_color", "#58a6ff"))

        # Config is user-editable JSON: coerce every numeric value so a stray
        # string/null cannot crash this Qt slot with ValueError/TypeError.
        self.bg_alpha_slider.setValue(safe_int(c.get("bg_alpha", 45), 45))
        self.border_alpha_slider.setValue(safe_int(c.get("border_alpha", 12), 12))
        self.border_width_slider.setValue(safe_int(c.get("border_width", 1), 1))
        self.radius_slider.setValue(safe_int(c.get("border_radius", 10), 10))
        self.opacity_slider.setValue(int(safe_float(c.get("opacity", 0.95), 0.95) * 100))
        self.zoom_slider.setValue(int(safe_float(c.get("zoom", 1.0), 1.0) * 100))
        self.spacing_slider.setValue(safe_int(c.get("line_spacing", 4), 4))

        # Font family
        font_family = str(c.get("font_family", "'IBM Plex Sans', 'Inter', system-ui, sans-serif"))
        ff_idx = self.font_family_cb.findText(font_family)
        if ff_idx >= 0:
            self.font_family_cb.setCurrentIndex(ff_idx)

        # Typography
        self.msg_padding_slider.setValue(safe_int(c.get("msg_padding", 6), 6))
        author_weight = str(c.get("author_weight", "600"))
        aw_idx = self.author_weight_cb.findText(author_weight)
        if aw_idx >= 0:
            self.author_weight_cb.setCurrentIndex(aw_idx)
        self.timestamp_opacity_slider.setValue(int(safe_float(c.get("timestamp_opacity", 0.6), 0.6) * 100))

        # Effects
        self.scanlines_cb.setChecked(c.get("scanlines", False))
        self.glow_cb.setChecked(c.get("glow", False))
        self.theme_fx_cb.setChecked(c.get("theme_fx", True))
        anim_idx = self.msg_anim_cb.findData(c.get("msg_animation", "slide"))
        if anim_idx >= 0:
            self.msg_anim_cb.setCurrentIndex(anim_idx)
        self.wallpaper_input.setText(c.get("wallpaper_path", ""))
        self.wp_opacity_slider.setValue(int(c.get("wallpaper_opacity", 35)))

        self.hide_chrome_cb.setChecked(c.get("hide_chrome", True))
        self.hide_badges_cb.setChecked(c.get("hide_badges", False))
        self.hide_ts_cb.setChecked(c.get("hide_timestamps", False))
        self.shadow_cb.setChecked(c.get("text_shadow", True))
        self.mentions_cb.setChecked(c.get("highlight_mentions", True))
        self.hide_bots_cb.setChecked(c.get("hide_bots", False))
        if hasattr(self, 'hide_twitch_rewards_cb'):
            self.hide_twitch_rewards_cb.setChecked(c.get("hide_twitch_rewards", False))
        self.ignored_input.setText(str(c.get("ignored_users", "nightbot, streamelements, streamlabs, moobot, fossabot")))
        self.hide_cmds_cb.setChecked(bool(c.get("hide_commands", False)))
        self.snd_mention_cb.setChecked(bool(c.get("sound_on_mention", True)))
        self.snd_msg_cb.setChecked(bool(c.get("sound_on_message", False)))
        self.auto_fade_cb.setChecked(bool(c.get("auto_fade", False)))
        self.fade_sec_slider.setValue(safe_int(c.get("fade_seconds", 25), 25))

        parent = self.parent()
        self.spin_x.setValue(parent.x() if parent else safe_int(c.get("x", 24), 24))
        self.spin_y.setValue(parent.y() if parent else safe_int(c.get("y", 120), 120))
        self.spin_w.setValue(parent.width() if parent else safe_int(c.get("width", 370), 370))
        self.spin_h.setValue(parent.height() if parent else safe_int(c.get("height", 520), 520))

        self.hk_lock_cb.setCurrentText(str(c.get("hotkey_lock", "F8")))
        self.hk_hide_cb.setCurrentText(str(c.get("hotkey_hide", "F9")))
        self.hk_interact_cb.setCurrentText(str(c.get("hotkey_interact", "F10")))
        self.hk_size_cb.setCurrentText(str(c.get("hotkey_size", "F3")))
        self.exclude_cb.setChecked(c.get("exclude_from_capture", True))
        self.vram_cb.setChecked(c.get("save_vram", True))
        self.osd_cb.setChecked(c.get("show_osd", True))
        self.start_locked_cb.setChecked(c.get("start_locked", False))
        self.auto_start_cb.setChecked(c.get("auto_start", False))
        if hasattr(self, 'auto_update_cb'):
            self.auto_update_cb.setChecked(c.get("auto_check_updates", True))
        self._refresh_profile_combo()
        self._loading = False

    def _on_theme_preset_selected(self):
        if self._loading:
            return
        theme_name = self.theme_cb.currentData()
        meta = THEMES.get(theme_name)
        if not meta:
            return
        self._loading = True
        self.bg_color_btn.set_color(meta["bg_color"])
        self.bg_alpha_slider.setValue(meta["bg_alpha"])
        self.border_color_btn.set_color(meta["border_color"])
        self.border_alpha_slider.setValue(meta["border_alpha"])
        self.border_width_slider.setValue(meta["border_width"])
        self.radius_slider.setValue(meta["border_radius"])
        self.spacing_slider.setValue(meta["line_spacing"])
        # New theme fields
        self.mention_color_btn.set_color(meta.get("mention_color", "#f59e0b"))
        self.text_color_btn.set_color(meta.get("text_color", "#e6edf3"))
        self.author_color_btn.set_color(meta.get("author_color", "#58a6ff"))
        font_family = meta.get("font_family", "'IBM Plex Sans', 'Inter', system-ui, sans-serif")
        ff_idx = self.font_family_cb.findText(font_family)
        if ff_idx >= 0:
            self.font_family_cb.setCurrentIndex(ff_idx)
        self.msg_padding_slider.setValue(meta.get("msg_padding", 6))
        author_weight = str(meta.get("author_weight", "600"))
        aw_idx = self.author_weight_cb.findText(author_weight)
        if aw_idx >= 0:
            self.author_weight_cb.setCurrentIndex(aw_idx)
        self.timestamp_opacity_slider.setValue(int(meta.get("timestamp_opacity", 0.6) * 100))
        self.scanlines_cb.setChecked(meta.get("scanlines", False))
        self.glow_cb.setChecked(meta.get("glow", False))
        self._loading = False
        self._emit_live_preview()

    def _on_platform_change(self, plat: str):
        is_custom = plat == "URL Customizada"
        self.lbl_channel.setVisible(not is_custom)
        self.channel_input.setVisible(not is_custom)
        self.btn_detect.setVisible(plat == "Twitch")
        self.lbl_custom.setVisible(is_custom)
        self.custom_input.setVisible(is_custom)

    def _auto_detect_platform_from_text(self, text: str):
        """Auto-detect platform when a URL is pasted into the channel field."""
        # Loading a config/profile also changes this text: never override the
        # stored platform/custom_url in that case.
        if self._loading:
            return
        t = (text or "").strip().lower()
        if not t:
            return
        # Only auto-switch when it clearly looks like a URL
        if "twitch.tv" in t:
            self.platform_cb.setCurrentText("Twitch")
        elif "youtube.com" in t or "youtu.be" in t:
            self.platform_cb.setCurrentText("YouTube")
        elif "kick.com" in t:
            self.platform_cb.setCurrentText("Kick")
        elif t.startswith("http://") or t.startswith("https://"):
            # Unknown URL - suggest custom
            self.platform_cb.setCurrentText("URL Customizada")
            if not self.custom_input.text().strip():
                self.custom_input.setText(text.strip())

    def _test_chat_url(self):
        """Validate/build the chat URL and show a clear result."""
        from overlay_core import build_chat_url, normalize_custom_url
        cfg = self.get_config()
        plat = cfg.get("platform", "Twitch")
        url = build_chat_url(cfg)
        if not url or not url.startswith(("http://", "https://")):
            QMessageBox.warning(self, "URL inválida", "A URL gerada está vazia ou inválida. Verifique o canal/ID/URL.")
            return
        # Basic platform-specific validation
        ch = (cfg.get("channel") or "").strip()
        custom = (cfg.get("custom_url") or "").strip()
        if plat == "Twitch" and not ch:
            QMessageBox.warning(self, "Canal ausente", "Informe o nome do canal da Twitch.")
            return
        if plat == "YouTube" and not ch:
            QMessageBox.warning(self, "ID/link ausente", "Informe o ID ou link da live do YouTube.")
            return
        if plat == "Kick" and not ch:
            QMessageBox.warning(self, "Canal ausente", "Informe o nome do canal da Kick.")
            return
        if plat == "URL Customizada":
            if not custom:
                QMessageBox.warning(self, "URL ausente", "Informe a URL completa do chat.")
                return
            normalized = normalize_custom_url(custom)
            if not normalized:
                QMessageBox.warning(self, "URL não permitida", "Use apenas URLs http(s) válidas. Esquemas como file:/javascript:/data: são bloqueados.")
                return
            if normalized.lower().startswith("http://"):
                QMessageBox.warning(self, "URL insegura", "Prefira HTTPS. URLs http:// podem expor dados em redes inseguras.\n\nURL: " + normalized)
                return
            QMessageBox.information(self, "URL validada", f"Plataforma: {plat}\nURL segura detectada:\n{normalized}")
            return
        QMessageBox.information(self, "URL validada", f"Plataforma: {plat}\nURL gerada:\n{url}")


    def _on_dual_platform_change(self, plat: str):
        is_custom = plat == "URL Customizada"
        self.lbl_dual_ch.setVisible(not is_custom)
        self.dual_channel_input.setVisible(not is_custom)
        self.lbl_dual_custom.setVisible(is_custom)
        self.dual_custom_input.setVisible(is_custom)

    def _pick_wallpaper(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Escolher Papel de Parede do Chat",
            "",
            "Imagens (*.png *.jpg *.jpeg *.webp *.gif)",
        )
        if path:
            self.wallpaper_input.setText(path)
            self._emit_live_preview()

    def _clear_wallpaper(self):
        self.wallpaper_input.clear()
        self._emit_live_preview()

    def _detect_obs(self):
        ch = detect_obs_twitch_channel()
        if ch:
            self.channel_input.setText(ch)

    def _on_geo_spin_changed(self):
        if self._loading or not self.parent():
            return
        self.parent().setGeometry(
            self.spin_x.value(),
            self.spin_y.value(),
            self.spin_w.value(),
            self.spin_h.value(),
        )

    def _apply_size_preset(self, width: int, height: int):
        parent = self.parent()
        if not parent:
            return
        geo = parent.geometry()
        parent.setGeometry(geo.x(), geo.y(), int(width), int(height))
        for spin, value in ((self.spin_w, width), (self.spin_h, height)):
            blocked = spin.blockSignals(True)
            spin.setValue(int(value))
            spin.blockSignals(blocked)
        updater = getattr(parent, "_update_compact_mode", None)
        if updater:
            updater()

    def _emit_live_preview(self):
        if not self._loading and self.preview_callback:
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
        self._loading = True
        self.spin_x.setValue(x)
        self.spin_y.setValue(y)
        self._loading = False
        parent.move(x, y)

    def _reset_defaults(self):
        reset_cfg = dict(DEFAULT_CONFIG)
        reset_cfg["saved_profiles"] = dict(DEFAULT_CONFIG.get("saved_profiles", {}))
        reset_cfg["channel"] = self.channel_input.text().strip() or DEFAULT_CONFIG["channel"]
        self._load_into_widgets(reset_cfg)
        # _load_into_widgets reads geometry from parent, so reset geometry
        # explicitly afterwards to actually restore the defaults.
        self._loading = True
        self.spin_x.setValue(safe_int(DEFAULT_CONFIG.get("x", 24), 24))
        self.spin_y.setValue(safe_int(DEFAULT_CONFIG.get("y", 120), 120))
        self.spin_w.setValue(safe_int(DEFAULT_CONFIG.get("width", 370), 370))
        self.spin_h.setValue(safe_int(DEFAULT_CONFIG.get("height", 520), 520))
        self._loading = False
        if self.parent():
            self.parent().setGeometry(
                safe_int(DEFAULT_CONFIG.get("x", 24), 24),
                safe_int(DEFAULT_CONFIG.get("y", 120), 120),
                safe_int(DEFAULT_CONFIG.get("width", 370), 370),
                safe_int(DEFAULT_CONFIG.get("height", 520), 520),
            )
        self._emit_live_preview()

    def _export_profile(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Configurações", "obs-ghost-chat-profile.json", "JSON (*.json)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.get_config(), f, indent=2, ensure_ascii=False)
        except OSError as exc:
            QMessageBox.warning(self, "Erro", f"Não foi possível exportar:\n{exc}")

    def _import_profile(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Importar Configurações", "", "JSON (*.json)"
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("A raiz do arquivo deve ser um objeto JSON.")
            merged = {**DEFAULT_CONFIG, **data}
            self._load_into_widgets(merged)
            self._emit_live_preview()
        except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
            QMessageBox.warning(self, "Erro", f"Arquivo inválido:\n{exc}")

    def _refresh_profile_combo(self):
        self.profile_cb.clear()
        profiles = self.cfg.get("saved_profiles", {})
        if profiles:
            self.profile_cb.addItems(sorted(profiles.keys()))

    def _save_named_profile(self):
        name, ok = QInputDialog.getText(self, "Salvar Perfil", "Nome do perfil (ex: Valorant, Just Chatting):")
        if not ok or not name.strip():
            return
        name = name.strip()
        snap = dict(self.get_config())
        snap.pop("saved_profiles", None)
        profiles = dict(self.cfg.get("saved_profiles", {}))
        profiles[name] = snap
        self.cfg["saved_profiles"] = profiles
        self._refresh_profile_combo()
        self.profile_cb.setCurrentText(name)

    def _load_named_profile(self):
        name = self.profile_cb.currentText()
        profiles = self.cfg.get("saved_profiles", {})
        if not name or name not in profiles:
            return
        saved_profiles = dict(profiles)
        profile_cfg = profiles[name]
        if not isinstance(profile_cfg, dict):
            QMessageBox.warning(self, "Erro", "Perfil inválido.")
            return
        merged = {**DEFAULT_CONFIG, **profile_cfg, "saved_profiles": saved_profiles}
        self.cfg = merged
        # Move the parent first: _load_into_widgets reads x/y/w/h from it when
        # a parent exists, so this keeps the spin boxes in sync with the window.
        if self.parent():
            x = safe_int(merged.get("x", 24), 24)
            y = safe_int(merged.get("y", 120), 120)
            w = safe_int(merged.get("width", 370), 370)
            h = safe_int(merged.get("height", 520), 520)
            self.parent().setGeometry(x, y, w, h)
        self._load_into_widgets(merged)
        self._emit_live_preview()

    def _delete_named_profile(self):
        name = self.profile_cb.currentText()
        profiles = dict(self.cfg.get("saved_profiles", {}))
        if name in profiles:
            del profiles[name]
            self.cfg["saved_profiles"] = profiles
            self._refresh_profile_combo()

    def _restore_original(self):
        if self.parent():
            self.parent().setGeometry(
                self.original_cfg.get("x", 24),
                self.original_cfg.get("y", 120),
                self.original_cfg.get("width", 370),
                self.original_cfg.get("height", 520),
            )
        if self.preview_callback:
            self.preview_callback(self.original_cfg)

    def get_config(self) -> dict:
        self.cfg["platform"] = self.platform_cb.currentText()
        self.cfg["channel"] = self.channel_input.text().strip()
        self.cfg["custom_url"] = self.custom_input.text().strip()
        self.cfg["dual_enabled"] = self.dual_enabled_cb.isChecked()
        self.cfg["dual_layout"] = self.dual_layout_cb.currentData()
        self.cfg["dual_platform"] = self.dual_plat_cb.currentText()
        self.cfg["dual_channel"] = self.dual_channel_input.text().strip()
        self.cfg["dual_custom_url"] = self.dual_custom_input.text().strip()
        self.cfg["theme"] = self.theme_cb.currentData()
        self.cfg["bg_color"] = self.bg_color_btn.color()
        self.cfg["bg_alpha"] = self.bg_alpha_slider.value()
        self.cfg["border_color"] = self.border_color_btn.color()
        self.cfg["border_alpha"] = self.border_alpha_slider.value()
        self.cfg["border_width"] = self.border_width_slider.value()
        self.cfg["border_radius"] = self.radius_slider.value()
        self.cfg["mention_color"] = self.mention_color_btn.color()
        self.cfg["opacity"] = self.opacity_slider.value() / 100.0
        self.cfg["zoom"] = self.zoom_slider.value() / 100.0
        self.cfg["line_spacing"] = self.spacing_slider.value()
        # New customization fields
        self.cfg["text_color"] = self.text_color_btn.color()
        self.cfg["author_color"] = self.author_color_btn.color()
        self.cfg["font_family"] = self.font_family_cb.currentText()
        self.cfg["msg_padding"] = self.msg_padding_slider.value()
        self.cfg["author_weight"] = self.author_weight_cb.currentText()
        self.cfg["timestamp_opacity"] = self.timestamp_opacity_slider.value() / 100.0
        self.cfg["scanlines"] = self.scanlines_cb.isChecked()
        self.cfg["glow"] = self.glow_cb.isChecked()
        self.cfg["theme_fx"] = self.theme_fx_cb.isChecked()
        self.cfg["msg_animation"] = self.msg_anim_cb.currentData() or "slide"
        self.cfg["wallpaper_path"] = self.wallpaper_input.text().strip()
        self.cfg["wallpaper_opacity"] = self.wp_opacity_slider.value()
        self.cfg["hide_chrome"] = self.hide_chrome_cb.isChecked()
        self.cfg["hide_badges"] = self.hide_badges_cb.isChecked()
        self.cfg["hide_timestamps"] = self.hide_ts_cb.isChecked()
        self.cfg["text_shadow"] = self.shadow_cb.isChecked()
        self.cfg["highlight_mentions"] = self.mentions_cb.isChecked()
        self.cfg["hide_bots"] = self.hide_bots_cb.isChecked()
        if hasattr(self, 'hide_twitch_rewards_cb'):
            self.cfg["hide_twitch_rewards"] = self.hide_twitch_rewards_cb.isChecked()
        self.cfg["ignored_users"] = self.ignored_input.text().strip()
        self.cfg["hide_commands"] = self.hide_cmds_cb.isChecked()
        self.cfg["sound_on_mention"] = self.snd_mention_cb.isChecked()
        self.cfg["sound_on_message"] = self.snd_msg_cb.isChecked()
        self.cfg["auto_fade"] = self.auto_fade_cb.isChecked()
        self.cfg["fade_seconds"] = self.fade_sec_slider.value()
        self.cfg["x"] = self.spin_x.value()
        self.cfg["y"] = self.spin_y.value()
        self.cfg["width"] = self.spin_w.value()
        self.cfg["height"] = self.spin_h.value()
        self.cfg["hotkey_lock"] = self.hk_lock_cb.currentText()
        self.cfg["hotkey_hide"] = self.hk_hide_cb.currentText()
        self.cfg["hotkey_interact"] = self.hk_interact_cb.currentText()
        self.cfg["hotkey_size"] = self.hk_size_cb.currentText()
        self.cfg["exclude_from_capture"] = self.exclude_cb.isChecked()
        self.cfg["save_vram"] = self.vram_cb.isChecked()
        self.cfg["show_osd"] = self.osd_cb.isChecked()
        self.cfg["start_locked"] = self.start_locked_cb.isChecked()
        self.cfg["auto_start"] = self.auto_start_cb.isChecked()
        if hasattr(self, 'auto_update_cb'):
            self.cfg["auto_check_updates"] = self.auto_update_cb.isChecked()
        return self.cfg


    def _set_hotkey(self, combo_box: QComboBox) -> None:
        """Capture the next supported key press and assign it to the combo box."""
        from PySide6.QtWidgets import QMessageBox
        supported = list(HOTKEY_MAP.keys())
        msg = QMessageBox(self)
        msg.setWindowTitle("Definir atalho")
        msg.setText("Pressione uma das teclas suportadas:\n" + ", ".join(supported))
        msg.setInformativeText("Clique em Cancelar para manter o atalho atual.")
        msg.setStandardButtons(QMessageBox.Cancel)
        msg.setEscapeButton(QMessageBox.Cancel)
        # Store target and install event filter on dialog
        self._hotkey_capture_target = combo_box
        msg.installEventFilter(self)
        msg.exec()
        self._hotkey_capture_target = None

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        from PySide6.QtWidgets import QMessageBox
        target = getattr(self, "_hotkey_capture_target", None)
        if target is not None and event.type() == QEvent.KeyPress:
            key = event.key()
            key_map = {
                Qt.Key_F6: "F6",
                Qt.Key_F7: "F7",
                Qt.Key_F8: "F8",
                Qt.Key_F9: "F9",
                Qt.Key_F10: "F10",
                Qt.Key_F11: "F11",
                Qt.Key_Insert: "Insert",
                Qt.Key_Home: "Home",
                Qt.Key_PageUp: "PageUp",
                Qt.Key_PageDown: "PageDown",
            }
            name = key_map.get(key)
            if name:
                # Prevent duplicate assignment across the 3 hotkeys
                others = {self.hk_lock_cb, self.hk_hide_cb, self.hk_interact_cb} - {target}
                if any(cb.currentText() == name for cb in others):
                    QMessageBox.warning(self, "Atalho em uso", f"A tecla {name} já está sendo usada por outro atalho.")
                else:
                    target.setCurrentText(name)
                    # close the message box
                    obj.accept()
                return True
        return super().eventFilter(obj, event)
