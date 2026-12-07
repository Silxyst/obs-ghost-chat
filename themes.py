"""Built-in visual themes and CSS injection generator for OBS Ghost Chat."""

THEMES = {
    "Ghost Glass": {
        "description": "Vidro escuro translúcido com cantos arredondados",
        "bg_color": "rgba(12, 14, 18, {alpha})",
        "border": "1px solid rgba(255, 255, 255, 0.08)",
        "radius": "10px",
        "font_weight": "500",
        "compact_padding": False,
    },
    "PureHUD": {
        "description": "100% transparente — apenas o texto flutuando no jogo",
        "bg_color": "transparent",
        "border": "none",
        "radius": "0px",
        "font_weight": "600",
        "compact_padding": False,
    },
    "Cyber Neon": {
        "description": "Fundo escuro com borda sutil roxo/ciano",
        "bg_color": "rgba(10, 10, 18, {alpha})",
        "border": "1px solid rgba(139, 92, 246, 0.45)",
        "radius": "10px",
        "font_weight": "500",
        "compact_padding": False,
    },
    "Minimalist Compact": {
        "description": "Espaçamento reduzido para caber mais mensagens",
        "bg_color": "rgba(15, 17, 21, {alpha})",
        "border": "1px solid rgba(255, 255, 255, 0.05)",
        "radius": "8px",
        "font_weight": "500",
        "compact_padding": True,
    },
}


def build_injected_css(cfg: dict, interactive: bool = False) -> str:
    """Generate the JS snippet that injects custom theme CSS into the chat page."""
    theme_name = cfg.get("theme", "Ghost Glass")
    theme = THEMES.get(theme_name, THEMES["Ghost Glass"])

    bg_alpha = max(0, min(95, int(cfg.get("bg_alpha", 45)))) / 100.0
    bg_css = theme["bg_color"].format(alpha=f"{bg_alpha:.2f}")
    border_css = theme["border"]
    radius_css = theme["radius"]
    font_weight = theme["font_weight"]

    hide_chrome = cfg.get("hide_chrome", True) and not interactive
    hide_badges = cfg.get("hide_badges", False)
    text_shadow = cfg.get("text_shadow", True)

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

    shadow_rules = ""
    if text_shadow:
        shadow_rules = """
        .chat-line__message,
        .chat-line__status,
        yt-live-chat-text-message-renderer,
        .chat-entry {
            text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.98),
                         0 0 6px rgba(0, 0, 0, 0.88) !important;
        }
        """

    compact_rules = ""
    if theme.get("compact_padding"):
        compact_rules = """
        .chat-line__message {
            padding-top: 2px !important;
            padding-bottom: 2px !important;
            line-height: 1.25 !important;
        }
        """

    css = f"""
        html, body {{
            background: {bg_css} !important;
            background-color: {bg_css} !important;
            border: {border_css} !important;
            border-radius: {radius_css} !important;
            box-sizing: border-box !important;
            overflow: hidden !important;
        }}
        #root, .stream-chat, .chat-room, .chat-room__content,
        .chat-list--default, .chat-shell,
        yt-live-chat-renderer, yt-live-chat-item-list-renderer {{
            background: transparent !important;
            background-color: transparent !important;
        }}
        .chat-line__message {{
            font-weight: {font_weight} !important;
        }}
        ::-webkit-scrollbar {{ display: none !important; }}
        {chrome_rules}
        {badge_rules}
        {shadow_rules}
        {compact_rules}
    """

    return f"""
    (function() {{
        const id = 'obs-ghost-chat-css';
        let style = document.getElementById(id);
        if (!style) {{
            style = document.createElement('style');
            style.id = id;
            (document.head || document.documentElement).appendChild(style);
        }}
        style.textContent = `{css}`;
    }})();
    """
