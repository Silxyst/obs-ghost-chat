"""Standalone Edge WebView2 login helper that safely snapshots session cookies."""

import json
import os
import sys
import threading
import time
from email.utils import parsedate_to_datetime

import webview

# Cookies that indicate a completed login on each supported platform.
_AUTH_COOKIES = {
    "auth-token",  # Twitch
    "SAPISID", "SID", "HSID", "SSID", "APISID",  # YouTube/Google
    "kick_session", "sessionid",  # Kick
}


def _expires_epoch(raw) -> int:
    """Convert an http.cookiejar expiry string to epoch seconds (0 = session)."""
    if not raw:
        return 0
    if isinstance(raw, (int, float)):
        return int(raw)
    try:
        return int(parsedate_to_datetime(str(raw)).timestamp())
    except (TypeError, ValueError, OverflowError):
        return 0


def _extract_cookies(window) -> list[dict]:
    items: list[dict] = []
    for cookie_jar in window.get_cookies():
        for morsel in cookie_jar.values():
            items.append(
                {
                    "name": morsel.key,
                    "value": morsel.value,
                    "domain": morsel.get("domain") or "",
                    "path": morsel.get("path") or "/",
                    "secure": bool(morsel.get("secure")),
                    "httponly": bool(morsel.get("httponly")),
                    "expires": _expires_epoch(morsel.get("expires")),
                }
            )
    return items


def _is_safe_login_url(url: str) -> bool:
    clean = (url or "").strip().lower()
    return clean.startswith(("https://", "http://")) and not clean.startswith(("file:", "javascript:", "data:"))


def run_login(url: str, out_path: str) -> None:
    if not _is_safe_login_url(url):
        raise ValueError("URL de login inválida")
    stop_event = threading.Event()

    window = webview.create_window(
        "OBS Ghost Chat — Conectar Conta",
        url,
        width=520,
        height=720,
    )
    window.events.closed += lambda: stop_event.set()

    def _write_cookies(cookies):
        # Atomic write + cleanup: a failed json.dump must not leave a stale
        # .tmp file with session cookies on disk.
        tmp = out_path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cookies, f, indent=2)
            os.replace(tmp, out_path)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass

    def poll_cookies():
        last_count = -1
        while not stop_event.is_set():
            time.sleep(1.0)
            if stop_event.is_set():
                break
            try:
                cookies = _extract_cookies(window)
                if cookies and len(cookies) != last_count:
                    last_count = len(cookies)
                    _write_cookies(cookies)

                names = {c["name"] for c in cookies}
                current_url = (window.get_current_url() or "").lower()
                logged_in = bool(names & _AUTH_COOKIES) and "/login" not in current_url
                if logged_in:
                    time.sleep(1.0)
                    _write_cookies(_extract_cookies(window))
                    stop_event.set()
                    window.destroy()
                    break
            except Exception:
                pass

    # Private mode avoids persisting this login session in WebView2's profile.
    webview.start(func=poll_cookies, private_mode=True)


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "https://www.twitch.tv/login"
    output_file = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), "cookies_tmp.json")
    run_login(target_url, output_file)
