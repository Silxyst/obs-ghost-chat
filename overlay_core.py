"""Core Win32, OBS profile detection, URL routing, and config persistence."""

import ctypes
import glob
import json
import math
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
HOTKEY_SIZE_ID = 4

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
    "F3": 0x72,  # cycle overlay size; appended last to keep existing IDs stable
}

user32 = ctypes.windll.user32

# Without explicit prototypes ctypes defaults every argument to int. On 64-bit
# Windows a PySide6 winId() is a full-width HWND and gets truncated/sign-extended,
# making click-through and capture exclusion silently fail.
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetWindowLongW.restype = ctypes.c_long
user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.SetWindowDisplayAffinity.restype = wintypes.BOOL
user32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL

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
    "msg_animation": "slide",
    "theme_fx": True,
    "wallpaper_path": "",
    "wallpaper_opacity": 35,
    # scanlines and glow: not in defaults - theme controls them
    "hide_chrome": True,
    "hide_badges": False,
    "hide_timestamps": False,
    "hide_bots": False,
    "hide_commands": False,
    "hide_twitch_rewards": False,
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
    "auto_check_updates": True,
    "hotkey_lock": "F8",
    "hotkey_hide": "F9",
    "hotkey_interact": "F10",
    "hotkey_size": "F3",
    "saved_profiles": {},
}


def _coerce_value(default, value):
    """Coerce a JSON value to the default's type so bad config cannot crash Qt."""
    if value is None:
        return default
    if isinstance(default, bool):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "sim", "on")
        return bool(value)
    if isinstance(default, int) and not isinstance(default, bool):
        if isinstance(value, bool):
            return default
        try:
            return int(float(value))
        except (TypeError, ValueError, OverflowError):
            return default
    if isinstance(default, float):
        if isinstance(value, bool):
            return default
        try:
            result = float(value)
            return result if math.isfinite(result) else default
        except (TypeError, ValueError, OverflowError):
            return default
    if isinstance(default, dict):
        return dict(value) if isinstance(value, dict) else default
    if isinstance(default, str):
        return value if isinstance(value, str) else default
    return value


def merge_config(base: dict, incoming) -> dict:
    """Return a fresh config dict with incoming values coerced against base."""
    merged = dict(base)
    if not isinstance(incoming, dict):
        return merged
    for key, value in incoming.items():
        merged[key] = _coerce_value(base[key], value) if key in base else value
    return merged


def _safe_profile_name(name) -> str | None:
    """Reject empty, overly long or path-containing profile names."""
    if not isinstance(name, str):
        return None
    cleaned = name.strip()
    if not cleaned or cleaned in (".", "..") or len(cleaned) > 80:
        return None
    if any(ch in cleaned for ch in ("/", "\\", "\x00", os.sep)):
        return None
    return cleaned


def _safe_profile_path(name, path=None) -> str | None:
    """Return an absolute path inside PROFILE_DIR, or None for unsafe input."""
    clean_name = _safe_profile_name(name)
    if clean_name is None:
        return None
    candidate = os.path.abspath(str(path or os.path.join(PROFILE_DIR, clean_name + ".json")))
    root = os.path.abspath(PROFILE_DIR)
    try:
        if os.path.commonpath([root, candidate]) != root:
            return None
    except ValueError:
        return None
    # A profile must map to its own file, never another profile/config file.
    if os.path.basename(candidate) != clean_name + ".json":
        return None
    return candidate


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


OFFICIAL_RELEASE_URL = "https://github.com/Silxyst/obs-ghost-chat/releases/latest"
APP_VERSION = "1.5.0"
GITHUB_REPO = "Silxyst/obs-ghost-chat"
GITHUB_LATEST_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
ALLOWED_URL_SCHEMES = ("https://", "http://")


def normalize_custom_url(url: str) -> str:
    """Normalize and validate a user-provided URL (http/https only)."""
    cleaned = (url or "").strip()
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if lowered.startswith(("javascript:", "data:", "file:", "vbscript:")):
        return ""
    if not lowered.startswith(ALLOWED_URL_SCHEMES):
        # Allow users to paste domain without scheme; default to https.
        if "." in cleaned and " " not in cleaned:
            cleaned = "https://" + cleaned
            lowered = cleaned.lower()
        else:
            return ""
    return cleaned


def is_safe_url(url: str) -> bool:
    cleaned = (url or "").strip().lower()
    return cleaned.startswith(ALLOWED_URL_SCHEMES) and not cleaned.startswith(
        ("javascript:", "data:", "file:", "vbscript:")
    )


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
    safe_custom = normalize_custom_url(custom_clean)
    if safe_custom and is_safe_url(safe_custom):
        return safe_custom
    return "https://www.twitch.tv/popout/twitch/chat?popout="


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
                loaded = json.load(f)
            # A syntactically valid JSON list/number used to raise here and
            # crash the app at import time. Coerce every known field too.
            cfg = merge_config(DEFAULT_CONFIG, loaded)
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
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


def save_profile(profile_name: str, cfg: dict) -> bool:
    """Save current configuration as a named profile.

    Profiles are stored in PROFILE_DIR/<name>.json.
    Returns True on success, False if profile name is empty or already exists.
    """
    profile_path = _safe_profile_path(profile_name)
    if profile_path is None:
        return False
    try:
        os.makedirs(PROFILE_DIR, exist_ok=True)
        profile_cfg = merge_config(DEFAULT_CONFIG, cfg)
        with open(profile_path, "w", encoding="utf-8") as f:
            json.dump(profile_cfg, f, indent=2, ensure_ascii=False)
        # Persist once. Writing DEFAULT_CONFIG afterwards used to wipe all
        # user settings and mutate the shared default dict (shallow copy).
        saved_cfg = merge_config(DEFAULT_CONFIG, cfg)
        profiles = saved_cfg.get("saved_profiles")
        profiles = dict(profiles) if isinstance(profiles, dict) else {}
        profiles[_safe_profile_name(profile_name)] = profile_path
        saved_cfg["saved_profiles"] = profiles
        save_config(saved_cfg)
        return True
    except OSError:
        return False


def load_profile(profile_name: str) -> dict | None:
    """Load a saved profile by name and return its configuration dict.

    Returns None if profile not found or on error.
    """
    profiles = load_profiles()
    profile_path = _safe_profile_path(profile_name, profiles.get(profile_name))
    if profile_path and os.path.isfile(profile_path):
        try:
            with open(profile_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return merge_config(DEFAULT_CONFIG, data) if isinstance(data, dict) else None
        except (OSError, json.JSONDecodeError, ValueError):
            pass
    return None


def delete_profile(profile_name: str) -> bool:
    """Delete a saved profile by name.

    Returns True on success, False if profile not found.
    """
    profiles = load_profiles()
    profile_path = _safe_profile_path(profile_name, profiles.get(profile_name))
    if profile_path and os.path.isfile(profile_path):
        try:
            os.remove(profile_path)
        except OSError:
            return False
    # Update the config without rewriting it with pristine defaults (the old
    # code destroyed every user setting on profile deletion).
    cfg = load_config()
    saved = cfg.get("saved_profiles")
    saved = dict(saved) if isinstance(saved, dict) else {}
    saved.pop(_safe_profile_name(profile_name) or profile_name, None)
    cfg["saved_profiles"] = saved
    save_config(cfg)
    return True


def load_profiles() -> dict:
    """Load the dictionary of saved profile names and paths from config.

    Returns a dict mapping profile_name -> full_file_path.
    This is separate from DEFAULT_CONFIG["saved_profiles"] so we can
    read existing profiles even if the config hasn't been updated yet.
    """
    cfg = load_config()
    saved = cfg.get("saved_profiles", {})
    if not isinstance(saved, dict):
        saved = {}
    # Also scan the profile directory for any .json files not yet in config
    if os.path.isdir(PROFILE_DIR):
        for fname in os.listdir(PROFILE_DIR):
            if fname.endswith(".json"):
                name = fname[:-5]  # strip .json
                if name not in saved:
                    saved[name] = os.path.join(PROFILE_DIR, fname)
    # Never trust a path coming from config.json: a tampered entry must not
    # let load_profile/delete_profile touch arbitrary files.
    result = {}
    for name, path in saved.items():
        if not isinstance(name, str) or name.startswith("_") or name == "DEFAULT_CONFIG":
            continue
        safe_path = _safe_profile_path(name, path)
        if safe_path:
            result[name] = safe_path
    return result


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


def enable_dark_title_bar(hwnd: int) -> None:
    """Enable native Windows 10/11 dark title bar via DWMWA_USE_IMMERSIVE_DARK_MODE."""
    try:
        dwmapi = ctypes.windll.dwmapi
        val = ctypes.c_int(1)
        # 20 = Windows 10 2004+ / Windows 11; 19 = older Windows 10 builds
        for attr in (20, 19):
            dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd),
                ctypes.c_uint(attr),
                ctypes.byref(val),
                ctypes.sizeof(val),
            )
    except Exception:
        pass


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


def register_hotkey(hotkey_name: str, key_code: int) -> bool:
    """Register a new hotkey with the Windows hotkey system.

    Returns True if the hotkey was successfully registered.
    Note: This sets up the hotkey for the current process only.
    """
    # Use the same deterministic ID scheme as unregister_hotkey().
    try:
        hotkey_id = 4 + list(HOTKEY_MAP.values()).index(key_code)
    except ValueError:
        return False
    try:
        if not user32.RegisterHotKey(None, hotkey_id, 0, key_code):
            return False
        HOTKEY_MAP[_key_code_to_name(key_code)] = key_code
        return True
    except OSError:
        return False


def unregister_hotkey(key_code: int) -> bool:
    """Unregister a previously registered hotkey."""
    try:
        hotkey_id = 4 + list(HOTKEY_MAP.values()).index(key_code)
    except ValueError:
        return False
    try:
        return bool(user32.UnregisterHotKey(None, hotkey_id))
    except OSError:
        return False


def _key_code_to_name(key_code: int) -> str:
    """Convert a Windows virtual key code to a readable name."""
    reverse_map = {v: k for k, v in HOTKEY_MAP.items()}
    return reverse_map.get(key_code, f"Key{key_code}")


class HotkeyFilter(QAbstractNativeEventFilter):
    """Global Windows hotkey listener for Lock, Hide, and Interactive modes."""

    def __init__(self, on_lock, on_hide, on_interact, on_size=None):
        super().__init__()
        self.on_lock = on_lock
        self.on_hide = on_hide
        self.on_interact = on_interact
        self.on_size = on_size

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
                if msg.wParam == HOTKEY_SIZE_ID and self.on_size:
                    self.on_size()
                    return True, 0
        return False, 0
