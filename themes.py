"""Built-in visual themes, custom color/border/spacing CSS, mention highlight, and auto-fade."""

import json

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
    },
}


def _hex_to_rgba(hex_color: str, alpha_pct: int) -> str:
    h = (hex_color or "#0c0e12").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r = int(h[0:2], 16)
        g = int(h[2:4], 16)
        b = int(h[4:6], 16)
    except (ValueError, IndexError):
        r, g, b = 12, 14, 18
    a = max(0, min(100, int(alpha_pct))) / 100.0
    if a <= 0.0:
        return "transparent"
    return f"rgba({r}, {g}, {b}, {a:.2f})"


def build_injected_css(cfg: dict, interactive: bool = False) -> str:
    """Generate JS that injects custom theme CSS, mention highlight, and optional auto-fade."""
    theme_name = cfg.get("theme", "Ghost Glass")
    theme = THEMES.get(theme_name, THEMES["Ghost Glass"])

    bg_alpha = int(cfg.get("bg_alpha", theme["bg_alpha"]))
    bg_css = _hex_to_rgba(cfg.get("bg_color", theme["bg_color"]), bg_alpha)

    b_width = max(0, min(6, int(cfg.get("border_width", theme["border_width"]))))
    b_alpha = int(cfg.get("border_alpha", theme["border_alpha"]))
    b_color = _hex_to_rgba(cfg.get("border_color", theme["border_color"]), b_alpha)
    border_css = f"{b_width}px solid {b_color}" if (b_width > 0 and b_alpha > 0) else "none"

    radius_px = max(0, min(32, int(cfg.get("border_radius", theme["border_radius"]))))
    spacing_px = max(0, min(16, int(cfg.get("line_spacing", theme["line_spacing"]))))
    font_weight = theme["font_weight"]

    mention_hex = cfg.get("mention_color", "#f59e0b")
    mention_bg = _hex_to_rgba(mention_hex, 20)

    hide_chrome = cfg.get("hide_chrome", True) and not interactive
    hide_badges = cfg.get("hide_badges", False)
    hide_timestamps = cfg.get("hide_timestamps", False)
    hide_bots = cfg.get("hide_bots", False)
    hide_commands = cfg.get("hide_commands", False)
    ignored_raw = cfg.get("ignored_users", "")
    ignored_list = [u.strip().lower() for u in ignored_raw.split(",") if u.strip()]
    text_shadow = cfg.get("text_shadow", True)
    highlight_mentions = cfg.get("highlight_mentions", True)
    sound_mention = cfg.get("sound_on_mention", True)
    sound_msg = cfg.get("sound_on_message", False)
    auto_fade = cfg.get("auto_fade", False) and not interactive
    fade_ms = max(5, int(cfg.get("fade_seconds", 25))) * 1000
    channel = (cfg.get("channel") or "").strip().lstrip("@").lower()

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

    css = f"""
        html, body {{
            background: {bg_css} !important;
            background-color: {bg_css} !important;
            border: {border_css} !important;
            border-radius: {radius_px}px !important;
            box-sizing: border-box !important;
            overflow: hidden !important;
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
            padding-top: {spacing_px}px !important;
            padding-bottom: {spacing_px}px !important;
            transition: opacity 0.8s ease !important;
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
        ::-webkit-scrollbar {{ display: none !important; }}
        {chrome_rules}
        {badge_rules}
        {ts_rules}
        {shadow_rules}
    """

    css_json = json.dumps(css)
    channel_json = json.dumps(channel)
    ignored_json = json.dumps(ignored_list if hide_bots else [])
    hl_flag = "true" if (highlight_mentions and channel) else "false"
    fade_flag = "true" if auto_fade else "false"
    cmd_flag = "true" if hide_commands else "false"
    snd_mention_flag = "true" if sound_mention else "false"
    snd_msg_flag = "true" if sound_msg else "false"

    return f"""
    (function() {{
        const STYLE_ID = 'obs-ghost-chat-css';
        const CSS_TEXT = {css_json};
        const CHANNEL = {channel_json};
        const IGNORED = new Set({ignored_json});
        const HIGHLIGHT = {hl_flag};
        const AUTO_FADE = {fade_flag};
        const HIDE_CMDS = {cmd_flag};
        const SND_MENTION = {snd_mention_flag};
        const SND_MSG = {snd_msg_flag};
        const FADE_MS = {fade_ms};

        if (!window.__obsGhostBootTs) window.__obsGhostBootTs = Date.now();

        function ensureStyle() {{
            const target = document.head || document.documentElement;
            if (!target) return;
            let style = document.getElementById(STYLE_ID);
            if (!style) {{
                style = document.createElement('style');
                style.id = STYLE_ID;
                target.appendChild(style);
            }}
            if (style.textContent !== CSS_TEXT) {{
                style.textContent = CSS_TEXT;
            }}
        }}

        function processMessages(root) {{
            if (!root || !root.querySelectorAll) return;
            const targetKey = (HIGHLIGHT && CHANNEL) ? CHANNEL : '';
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
                }}

                // Bot & !command filter
                let hidden = false;
                if (IGNORED.size > 0) {{
                    const authorEl = el.querySelector('.chat-author__display-name, #author-name');
                    const author = (authorEl ? authorEl.textContent : '').trim().toLowerCase();
                    if (author && IGNORED.has(author)) hidden = true;
                }}
                if (!hidden && HIDE_CMDS) {{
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
                    if (SND_MENTION && isMention) {{
                        console.debug('__OBS_GHOST_EVT__:mention');
                    }} else if (SND_MSG) {{
                        console.debug('__OBS_GHOST_EVT__:msg');
                    }}
                }}
                if (!AUTO_FADE) {{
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

        ensureStyle();
        processMessages(document);

        window.__obsGhostFadeEnabled = AUTO_FADE;
        window.__obsGhostFadeMs = FADE_MS;

        if (!window.__obsGhostObserver) {{
            const observer = new MutationObserver((mutations) => {{
                ensureStyle();
                for (const m of mutations) {{
                    for (const node of m.addedNodes) {{
                        if (node.nodeType === 1) processMessages(node);
                    }}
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
