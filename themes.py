"""Built-in visual themes, custom color/border/spacing CSS, mention highlight, and auto-fade."""

import json
import math
import re

from overlay_core import DEFAULT_CONFIG
from theme_fx import (
    encode_wallpaper_data_uri,
    get_builtin_wallpaper_uri,
    get_exclusive_theme_fx,
    get_message_animation_css,
)

_HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?")


def safe_hex(value, default: str = "#0c0e12") -> str:
    """Return a valid #RGB/#RRGGBB string, or the fallback for bad input."""
    if isinstance(value, str):
        candidate = value.strip()
        if _HEX_COLOR_RE.fullmatch(candidate):
            return candidate
    return default


def safe_float(value, default: float) -> float:
    """Coerce a config value to a finite float without ever raising."""
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    return result if math.isfinite(result) else float(default)


def safe_int(value, default: int) -> int:
    """Coerce a config value to an int without ever raising."""
    try:
        return int(safe_float(value, default))
    except (TypeError, ValueError, OverflowError):
        return int(default)


def safe_font_weight(value, default: str = "500") -> str:
    """Keep font-weight a plain CSS numeric weight (100-900)."""
    weight = safe_int(value, int(default) if str(default).isdigit() else 500)
    return str(max(100, min(900, weight // 100 * 100)))


def safe_font_family(value, default: str) -> str:
    """Strip CSS delimiters from a font-family value never to break the <style>."""
    if not isinstance(value, str):
        return default
    cleaned = re.sub(r"[{}<>;]", "", value).replace("\n", " ").strip()
    return cleaned or default


THEMES = {
    "Ghost Glass": {
        "description": "Vidro escuro translúcido com cantos arredondados",
        "bg_color": "#0c0e12",
        "bg_alpha": 45,
        "border_color": "#ffffff",
        "border_alpha": 12,
        "border_width": 1,
        "border_radius": 10,
        "line_spacing": 4,
        "font_weight": "500",
        "font_family": "'IBM Plex Sans', 'Inter', system-ui, sans-serif",
        "msg_padding": 6,
        "author_weight": "600",
        "timestamp_opacity": 0.6,
        "text_color": "#e6edf3",
        "author_color": "#58a6ff",
        "mention_color": "#f59e0b",
        "scanlines": False,
        "glow": False,
    },
    "PureHUD": {
        "description": "100% transparente — apenas o texto flutuando no jogo",
        "bg_color": "#000000",
        "bg_alpha": 0,
        "border_color": "#ffffff",
        "border_alpha": 0,
        "border_width": 0,
        "border_radius": 0,
        "line_spacing": 4,
        "font_weight": "600",
        "font_family": "'JetBrains Mono', 'Fira Code', monospace",
        "msg_padding": 4,
        "author_weight": "700",
        "timestamp_opacity": 0.4,
        "text_color": "#e6edf3",
        "author_color": "#58a6ff",
        "mention_color": "#f59e0b",
        "scanlines": False,
        "glow": False,
    },
    "Cyber Neon": {
        "description": "Fundo escuro com borda roxa estilo neon",
        "bg_color": "#0a0a14",
        "bg_alpha": 65,
        "border_color": "#8b5cf6",
        "border_alpha": 60,
        "border_width": 1,
        "border_radius": 12,
        "line_spacing": 4,
        "font_weight": "500",
        "font_family": "'Orbitron', 'Rajdhani', sans-serif",
        "msg_padding": 8,
        "author_weight": "700",
        "timestamp_opacity": 0.5,
        "text_color": "#e0d6ff",
        "author_color": "#c084fc",
        "mention_color": "#f0abfc",
        "scanlines": False,
        "glow": False,
    },
    "Minimalist Compact": {
        "description": "Espaçamento reduzido para caber mais mensagens",
        "bg_color": "#0f1115",
        "bg_alpha": 50,
        "border_color": "#ffffff",
        "border_alpha": 8,
        "border_width": 1,
        "border_radius": 8,
        "line_spacing": 1,
        "font_weight": "500",
        "font_family": "'Inter', system-ui, sans-serif",
        "msg_padding": 3,
        "author_weight": "600",
        "timestamp_opacity": 0.5,
        "text_color": "#e6edf3",
        "author_color": "#8b949e",
        "mention_color": "#f59e0b",
        "scanlines": False,
        "glow": False,
    },
    "Streamer Frosted": {
        "description": "Azul-escuro elegante com borda suave",
        "bg_color": "#0d1526",
        "bg_alpha": 58,
        "border_color": "#388bfd",
        "border_alpha": 40,
        "border_width": 1,
        "border_radius": 14,
        "line_spacing": 5,
        "font_weight": "500",
        "font_family": "'Nunito', 'Quicksand', sans-serif",
        "msg_padding": 8,
        "author_weight": "600",
        "timestamp_opacity": 0.6,
        "text_color": "#c8d8ff",
        "author_color": "#7cb3ff",
        "mention_color": "#f59e0b",
        "scanlines": False,
        "glow": False,
    },
    # === NEW THEMES ===
    "Retro CRT": {
        "description": "Estilo terminal verde fosforescente, scanlines opcionais",
        "bg_color": "#001100",
        "bg_alpha": 70,
        "border_color": "#00ff00",
        "border_alpha": 50,
        "border_width": 2,
        "border_radius": 4,
        "line_spacing": 3,
        "font_weight": "400",
        "font_family": "'VT323', 'Press Start 2P', 'Courier New', monospace",
        "msg_padding": 6,
        "author_weight": "700",
        "timestamp_opacity": 0.7,
        "text_color": "#00ff00",
        "author_color": "#00cc00",
        "mention_color": "#ffff00",
        "scanlines": True,
        "glow": False,
    },
    "Dark Blood": {
        "description": "Tema vermelho-sangue escuro para horror/survival",
        "bg_color": "#1a0000",
        "bg_alpha": 65,
        "border_color": "#8b0000",
        "border_alpha": 55,
        "border_width": 2,
        "border_radius": 12,
        "line_spacing": 5,
        "font_weight": "500",
        "font_family": "'Cinzel', 'Cormorant Garamond', serif",
        "msg_padding": 8,
        "author_weight": "600",
        "timestamp_opacity": 0.5,
        "text_color": "#ffcccc",
        "author_color": "#ff6666",
        "mention_color": "#ffd700",
        "scanlines": False,
        "glow": False,
    },
    "Ocean Deep": {
        "description": "Azul oceano profundo, calmo e imersivo",
        "bg_color": "#001428",
        "bg_alpha": 60,
        "border_color": "#00d4ff",
        "border_alpha": 45,
        "border_width": 1,
        "border_radius": 16,
        "line_spacing": 4,
        "font_weight": "400",
        "font_family": "'DM Sans', 'Outfit', sans-serif",
        "msg_padding": 7,
        "author_weight": "500",
        "timestamp_opacity": 0.5,
        "text_color": "#e0f7ff",
        "author_color": "#80e5ff",
        "mention_color": "#ffd700",
        "scanlines": False,
        "glow": False,
    },
    "Sunset Glow": {
        "description": "Gradiente laranja/rosa estilo pôr do sol",
        "bg_color": "#2d1323",
        "bg_alpha": 60,
        "border_color": "#ff6b35",
        "border_alpha": 50,
        "border_width": 2,
        "border_radius": 20,
        "line_spacing": 5,
        "font_weight": "500",
        "font_family": "'Poppins', 'Fredoka One', sans-serif",
        "msg_padding": 8,
        "author_weight": "600",
        "timestamp_opacity": 0.5,
        "text_color": "#ffe8d6",
        "author_color": "#ffb380",
        "mention_color": "#ffd700",
        "scanlines": False,
        "glow": False,
    },
    "Matrix Code": {
        "description": "Verde matrix com fonte monoespaçada, ideal para dev/coding streams",
        "bg_color": "#000800",
        "bg_alpha": 55,
        "border_color": "#00ff41",
        "border_alpha": 40,
        "border_width": 1,
        "border_radius": 0,
        "line_spacing": 2,
        "font_weight": "400",
        "font_family": "'Share Tech Mono', 'IBM Plex Mono', monospace",
        "msg_padding": 5,
        "author_weight": "700",
        "timestamp_opacity": 0.6,
        "text_color": "#00ff41",
        "author_color": "#00cc33",
        "mention_color": "#ffff00",
        "scanlines": True,
        "glow": False,
    },
    "Pastel Dream": {
        "description": "Cores pastel suaves, estilo kawaii/cozy",
        "bg_color": "#2a1f3d",
        "bg_alpha": 55,
        "border_color": "#c8a2ff",
        "border_alpha": 45,
        "border_width": 2,
        "border_radius": 24,
        "line_spacing": 6,
        "font_weight": "400",
        "font_family": "'Comfortaa', 'Nunito', sans-serif",
        "msg_padding": 10,
        "author_weight": "500",
        "timestamp_opacity": 0.5,
        "text_color": "#f0e6ff",
        "author_color": "#d8b4fe",
        "mention_color": "#f0abfc",
        "scanlines": False,
        "glow": False,
    },
    "Industrial Steel": {
        "description": "Cinza metálico frio, minimalista e profissional",
        "bg_color": "#1e1e1e",
        "bg_alpha": 65,
        "border_color": "#888888",
        "border_alpha": 40,
        "border_width": 1,
        "border_radius": 6,
        "line_spacing": 4,
        "font_weight": "400",
        "font_family": "'Roboto', 'Source Sans Pro', sans-serif",
        "msg_padding": 6,
        "author_weight": "500",
        "timestamp_opacity": 0.6,
        "text_color": "#e0e0e0",
        "author_color": "#bbbbbb",
        "mention_color": "#ffd700",
        "scanlines": False,
        "glow": False,
    },
    "Arcade Neon": {
        "description": "Neon rosa/ciano vibrante estilo arcade 80s",
        "bg_color": "#0d001a",
        "bg_alpha": 70,
        "border_color": "#ff00ff",
        "border_alpha": 60,
        "border_width": 2,
        "border_radius": 8,
        "line_spacing": 4,
        "font_weight": "600",
        "font_family": "'Press Start 2P', 'VT323', monospace",
        "msg_padding": 6,
        "author_weight": "700",
        "timestamp_opacity": 0.5,
        "text_color": "#ffff00",
        "author_color": "#ff00ff",
        "mention_color": "#00ffff",
        "glow": True,
        "scanlines": False,
    },
    "Forest Night": {
        "description": "Verde floresta escuro, natural e relaxante",
        "bg_color": "#081408",
        "bg_alpha": 60,
        "border_color": "#2e8b57",
        "border_alpha": 50,
        "border_width": 1,
        "border_radius": 14,
        "line_spacing": 5,
        "font_weight": "400",
        "font_family": "'Merriweather', 'Source Serif Pro', serif",
        "msg_padding": 8,
        "author_weight": "500",
        "timestamp_opacity": 0.5,
        "text_color": "#c8e6c9",
        "author_color": "#81c784",
        "mention_color": "#ffd700",
        "scanlines": False,
        "glow": False,
    },
    "Monochrome Pro": {
        "description": "Preto e branco puro, máximo contraste e legibilidade",
        "bg_color": "#000000",
        "bg_alpha": 75,
        "border_color": "#ffffff",
        "border_alpha": 30,
        "border_width": 1,
        "border_radius": 4,
        "line_spacing": 4,
        "font_weight": "400",
        "font_family": "'Helvetica Neue', 'Arial', sans-serif",
        "msg_padding": 6,
        "author_weight": "600",
        "timestamp_opacity": 0.7,
        "text_color": "#ffffff",
        "author_color": "#cccccc",
        "mention_color": "#ffff00",
        "scanlines": False,
        "glow": False,
    },
    "Dark Mode": {
        "description": "Modo escuro alternativo, neutro e confortável para longas sessões",
        "bg_color": "#111318",
        "bg_alpha": 72,
        "border_color": "#2d333b",
        "border_alpha": 40,
        "border_width": 1,
        "border_radius": 8,
        "line_spacing": 5,
        "font_weight": "400",
        "font_family": "'Segoe UI', 'Inter', system-ui, sans-serif",
        "msg_padding": 7,
        "author_weight": "600",
        "timestamp_opacity": 0.55,
        "text_color": "#d1d5db",
        "author_color": "#93c5fd",
        "mention_color": "#fbbf24",
        "scanlines": False,
        "glow": False,
    },
    "High Contrast": {
        "description": "Alto contraste para acessibilidade e leitura máxima",
        "bg_color": "#000000",
        "bg_alpha": 92,
        "border_color": "#ffffff",
        "border_alpha": 80,
        "border_width": 2,
        "border_radius": 0,
        "line_spacing": 6,
        "font_weight": "600",
        "font_family": "'Arial Black', 'Segoe UI', sans-serif",
        "msg_padding": 8,
        "author_weight": "800",
        "timestamp_opacity": 0.9,
        "text_color": "#ffffff",
        "author_color": "#00ffff",
        "mention_color": "#ffff00",
        "scanlines": False,
        "glow": False,
    },
    "Transparent Max": {
        "description": "Fundo quase totalmente transparente, só o texto aparece",
        "bg_color": "#000000",
        "bg_alpha": 0,
        "border_color": "#ffffff",
        "border_alpha": 0,
        "border_width": 0,
        "border_radius": 0,
        "line_spacing": 4,
        "font_weight": "600",
        "font_family": "'IBM Plex Sans', 'Inter', system-ui, sans-serif",
        "msg_padding": 4,
        "author_weight": "700",
        "timestamp_opacity": 0.7,
        "text_color": "#ffffff",
        "author_color": "#7dd3fc",
        "mention_color": "#fbbf24",
        "scanlines": False,
        "glow": False,
    },
    "Chat Bubble": {
        "description": "Estilo bolha de conversa, suave e moderno",
        "bg_color": "#1a1f2e",
        "bg_alpha": 35,
        "border_color": "#8b5cf6",
        "border_alpha": 25,
        "border_width": 1,
        "border_radius": 18,
        "line_spacing": 8,
        "font_weight": "400",
        "font_family": "'Inter', 'Segoe UI', system-ui, sans-serif",
        "msg_padding": 10,
        "author_weight": "700",
        "timestamp_opacity": 0.5,
        "text_color": "#f3f4f6",
        "author_color": "#c4b5fd",
        "mention_color": "#fb7185",
        "scanlines": False,
        "glow": False,
    },
    "Custom": {
        "description": "Totalmente personalizável — configure tudo abaixo",
        "bg_color": "#0c0e12",
        "bg_alpha": 45,
        "border_color": "#ffffff",
        "border_alpha": 12,
        "border_width": 1,
        "border_radius": 10,
        "line_spacing": 4,
        "font_weight": "500",
        "font_family": "'IBM Plex Sans', 'Inter', system-ui, sans-serif",
        "msg_padding": 6,
        "author_weight": "600",
        "timestamp_opacity": 0.6,
        "text_color": "#e6edf3",
        "author_color": "#58a6ff",
        "mention_color": "#f59e0b",
        "scanlines": False,
        "glow": False,
    },
    "Dead by Daylight": {
        "description": "Exclusivo Horror: garras da Entidade nos cantos, marcas 5-tally e pulso carmesim",
        "bg_color": "#090002",
        "bg_alpha": 86,
        "border_color": "#dc2626",
        "border_alpha": 80,
        "border_width": 2,
        "border_radius": 8,
        "line_spacing": 5,
        "font_weight": "500",
        "font_family": "'Cinzel', 'Segoe UI', serif",
        "msg_padding": 8,
        "author_weight": "700",
        "timestamp_opacity": 0.65,
        "text_color": "#f5e1e1",
        "author_color": "#ff3b3b",
        "mention_color": "#ef4444",
        "scanlines": False,
        "glow": True,
    },
    "Kuromi": {
        "description": "Exclusivo Gótico Kawaii: caveirinha Kuromi, renda rosa/preto e papel de parede",
        "bg_color": "#130519",
        "bg_alpha": 78,
        "border_color": "#ff69b4",
        "border_alpha": 75,
        "border_width": 2,
        "border_radius": 20,
        "line_spacing": 6,
        "font_weight": "500",
        "font_family": "'Quicksand', 'Poppins', 'Segoe UI', sans-serif",
        "msg_padding": 9,
        "author_weight": "700",
        "timestamp_opacity": 0.7,
        "text_color": "#ffe4f2",
        "author_color": "#ff5cad",
        "mention_color": "#c084fc",
        "scanlines": False,
        "glow": True,
    },
    "Aurora Glass": {
        "description": "Vidro escuro moderno com barra aurora animada no topo",
        "bg_color": "#0a0f1c",
        "bg_alpha": 64,
        "border_color": "#38bdf8",
        "border_alpha": 35,
        "border_width": 1,
        "border_radius": 14,
        "line_spacing": 5,
        "font_weight": "500",
        "font_family": "'Inter', 'Segoe UI', system-ui, sans-serif",
        "msg_padding": 7,
        "author_weight": "700",
        "timestamp_opacity": 0.6,
        "text_color": "#e2e8f0",
        "author_color": "#38bdf8",
        "mention_color": "#a855f7",
        "scanlines": False,
        "glow": False,
    },
    "Valorant HUD": {
        "description": "Mira tática esports: cantos angulados vermelhos e leitura instantânea",
        "bg_color": "#0b111a",
        "bg_alpha": 72,
        "border_color": "#ff4655",
        "border_alpha": 45,
        "border_width": 1,
        "border_radius": 4,
        "line_spacing": 4,
        "font_weight": "600",
        "font_family": "'Rajdhani', 'Segoe UI', sans-serif",
        "msg_padding": 6,
        "author_weight": "700",
        "timestamp_opacity": 0.55,
        "text_color": "#ece8e1",
        "author_color": "#ff4655",
        "mention_color": "#22d3ee",
        "scanlines": False,
        "glow": False,
    },
    "Sakura Drift": {
        "description": "Pétalas de cerejeira suaves sobre vidro noturno com brilho rosado",
        "bg_color": "#160b14",
        "bg_alpha": 66,
        "border_color": "#f9a8d4",
        "border_alpha": 45,
        "border_width": 1,
        "border_radius": 16,
        "line_spacing": 5,
        "font_weight": "500",
        "font_family": "'Poppins', 'Segoe UI', sans-serif",
        "msg_padding": 7,
        "author_weight": "600",
        "timestamp_opacity": 0.6,
        "text_color": "#fdf2f8",
        "author_color": "#f472b6",
        "mention_color": "#fbbf24",
        "scanlines": False,
        "glow": False,
    },
}


def _hex_to_rgba(hex_color, alpha_pct) -> str:
    # str() + safe_int keep malformed config values from crashing CSS generation.
    h = str(hex_color or "#0c0e12").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r = int(h[0:2], 16)
        g = int(h[2:4], 16)
        b = int(h[4:6], 16)
    except (ValueError, IndexError):
        r, g, b = 12, 14, 18
    a = max(0, min(100, safe_int(alpha_pct, 0))) / 100.0
    if a <= 0.0:
        return "transparent"
    return f"rgba({r}, {g}, {b}, {a:.2f})"


def build_injected_css(cfg: dict, interactive: bool = False) -> str:
    """Generate JS that injects custom theme CSS, mention highlight, and optional auto-fade."""
    theme_name = cfg.get("theme", "Ghost Glass")
    theme = THEMES.get(theme_name, THEMES["Ghost Glass"])

    # Core theme values (with config overrides). Config is untrusted JSON, so
    # every value is coerced before it reaches generated CSS/JS.
    bg_alpha = safe_int(cfg.get("bg_alpha", theme["bg_alpha"]), theme["bg_alpha"])
    bg_css = _hex_to_rgba(safe_hex(cfg.get("bg_color", theme["bg_color"]), theme["bg_color"]), bg_alpha)

    b_width = max(0, min(6, safe_int(cfg.get("border_width", theme["border_width"]), theme["border_width"])))
    b_alpha = safe_int(cfg.get("border_alpha", theme["border_alpha"]), theme["border_alpha"])
    b_color = _hex_to_rgba(safe_hex(cfg.get("border_color", theme["border_color"]), theme["border_color"]), b_alpha)
    border_css = f"{b_width}px solid {b_color}" if (b_width > 0 and b_alpha > 0) else "none"

    radius_px = max(0, min(32, safe_int(cfg.get("border_radius", theme["border_radius"]), theme["border_radius"])))
    spacing_px = max(0, min(16, safe_int(cfg.get("line_spacing", theme["line_spacing"]), theme["line_spacing"])))
    font_weight = safe_font_weight(cfg.get("font_weight", theme["font_weight"]), theme["font_weight"])
    font_family = safe_font_family(
        cfg.get("font_family", theme.get("font_family", "'IBM Plex Sans', 'Inter', system-ui, sans-serif")),
        "'IBM Plex Sans', 'Inter', system-ui, sans-serif",
    )
    msg_padding = safe_int(cfg.get("msg_padding", theme.get("msg_padding", 6)), 6)
    author_weight = safe_font_weight(cfg.get("author_weight", theme.get("author_weight", "600")), "600")
    timestamp_opacity = max(0.0, min(1.0, safe_float(cfg.get("timestamp_opacity", theme.get("timestamp_opacity", 0.6)), 0.6)))
    text_color = safe_hex(cfg.get("text_color", theme.get("text_color", "#e6edf3")), "#e6edf3")
    author_color = safe_hex(cfg.get("author_color", theme.get("author_color", "#58a6ff")), "#58a6ff")
    
    # scanlines and glow: use theme default unless explicitly overridden in config
    # If key not in config, user didn't explicitly set it - use theme default
    scanlines = cfg.get("scanlines", theme.get("scanlines", False))
    glow = cfg.get("glow", theme.get("glow", False))

    mention_hex = safe_hex(cfg.get("mention_color", "#f59e0b"), "#f59e0b")
    mention_bg = _hex_to_rgba(mention_hex, 20)

    hide_chrome = cfg.get("hide_chrome", True) and not interactive
    hide_badges = cfg.get("hide_badges", False)
    hide_timestamps = cfg.get("hide_timestamps", False)
    hide_bots = cfg.get("hide_bots", False)
    hide_commands = cfg.get("hide_commands", False)
    hide_twitch_rewards = cfg.get("hide_twitch_rewards", False)
    ignored_raw = cfg.get("ignored_users", "")
    ignored_list = [u.strip().lower() for u in str(ignored_raw).split(",") if u.strip()]
    text_shadow = cfg.get("text_shadow", True)
    highlight_mentions = cfg.get("highlight_mentions", True)
    sound_mention = cfg.get("sound_on_mention", True)
    sound_msg = cfg.get("sound_on_message", False)
    auto_fade = cfg.get("auto_fade", False) and not interactive
    fade_ms = max(5, safe_int(cfg.get("fade_seconds", 25), 25)) * 1000
    channel = str(cfg.get("channel") or "").strip().lstrip("@").lower()

    chrome_rules = ""
    if hide_chrome:
        chrome_rules = """
        .stream-chat-header,
        .chat-input,
        [data-a-target="chat-input"],
        .channel-leaderboard,
        .community-highlight-stack__card,
        yt-live-chat-header-renderer,
        yt-live-chat-message-input-renderer,
        #ticker {
            display: none !important;
        }
        """

    badge_rules = ""
    if hide_badges:
        badge_rules = """
        .chat-badge,
        [data-a-target="chat-badge"],
        yt-live-chat-author-badge-renderer {
            display: none !important;
        }
        """

    ts_rules = ""
    if hide_timestamps:
        ts_rules = """
        .chat-line__timestamp,
        [data-a-target="chat-timestamp"],
        #timestamp {
            display: none !important;
        }
        """

    rewards_rules = ""
    if hide_twitch_rewards:
        rewards_rules = """
        .channel-leaderboard,
        [data-test-selector="channel-leaderboard-container"],
        [data-test-selector="channel-leaderboard"],
        .community-highlight-stack__card,
        .community-highlight-stack__scroll-area,
        .community-highlight-stack__scroll-area--disable,
        [data-a-target="pinned-cheer-v2"],
        [data-test-selector="paid-pinned-chat-message-list"],
        [data-test-selector="paid-pinned-chat-message"],
        .paid-pinned-chat-message-list,
        .paid-pinned-chat-message-content-wrapper,
        [class*="paid-pinned-chat-message"],
        [data-a-target="chat-gift-card"],
        .chat-room__notifications,
        [data-test-selector="user-notice-line"] .pinned-cheer-v2,
        div[class*="ChannelLeaderboard"],
        div[class*="BitsLeaderboard"],
        div[class*="HypeTrain"],
        div[class*="HypeChat"],
        div[class*="community-highlight"],
        div[class*="CommunityHighlight"],
        div[class*="pinned-cheer"],
        div[class*="PinnedCheer"],
        div[class*="GiftCard"],
        div[class*="one-tap-store"],
        div[class*="OneTapStore"],
        [class*="channelLeaderboardHeader"],
        button[aria-label*="Leaderboard"],
        button[aria-label*="leaderboard"],
        [data-a-target="bits-card"],
        [data-a-target="community-points-summary"] {
            display: none !important;
        }
        """

    # Scanlines effect (CRT/Matrix themes)
    scanlines_css = ""
    if scanlines:
        scanlines_css = """
        html::before {
            content: "";
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            pointer-events: none;
            z-index: 9999;
            background: repeating-linear-gradient(
                0deg,
                rgba(0,0,0,0.15),
                rgba(0,0,0,0.15) 1px,
                transparent 1px,
                transparent 3px
            );
            opacity: 0.6;
        }
        """

    # Text effect: glow and soft shadow are mutually exclusive. Emitting both
    # created overlapping !important text-shadow rules that made text look
    # doubled/contoured.
    text_effect_css = ""
    if glow:
        text_effect_css = f"""
        .chat-line__message,
        .chat-line__status,
        .chat-author__display-name,
        #author-name,
        yt-live-chat-text-message-renderer,
        .chat-entry {{
            text-shadow:
                0 0 4px {author_color},
                0 0 10px {author_color} !important;
        }}
        """
    elif text_shadow:
        text_effect_css = """
        .chat-line__message,
        .chat-line__status,
        .chat-author__display-name,
        #author-name,
        yt-live-chat-text-message-renderer,
        .chat-entry {
            text-shadow: 0 0 3px rgba(0, 0, 0, 0.85) !important;
        }
        """

    # Message entrance animation + exclusive theme borders/ornaments + wallpaper
    anim_css = get_message_animation_css(cfg.get("msg_animation", "slide"))
    fx_enabled = bool(cfg.get("theme_fx", True))
    fx_css, fx_html = get_exclusive_theme_fx(theme_name, enabled=fx_enabled)

    wp_path = (cfg.get("wallpaper_path") or "").strip()
    wp_alpha = max(0, min(100, safe_int(cfg.get("wallpaper_opacity", 35), 35))) / 100.0
    wp_uri = encode_wallpaper_data_uri(wp_path) if wp_path else ""
    wp_size = "cover"
    wp_repeat = "no-repeat"
    if not wp_uri and fx_enabled:
        wp_uri, wp_size = get_builtin_wallpaper_uri(theme_name)
        wp_repeat = "repeat"
        wp_alpha = min(1.0, max(0.35, wp_alpha + 0.35))

    wallpaper_css = ""
    if wp_uri:
        wallpaper_css = f"""
        #obs-ghost-wallpaper {{
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: -1 !important;
            border-radius: {radius_px}px !important;
            background-image: url("{wp_uri}") !important;
            background-size: {wp_size} !important;
            background-position: center center !important;
            background-repeat: {wp_repeat} !important;
            opacity: {wp_alpha:.2f} !important;
        }}
        """

    css = f"""
        html, body {{
            background: {bg_css} !important;
            background-color: {bg_css} !important;
            border: {border_css} !important;
            border-radius: {radius_px}px !important;
            box-sizing: border-box !important;
            overflow: hidden !important;
            font-family: {font_family} !important;
            color: {text_color} !important;
        }}
        #root, .stream-chat, .chat-room, .chat-room__content,
        .chat-list--default, .chat-shell,
        yt-live-chat-renderer, yt-live-chat-item-list-renderer {{
            background: transparent !important;
            background-color: transparent !important;
        }}
        .chat-line__message,
        yt-live-chat-text-message-renderer {{
            font-weight: {font_weight} !important;
            padding: {msg_padding}px {spacing_px}px !important;
            transition: opacity 0.8s ease !important;
            color: {text_color} !important;
        }}
        .chat-author__display-name,
        #author-name,
        .chat-author__name {{
            font-weight: {author_weight} !important;
            color: {author_color} !important;
        }}
        .chat-line__timestamp,
        [data-a-target="chat-timestamp"],
        #timestamp {{
            opacity: {timestamp_opacity} !important;
            color: {text_color} !important;
        }}
        .obs-ghost-mention {{
            background: {mention_bg} !important;
            border-left: 3px solid {mention_hex} !important;
            padding-left: 6px !important;
            border-radius: 4px !important;
        }}
        .obs-ghost-faded {{
            opacity: 0.12 !important;
        }}
        ::-webkit-scrollbar {{ display: none !important; width: 0 !important; height: 0 !important; }}
        .simplebar-track,
        .simplebar-scrollbar,
        .simplebar-scrollbar::before {{
            display: none !important;
            opacity: 0 !important;
            visibility: hidden !important;
            width: 0 !important;
        }}
        * {{ scrollbar-width: none !important; }}
        {scanlines_css}
        {chrome_rules}
        {badge_rules}
        {ts_rules}
        {rewards_rules}
        {text_effect_css}
        {anim_css}
        {wallpaper_css}
        {fx_css}
    """

    css_json = json.dumps(css)
    fx_html_json = json.dumps(fx_html)
    has_wp_flag = "true" if wp_uri else "false"
    channel_json = json.dumps(channel)
    ignored_json = json.dumps(ignored_list if hide_bots else [])
    hl_flag = "true" if (highlight_mentions and channel) else "false"
    fade_flag = "true" if auto_fade else "false"
    cmd_flag = "true" if hide_commands else "false"
    snd_mention_flag = "true" if sound_mention else "false"
    snd_msg_flag = "true" if sound_msg else "false"
    rewards_flag = "true" if hide_twitch_rewards else "false"

    return f"""
    (function() {{
        const STYLE_ID = 'obs-ghost-chat-css';
        const CSS_TEXT = {css_json};
        const FX_HTML = {fx_html_json};
        const HAS_WP = {has_wp_flag};
        const CHANNEL = {channel_json};
        const IGNORED = new Set({ignored_json});
        const HIGHLIGHT = {hl_flag};
        const AUTO_FADE = {fade_flag};
        const HIDE_CMDS = {cmd_flag};
        const SND_MENTION = {snd_mention_flag};
        const SND_MSG = {snd_msg_flag};
        const HIDE_REWARDS = {rewards_flag};
        const FADE_MS = {fade_ms};

        // The MutationObserver is registered once (first injection) and its
        // callback closes over that invocation's constants. Publish every
        // dynamic setting in a global so the long-lived observer always uses
        // the latest injected config (live preview / settings changes).
        window.__obsGhostCfg = {{
            CSS: CSS_TEXT,
            FX_HTML: FX_HTML,
            HAS_WP: HAS_WP,
            CHANNEL: CHANNEL,
            IGNORED: IGNORED,
            HIGHLIGHT: HIGHLIGHT,
            AUTO_FADE: AUTO_FADE,
            HIDE_CMDS: HIDE_CMDS,
            SND_MENTION: SND_MENTION,
            SND_MSG: SND_MSG,
            HIDE_REWARDS: HIDE_REWARDS,
            FADE_MS: FADE_MS
        }};

        if (!window.__obsGhostBootTs) window.__obsGhostBootTs = Date.now();

        // Twitch's gift/bits "channel leaderboard" banner (arrows + CTA).
        // Uses structural selectors (class prefixes + aria labels) that survive
        // Twitch's hashed CSS class names and locale changes.
        if (!window.__obsGhostHiddenRewards) window.__obsGhostHiddenRewards = [];

        function hideRewardEl(el) {{
            if (!el || !el.style) return;
            el.style.setProperty('display', 'none', 'important');
            if (window.__obsGhostHiddenRewards.indexOf(el) === -1) {{
                window.__obsGhostHiddenRewards.push(el);
            }}
        }}

        function hideRewards() {{
            const cfg = window.__obsGhostCfg;
            const enabled = cfg ? cfg.HIDE_REWARDS : HIDE_REWARDS;
            if (!enabled) {{
                // Live preview can turn the option off: restore anything hidden
                // by a previous injection.
                for (const el of window.__obsGhostHiddenRewards) {{
                    if (el && el.style && el.style.getPropertyPriority('display') === 'important') {{
                        el.style.removeProperty('display');
                    }}
                }}
                window.__obsGhostHiddenRewards = [];
                return;
            }}
            const headers = document.querySelectorAll(
                '[class*="channelLeaderboardHeader"]'
            );
            for (const h of headers) {{
                let target = h;
                // Walk up to the wrapper that also holds the prev/next arrows
                for (let i = 0; i < 8 && target.parentElement; i++) {{
                    const p = target.parentElement;
                    const arrows = p.querySelectorAll(
                        'button[aria-label*="Leaderboard"], button[aria-label*="leaderboard"]'
                    );
                    if (arrows.length > 0) {{ target = p; break; }}
                    target = p;
                }}
                hideRewardEl(target);
            }}
            // Any leftover arrows / CTA buttons (defensive, locale-independent)
            const extras = document.querySelectorAll(
                'button[aria-label*="Leaderboard"], button[aria-label*="leaderboard"], '
                + '[class*="channelLeaderboardHeader"] button'
            );
            for (const el of extras) {{
                hideRewardEl(el);
            }}
        }}

        function ensureStyle() {{
            const target = document.head || document.documentElement;
            if (!target) return;
            let style = document.getElementById(STYLE_ID);
            if (!style) {{
                style = document.createElement('style');
                style.id = STYLE_ID;
                target.appendChild(style);
            }}
            const cfg = window.__obsGhostCfg;
            const css = cfg ? cfg.CSS : CSS_TEXT;
            if (style.textContent !== css) {{
                style.textContent = css;
            }}
        }}

        function processMessages(root) {{
            if (!root || !root.querySelectorAll) return;
            const cfg = window.__obsGhostCfg || {{
                HIGHLIGHT: HIGHLIGHT, CHANNEL: CHANNEL, IGNORED: IGNORED,
                HIDE_CMDS: HIDE_CMDS, SND_MENTION: SND_MENTION,
                SND_MSG: SND_MSG, AUTO_FADE: AUTO_FADE
            }};
            const targetKey = (cfg.HIGHLIGHT && cfg.CHANNEL) ? cfg.CHANNEL : '';
            const needle = targetKey ? ('@' + targetKey) : '';
            const now = Date.now();
            const readyForSound = (now - window.__obsGhostBootTs) > 3500;
            const msgs = root.querySelectorAll(
                '.chat-line__message, yt-live-chat-text-message-renderer'
            );
            for (const el of msgs) {{
                const isNew = !el.dataset.obsGhostTs;
                if (isNew) {{
                    el.dataset.obsGhostTs = String(now);
                    if (readyForSound) {{
                        el.classList.add('obs-ghost-anim-in');
                    }}
                }}

                // Bot & !command filter
                let hidden = false;
                const ignored = cfg.IGNORED || IGNORED;
                if (ignored.size > 0) {{
                    const authorEl = el.querySelector('.chat-author__display-name, #author-name');
                    const author = (authorEl ? authorEl.textContent : '').trim().toLowerCase();
                    if (author && ignored.has(author)) hidden = true;
                }}
                if (!hidden && cfg.HIDE_CMDS) {{
                    const bodyEl = el.querySelector('.text-fragment, #message');
                    const bodyTxt = (bodyEl ? bodyEl.textContent : '').trim();
                    if (bodyTxt.startsWith('!')) hidden = true;
                }}
                el.style.display = hidden ? 'none' : '';

                const isMention = Boolean(needle && (el.textContent || '').toLowerCase().includes(needle));
                if (el.dataset.obsGhostKey !== targetKey) {{
                    el.dataset.obsGhostKey = targetKey;
                    if (isMention) {{
                        el.classList.add('obs-ghost-mention');
                    }} else {{
                        el.classList.remove('obs-ghost-mention');
                    }}
                }}
                if (isNew && readyForSound && !hidden) {{
                    if (cfg.SND_MENTION && isMention) {{
                        console.debug('__OBS_GHOST_EVT__:mention');
                    }} else if (cfg.SND_MSG) {{
                        console.debug('__OBS_GHOST_EVT__:msg');
                    }}
                }}
                if (!cfg.AUTO_FADE) {{
                    el.classList.remove('obs-ghost-faded');
                }}
            }}

            // Prune old messages (> 80) so multi-hour streams never bloat RAM
            const allMsgs = document.querySelectorAll(
                '.chat-line__message, yt-live-chat-text-message-renderer'
            );
            if (allMsgs.length > 80) {{
                const excess = allMsgs.length - 80;
                for (let i = 0; i < excess; i++) {{
                    allMsgs[i].remove();
                }}
            }}
        }}

        function ensureThemeLayers() {{
            const cfg = window.__obsGhostCfg;
            const body = document.body;
            if (!body) return;
            const hasWp = cfg ? cfg.HAS_WP : HAS_WP;
            let wp = document.getElementById('obs-ghost-wallpaper');
            if (hasWp) {{
                if (!wp) {{
                    wp = document.createElement('div');
                    wp.id = 'obs-ghost-wallpaper';
                    body.insertBefore(wp, body.firstChild);
                }}
            }} else if (wp) {{
                wp.remove();
            }}
            const fxHtml = cfg ? cfg.FX_HTML : FX_HTML;
            const wantFx = Boolean(
                fxHtml && fxHtml.length > 0
                || (cfg && cfg.CSS && cfg.CSS.includes('#obs-ghost-theme-fx'))
            );
            let fx = document.getElementById('obs-ghost-theme-fx');
            if (wantFx) {{
                if (!fx) {{
                    fx = document.createElement('div');
                    fx.id = 'obs-ghost-theme-fx';
                    body.appendChild(fx);
                }}
                // Compare against raw data attribute (NEVER fx.innerHTML, which
                // Chromium normalizes for SVG and would cause an infinite loop!).
                if (fx.dataset.obsGhostFxKey !== fxHtml) {{
                    fx.dataset.obsGhostFxKey = fxHtml || '';
                    fx.innerHTML = fxHtml || '';
                }}
            }} else if (fx) {{
                fx.remove();
            }}
        }}

        ensureStyle();
        ensureThemeLayers();
        processMessages(document);
        hideRewards();

        window.__obsGhostFadeEnabled = AUTO_FADE;
        window.__obsGhostFadeMs = FADE_MS;

        if (!window.__obsGhostObserver) {{
            const observer = new MutationObserver((mutations) => {{
                let hasExternal = false;
                for (const m of mutations) {{
                    const t = m.target;
                    if (t && (t.id === 'obs-ghost-theme-fx' || t.id === 'obs-ghost-wallpaper' || t.id === 'obs-ghost-chat-css')) {{
                        continue;
                    }}
                    for (const node of m.addedNodes) {{
                        if (node.nodeType === 1 && node.id !== 'obs-ghost-theme-fx' && node.id !== 'obs-ghost-wallpaper' && node.id !== 'obs-ghost-chat-css') {{
                            hasExternal = true;
                            processMessages(node);
                        }}
                    }}
                }}
                if (hasExternal) {{
                    ensureStyle();
                    ensureThemeLayers();
                    hideRewards();
                }}
            }});
            observer.observe(document.documentElement, {{
                childList: true,
                subtree: true
            }});
            window.__obsGhostObserver = observer;
        }}

        if (!window.__obsGhostFadeTimer) {{
            window.__obsGhostFadeTimer = setInterval(() => {{
                const msgs = document.querySelectorAll(
                    '.chat-line__message, yt-live-chat-text-message-renderer'
                );
                if (!window.__obsGhostFadeEnabled) {{
                    for (const el of msgs) el.classList.remove('obs-ghost-faded');
                    return;
                }}
                const now = Date.now();
                for (const el of msgs) {{
                    const ts = Number(el.dataset.obsGhostTs || now);
                    if (now - ts > window.__obsGhostFadeMs) {{
                        el.classList.add('obs-ghost-faded');
                    }}
                }}
            }}, 2000);
        }}
    }})();
    """


def build_scroll_bottom_js() -> str:
    """Snap chat scroll back to the latest messages after Interactive mode."""
    return """
    (function() {
        const resumeBtn = document.querySelector(
            '[data-a-target="chat-paused-footer"], button[aria-label*="scroll"], .chat-paused-footer button'
        );
        if (resumeBtn) resumeBtn.click();

        const scrollers = document.querySelectorAll(
            '.chat-scrollable-area__message-container, .simplebar-content-wrapper, #item-scroller, yt-live-chat-item-list-renderer'
        );
        for (const el of scrollers) {
            el.scrollTop = el.scrollHeight;
        }
    })();
    """
