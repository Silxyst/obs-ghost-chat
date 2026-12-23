"""Exclusive theme FX overlays, animated CSS keyframes, and custom/built-in wallpapers."""

import base64
import mimetypes
import os
from urllib.parse import quote

_WALLPAPER_CACHE: dict[tuple[str, float], str] = {}


def encode_wallpaper_data_uri(path: str) -> str:
    """Read a local image file and return a cached base64 data: URI (max 12 MB)."""
    if not path or not os.path.isfile(path):
        return ""
    try:
        st = os.stat(path)
        if st.st_size > 12 * 1024 * 1024:
            return ""
        cache_key = (path, st.st_mtime)
        if cache_key in _WALLPAPER_CACHE:
            return _WALLPAPER_CACHE[cache_key]
        mime, _ = mimetypes.guess_type(path)
        if not mime or not mime.startswith("image/"):
            mime = "image/png"
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        uri = f"data:{mime};base64,{b64}"
        _WALLPAPER_CACHE.clear()
        _WALLPAPER_CACHE[cache_key] = uri
        return uri
    except OSError:
        return ""


def _svg_data_uri(svg: str) -> str:
    return "data:image/svg+xml;utf8," + quote(svg.strip())


# Built-in exclusive SVG wallpaper patterns (subtle, crisp, zero external network calls)
_KUROMI_WALLPAPER_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120">
  <g fill="none" stroke="#ff69b4" stroke-opacity="0.22" stroke-width="1.5">
    <!-- Tiny cute gothic skull -->
    <circle cx="30" cy="30" r="10" fill="#ff69b4" fill-opacity="0.08"/>
    <circle cx="26.5" cy="29" r="1.8" fill="#ff69b4" fill-opacity="0.35"/>
    <circle cx="33.5" cy="29" r="1.8" fill="#ff69b4" fill-opacity="0.35"/>
    <path d="M26 36 v4 M30 36 v4 M34 36 v4"/>
    <!-- Jester ears -->
    <path d="M21 25 L16 14 L25 21 Z" fill="#c084fc" fill-opacity="0.12"/>
    <path d="M39 25 L44 14 L35 21 Z" fill="#c084fc" fill-opacity="0.12"/>
    <!-- Cute heart -->
    <path d="M90 88 C90 84 84 82 84 86 C84 90 90 94 90 94 C90 94 96 90 96 86 C96 82 90 84 90 88 Z" fill="#f472b6" fill-opacity="0.14"/>
    <!-- Sparkle star -->
    <path d="M90 26 L92 31 L97 33 L92 35 L90 40 L88 35 L83 33 L88 31 Z" fill="#e879f9" fill-opacity="0.16"/>
    <!-- Crescent moon -->
    <path d="M32 82 A8 8 0 1 0 38 94 A6 6 0 1 1 32 82 Z" fill="#c084fc" fill-opacity="0.14"/>
  </g>
</svg>
"""

_DBD_WALLPAPER_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">
  <g stroke="#dc2626" stroke-linecap="round">
    <!-- Iconic 5-tally survival scratch marks -->
    <path d="M32 34 L28 74" stroke-width="2.4" stroke-opacity="0.22"/>
    <path d="M44 31 L40 73" stroke-width="2.6" stroke-opacity="0.24"/>
    <path d="M56 33 L52 75" stroke-width="2.3" stroke-opacity="0.20"/>
    <path d="M68 35 L64 74" stroke-width="2.5" stroke-opacity="0.22"/>
    <path d="M22 62 L76 42" stroke-width="3.0" stroke-opacity="0.28"/>
    <!-- Entity spider-claw fissure -->
    <path d="M126 112 L140 132 L134 156 M140 132 L158 142" fill="none" stroke-width="1.6" stroke-opacity="0.18"/>
    <circle cx="140" cy="132" r="1.8" fill="#ef4444" fill-opacity="0.22"/>
  </g>
</svg>
"""

_SAKURA_WALLPAPER_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" width="140" height="140" viewBox="0 0 140 140">
  <g fill="#f9a8d4" fill-opacity="0.16">
    <path d="M30 28 C36 20 44 26 38 34 C34 38 26 34 30 28 Z"/>
    <path d="M102 68 C108 60 116 66 110 74 C106 78 98 74 102 68 Z"/>
    <path d="M54 106 C60 98 68 104 62 112 C58 116 50 112 54 106 Z"/>
  </g>
</svg>
"""


def get_builtin_wallpaper_uri(theme_name: str) -> tuple[str, str]:
    """Return (data_uri, background_size) for themes with exclusive built-in wallpapers."""
    if theme_name == "Kuromi":
        return _svg_data_uri(_KUROMI_WALLPAPER_SVG), "120px 120px"
    if theme_name == "Dead by Daylight":
        return _svg_data_uri(_DBD_WALLPAPER_SVG), "180px 180px"
    if theme_name == "Sakura Drift":
        return _svg_data_uri(_SAKURA_WALLPAPER_SVG), "140px 140px"
    return "", "cover"


def get_message_animation_css(mode: str) -> str:
    """Return modern message entrance keyframes & rule for all themes."""
    mode = (mode or "slide").lower()
    if mode == "none":
        return ""
    if mode == "pop":
        return """
        @keyframes obsGhostMsgIn {
            0% { opacity: 0; transform: scale(0.92) translateY(6px); }
            70% { opacity: 1; transform: scale(1.015) translateY(-1px); }
            100% { opacity: 1; transform: scale(1) translateY(0); }
        }
        .chat-line__message, yt-live-chat-text-message-renderer {
            animation: obsGhostMsgIn 0.28s cubic-bezier(0.22, 1, 0.36, 1) both !important;
        }
        """
    if mode == "fade":
        return """
        @keyframes obsGhostMsgIn {
            0% { opacity: 0; }
            100% { opacity: 1; }
        }
        .chat-line__message, yt-live-chat-text-message-renderer {
            animation: obsGhostMsgIn 0.32s ease-out both !important;
        }
        """
    # Default: smooth slide-in
    return """
    @keyframes obsGhostMsgIn {
        0% { opacity: 0; transform: translateX(-10px) translateY(4px); }
        100% { opacity: 1; transform: translateX(0) translateY(0); }
    }
    .chat-line__message, yt-live-chat-text-message-renderer {
        animation: obsGhostMsgIn 0.26s cubic-bezier(0.22, 1, 0.36, 1) both !important;
    }
    """


def get_exclusive_theme_fx(theme_name: str, enabled: bool = True) -> tuple[str, str]:
    """Return (extra_css, overlay_html) for exclusive theme borders & animated FX."""
    if not enabled:
        return "", ""

    if theme_name == "Kuromi":
        css = """
        @keyframes obsKuromiPulse {
            0%, 100% { box-shadow: inset 0 0 18px rgba(255, 105, 180, 0.32), inset 0 0 4px rgba(192, 132, 252, 0.45); }
            50% { box-shadow: inset 0 0 28px rgba(236, 72, 153, 0.55), inset 0 0 8px rgba(192, 132, 252, 0.7); }
        }
        @keyframes obsKuromiFloat {
            0%, 100% { transform: translateY(0px) rotate(-4deg); }
            50% { transform: translateY(-4px) rotate(4deg); }
        }
        #obs-ghost-theme-fx {
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: 9998 !important;
            border-radius: inherit !important;
            animation: obsKuromiPulse 3.6s ease-in-out infinite !important;
        }
        .obs-kuromi-trim-top, .obs-kuromi-trim-bot {
            position: absolute;
            left: 14px;
            right: 14px;
            height: 4px;
            border-radius: 2px;
            background: repeating-linear-gradient(
                90deg,
                rgba(255, 105, 180, 0.85) 0 10px,
                rgba(26, 0, 26, 0.9) 10px 20px,
                rgba(192, 132, 252, 0.8) 20px 30px
            );
            opacity: 0.78;
        }
        .obs-kuromi-trim-top { top: 2px; }
        .obs-kuromi-trim-bot { bottom: 2px; }
        .obs-kuromi-skull {
            position: absolute;
            top: 8px;
            right: 10px;
            width: 34px;
            height: 34px;
            opacity: 0.88;
            filter: drop-shadow(0 0 6px rgba(255, 105, 180, 0.85));
            animation: obsKuromiFloat 3.4s ease-in-out infinite;
        }
        .obs-kuromi-bow {
            position: absolute;
            bottom: 8px;
            right: 12px;
            width: 24px;
            height: 24px;
            opacity: 0.75;
            filter: drop-shadow(0 0 5px rgba(192, 132, 252, 0.8));
        }
        """
        html = """
        <div class="obs-kuromi-trim-top"></div>
        <div class="obs-kuromi-trim-bot"></div>
        <svg class="obs-kuromi-skull" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 28 L4 8 L24 20 Z" fill="#1f1024" stroke="#ff69b4" stroke-width="2.5"/>
          <path d="M52 28 L60 8 L40 20 Z" fill="#1f1024" stroke="#ff69b4" stroke-width="2.5"/>
          <circle cx="4" cy="8" r="3.5" fill="#ff69b4"/>
          <circle cx="60" cy="8" r="3.5" fill="#ff69b4"/>
          <ellipse cx="32" cy="36" rx="20" ry="17" fill="#fff0f7" stroke="#ff69b4" stroke-width="2.5"/>
          <circle cx="24" cy="36" r="3.6" fill="#1f1024"/>
          <circle cx="40" cy="36" r="3.6" fill="#1f1024"/>
          <path d="M29 43 Q32 46 35 43" fill="none" stroke="#ff1493" stroke-width="2.2" stroke-linecap="round"/>
          <circle cx="32" cy="24" r="3.2" fill="#ff69b4"/>
        </svg>
        <svg class="obs-kuromi-bow" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
          <path d="M20 20 L6 10 Q4 20 6 30 Z" fill="#f472b6"/>
          <path d="M20 20 L34 10 Q36 20 34 30 Z" fill="#f472b6"/>
          <circle cx="20" cy="20" r="4.5" fill="#c084fc"/>
        </svg>
        """
        return css, html

    if theme_name == "Dead by Daylight":
        css = """
        @keyframes obsDbdPulse {
            0%, 100% { box-shadow: inset 0 0 26px rgba(185, 28, 28, 0.45), inset 0 0 6px rgba(239, 68, 68, 0.5); }
            50% { box-shadow: inset 0 0 42px rgba(220, 38, 38, 0.72), inset 0 0 10px rgba(248, 113, 113, 0.65); }
        }
        @keyframes obsDbdClawBreath {
            0%, 100% { opacity: 0.72; transform: scale(1); }
            50% { opacity: 0.96; transform: scale(1.04); }
        }
        #obs-ghost-theme-fx {
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: 9998 !important;
            border-radius: inherit !important;
            animation: obsDbdPulse 4.2s ease-in-out infinite !important;
        }
        .obs-dbd-claw-tl, .obs-dbd-claw-br {
            position: absolute;
            width: 58px;
            height: 58px;
            filter: drop-shadow(0 0 8px rgba(220, 38, 38, 0.9));
            animation: obsDbdClawBreath 4.2s ease-in-out infinite;
        }
        .obs-dbd-claw-tl { top: 0; left: 0; }
        .obs-dbd-claw-br { bottom: 0; right: 0; transform: rotate(180deg); }
        .obs-dbd-tally {
            position: absolute;
            top: 8px;
            right: 10px;
            width: 30px;
            height: 30px;
            opacity: 0.85;
            filter: drop-shadow(0 0 6px rgba(239, 68, 68, 0.95));
        }
        """
        html = """
        <svg class="obs-dbd-claw-tl" viewBox="0 0 80 80" xmlns="http://www.w3.org/2000/svg">
          <path d="M2 2 C18 8 30 22 48 16 M2 12 C20 20 26 36 38 52 M12 2 C22 18 16 42 8 66"
                fill="none" stroke="#dc2626" stroke-width="3" stroke-linecap="round"/>
          <path d="M2 2 C16 14 28 18 60 8" fill="none" stroke="#f87171" stroke-width="1.3" stroke-opacity="0.7"/>
        </svg>
        <svg class="obs-dbd-claw-br" viewBox="0 0 80 80" xmlns="http://www.w3.org/2000/svg">
          <path d="M2 2 C18 8 30 22 48 16 M2 12 C20 20 26 36 38 52 M12 2 C22 18 16 42 8 66"
                fill="none" stroke="#dc2626" stroke-width="3" stroke-linecap="round"/>
        </svg>
        <svg class="obs-dbd-tally" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
          <path d="M10 10 L8 38 M18 8 L16 38 M26 9 L24 39 M34 11 L32 38 M4 30 L42 16"
                stroke="#ef4444" stroke-width="3.2" stroke-linecap="round"/>
        </svg>
        """
        return css, html

    if theme_name == "Valorant HUD":
        css = """
        #obs-ghost-theme-fx {
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: 9998 !important;
        }
        .obs-val-c {
            position: absolute;
            width: 16px;
            height: 16px;
            border-color: #ff4655;
            border-style: solid;
            border-width: 0;
        }
        .obs-val-tl { top: 4px; left: 4px; border-top-width: 2.5px; border-left-width: 2.5px; }
        .obs-val-tr { top: 4px; right: 4px; border-top-width: 2.5px; border-right-width: 2.5px; }
        .obs-val-bl { bottom: 4px; left: 4px; border-bottom-width: 2.5px; border-left-width: 2.5px; }
        .obs-val-br { bottom: 4px; right: 4px; border-bottom-width: 2.5px; border-right-width: 2.5px; }
        """
        html = """
        <div class="obs-val-c obs-val-tl"></div>
        <div class="obs-val-c obs-val-tr"></div>
        <div class="obs-val-c obs-val-bl"></div>
        <div class="obs-val-c obs-val-br"></div>
        """
        return css, html

    if theme_name == "Aurora Glass":
        css = """
        @keyframes obsAuroraShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        #obs-ghost-theme-fx {
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: 9998 !important;
            border-radius: inherit !important;
        }
        .obs-aurora-bar {
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
            background: linear-gradient(90deg, #06b6d4, #8b5cf6, #ec4899, #3b82f6, #06b6d4);
            background-size: 300% 100%;
            animation: obsAuroraShift 6s linear infinite;
        }
        """
        html = '<div class="obs-aurora-bar"></div>'
        return css, html

    if theme_name == "Sakura Drift":
        css = """
        @keyframes obsSakuraGlow {
            0%, 100% { box-shadow: inset 0 0 18px rgba(249, 168, 212, 0.25); }
            50% { box-shadow: inset 0 0 28px rgba(244, 114, 182, 0.42); }
        }
        #obs-ghost-theme-fx {
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: 9998 !important;
            border-radius: inherit !important;
            animation: obsSakuraGlow 5s ease-in-out infinite !important;
        }
        """
        html = ""
        return css, html

    if theme_name in ("Cyber Neon", "Arcade Neon"):
        css = """
        @keyframes obsNeonPulse {
            0%, 100% { box-shadow: inset 0 0 16px rgba(139, 92, 246, 0.28); }
            50% { box-shadow: inset 0 0 26px rgba(34, 211, 238, 0.42); }
        }
        #obs-ghost-theme-fx {
            position: fixed !important;
            inset: 0 !important;
            pointer-events: none !important;
            z-index: 9998 !important;
            border-radius: inherit !important;
            animation: obsNeonPulse 4s ease-in-out infinite !important;
        }
        """
        return css, ""

    return "", ""
