# OBS Ghost Chat

**An always-on-top, click-through, capture-invisible live chat overlay for Windows gamers & streamers.**

Read Twitch, YouTube, or Kick chat directly over your game without alt-tabbing, without opening OBS, and **without the overlay ever appearing on your stream or recording** — even when using Display Capture.

---

## Features

- **Invisible to OBS & Screen Capture (`WDA_EXCLUDEFROMCAPTURE`)** — Excluded at the Windows DWM level; invisible in OBS Display Capture, Window Capture, and Game Capture.
- **Zero-Click-Through Interference (`WS_EX_TRANSPARENT`)** — Lock the overlay and every mouse click passes straight through to your game.
- **Auto-Detects Your OBS Twitch Channel** — Automatically reads `%APPDATA%\obs-studio\basic\profiles\*\basic.ini` to pre-fill your linked Twitch channel.
- **Multi-Platform Support** — Built-in presets for **Twitch**, **YouTube**, **Kick**, or any **Custom URL** (StreamElements, Streamlabs, etc.).
- **4 Built-in Visual Themes with Live Preview**:
  - `Ghost Glass` — Dark translucent glass with rounded corners
  - `PureHUD` — 100% transparent background with high-contrast text shadow
  - `Cyber Neon` — Dark glass with subtle purple/cyan glow border
  - `Minimalist Compact` — Tighter spacing for high-activity chats
- **Global In-Game Hotkeys** (customizable):
  - `F8` — **Lock / Unlock** (toggle click-through & move/resize bars)
  - `F9` — **Show / Hide** overlay instantly
  - `F10` — **Interactive Mode** (temporarily scroll or type a reply without showing window borders)
- **Persistent Login & Layout** — Remembers window coordinates, monitor placement, theme, and chat session cookies (`profile_data/`).

---

## Installation

### Requirements
- Windows 10 / 11
- Python 3.10+

```bash
git clone https://github.com/Silxyst/obs-ghost-chat.git
cd obs-ghost-chat
pip install -r requirements.txt
```

### Run
```bash
python chat_overlay.py
```
Or double-click `start_overlay.bat` to launch silently without a console window.

### Optional: Build Standalone `.exe`
```bash
pip install pyinstaller
build_exe.bat
```

---

## Usage Tips

1. Run your game in **Borderless Windowed** mode (Windows prevents any third-party overlay from drawing over Exclusive Fullscreen).
2. Position and resize the overlay while unlocked, or use the **1-click corner presets** (`↖`, `↙`, `↗`, `↘`) in **Config**.
3. Press **`F8`** to lock it and play. Press **`F10`** anytime you want to scroll up or send a message.

---

## Project Structure

```text
obs-ghost-chat/
├── chat_overlay.py       # Main Qt window, OSD toast, tray icon & app loop
├── overlay_core.py       # Win32 API (capture exclusion, click-through, hotkeys) & OBS detector
├── settings_ui.py        # Tabbed Settings UI with real-time live preview
├── themes.py             # Built-in themes & dynamic CSS injection
├── config.example.json   # Default configuration template
├── start_overlay.bat     # Silent launcher (pythonw)
├── build_exe.bat         # One-click PyInstaller executable builder
└── requirements.txt
```

---

## License

MIT — see [LICENSE](LICENSE).
