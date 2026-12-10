"""Core Win32, OBS profile detection, URL routing, and config persistence."""

import ctypes
import glob
import json
import os
import re
import sys
import threading
import winreg
import winsound
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter

# Win32 API constants
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011
WM_HOTKEY = 0x0312

HOTKEY_LOCK_ID = 1
HOTKEY_HIDE_ID = 2
HOTKEY_INTERACT_ID = 3

HOTKEY_MAP = {
    "F6": 0x75,
    "F7": 0x76,
    "F8": 0x77,
    "F9": 0x78,
    "F10": 0x79,
    "F11": 0x7A,
    "Insert": 0x2D,
    "Home": 0x24,
    "PageUp": 0x21,
    "PageDown": 0x22,
}

user32 = ctypes.windll.user32

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.join(
        os.environ.get("APPDATA", os.path.dirname(sys.executable)),
        "OBSGhostChat",
    )
    os.makedirs(BASE_DIR, exist_ok=True)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
PROFILE_DIR = os.path.join(BASE_DIR, "profile_data")


def resource_path(relative_path: str) -> str:
    """Resolve bundled asset paths in both source and PyInstaller --onefile modes."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)

DEFAULT_CONFIG = {
    "platform": "Twitch",
    "channel": "sil_xyst",
    "custom_url": "",
    "dual_enabled": False,
    "dual_layout": "vertical",
    "dual_platform": "Twitch",
    "dual_channel": "",
    "dual_custom_url": "",
    "x": 24,
    "y": 120,
    "width": 370,
    "height": 520,
    "opacity": 0.95,
    "theme": "Ghost Glass",
    "bg_color": "#0c0e12",
    "bg_alpha": 45,
    "border_color": "#ffffff",
    "border_alpha": 12,
    "border_width": 1,
    "border_radius": 10,
    "mention_color": "#f59e0b",
    "zoom": 1.0,
    "line_spacing": 4,
    # New customization fields
    "text_color": "#e6edf3",
    "author_color": "#58a6ff",
    "font_family": "'IBM Plex Sans', 'Inter', system-ui, sans-serif",
    "msg_padding": 6,
    "author_weight": "600",
    "timestamp_opacity": 0.6,
    # scanlines and glow: not in defaults - theme controls them
    "hide_chrome": True,
    "hide_badges": False,
    "hide_timestamps": False,
    "hide_bots": False,
    "hide_commands": False,
    "ignored_users": "nightbot, streamelements, streamlabs, moobot, fossabot",
    "highlight_mentions": True,
    "sound_on_mention": True,
    "sound_on_message": False,
    "text_shadow": True,
    "auto_fade": False,
    "fade_seconds": 25,
    "exclude_from_capture": True,
    "save_vram": True,
    "start_locked": False,
    "auto_start": False,
    "show_osd": True,
    "hotkey_lock": "F8",
    "hotkey_hide": "F9",
    "hotkey_interact": "F10",
    "saved_profiles": {},
}


def detect_obs_twitch_channel() -> str | None:
    """Read the linked Twitch channel name from local OBS Studio profiles."""
    appdata = os.environ.get("APPDATA", "")
    pattern = os.path.join(appdata, "obs-studio", "basic", "profiles", "*", "basic.ini")
    for path in glob.glob(pattern):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            match = re.search(r"\[Twitch\]\s+Name=([^\r\n]+)", content)
            if match:
                return match.group(1).strip()
        except OSError:
            pass
    return None


def _build_url_for(platform: str, channel: str, custom: str) -> str:
    """Build the popout chat URL for a given platform/channel tuple."""
    ch_clean = (channel or "").strip()
    custom_clean = (custom or "").strip()

    if platform == "Twitch":
        ch = ch_clean.lstrip("@").split("/")[-1] or "twitch"
        return f"https://www.twitch.tv/popout/{ch}/chat?popout="
    if platform == "YouTube":
        vid = ch_clean
        if "v=" in ch_clean:
            vid = ch_clean.split("v=")[-1].split("&")[0]
        elif "youtu.be/" in ch_clean:
            vid = ch_clean.split("youtu.be/")[-1].split("?")[0]
        elif "/live/" in ch_clean:
            vid = ch_clean.split("/live/")[-1].split("?")[0].split("/")[0]
        return f"https://www.youtube.com/live_chat?is_popout=1&v={vid}"
    if platform == "Kick":
        ch = ch_clean.lstrip("@").split("/")[-1]
        return f"https://kick.com/popout/{ch}/chat"
    return custom_clean or "https://www.twitch.tv/popout/twitch/chat?popout="


def build_chat_url(cfg: dict) -> str:
    """Build the primary popout chat URL."""
    return _build_url_for(
        cfg.get("platform", "Twitch"),
        cfg.get("channel", ""),
        cfg.get("custom_url", ""),
    )


def build_dual_chat_url(cfg: dict) -> str:
    """Build the secondary popout chat URL for Co-Stream / Dual Chat mode."""
    return _build_url_for(
        cfg.get("dual_platform", "Twitch"),
        cfg.get("dual_channel", ""),
        cfg.get("dual_custom_url", ""),
    )


def load_config() -> dict:
    """Load config.json or initialize defaults with OBS auto-detection."""
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except (OSError, json.JSONDecodeError):
            pass
    else:
        detected = detect_obs_twitch_channel()
        if detected:
            cfg["channel"] = detected
    return cfg


def save_config(cfg: dict) -> None:
    """Persist configuration to config.json."""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def set_click_through(hwnd: int, enabled: bool) -> None:
    """Toggle WS_EX_TRANSPARENT on the Win32 window handle."""
    ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    if enabled:
        user32.SetWindowLongW(
            hwnd, GWL_EXSTYLE, ex_style | WS_EX_LAYERED | WS_EX_TRANSPARENT
        )
    else:
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style & ~WS_EX_TRANSPARENT)


def set_capture_exclusion(hwnd: int, exclude: bool) -> None:
    """Exclude or include the window from Windows/OBS screen capture."""
    user32.SetWindowDisplayAffinity(
        hwnd, WDA_EXCLUDEFROMCAPTURE if exclude else WDA_NONE
    )


def bring_to_front(hwnd: int) -> None:
    """Force the overlay window back to the top of the Z-order."""
    HWND_TOPMOST = -1
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_SHOWWINDOW = 0x0040
    user32.SetWindowPos(
        hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
    )


def set_windows_autostart(enabled: bool) -> None:
    """Register or remove OBS Ghost Chat from Windows startup (HKCU Run)."""
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "OBSGhostChat"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_overlay.py")
                    cmd = f'pythonw "{script}"'
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def play_alert_sound(kind: str = "mention") -> None:
    """Play a soft non-blocking chime for mentions or new messages."""
    def _beep():
        try:
            if kind == "mention":
                winsound.Beep(880, 65)
                winsound.Beep(1175, 85)
            else:
                winsound.Beep(660, 45)
        except RuntimeError:
            pass

    threading.Thread(target=_beep, daemon=True).start()


class HotkeyFilter(QAbstractNativeEventFilter):
    """Global Windows hotkey listener for Lock, Hide, and Interactive modes."""

    def __init__(self, on_lock, on_hide, on_interact):
        super().__init__()
        self.on_lock = on_lock
        self.on_hide = on_hide
        self.on_interact = on_interact

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY:
                if msg.wParam == HOTKEY_LOCK_ID:
                    self.on_lock()
                    return True, 0
                if msg.wParam == HOTKEY_HIDE_ID:
                    self.on_hide()
                    return True, 0
                if msg.wParam == HOTKEY_INTERACT_ID:
                    self.on_interact()
                    return True, 0
        return False, 0
