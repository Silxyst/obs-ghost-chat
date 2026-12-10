"""Standalone Edge WebView2 login helper that safely snapshots session cookies."""

import json
import os
import sys
import threading
import time
import webview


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
                    "expires": morsel.get("expires") or "",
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
                    tmp = out_path + ".tmp"
                    with open(tmp, "w", encoding="utf-8") as f:
                        json.dump(cookies, f, indent=2)
                    os.replace(tmp, out_path)

                names = {c["name"] for c in cookies}
                current_url = (window.get_current_url() or "").lower()
                if "auth-token" in names and "/login" not in current_url:
                    time.sleep(1.0)
                    cookies = _extract_cookies(window)
                    with open(out_path, "w", encoding="utf-8") as f:
                        json.dump(cookies, f, indent=2)
                    stop_event.set()
                    window.destroy()
                    break
            except Exception:
                pass

    webview.start(func=poll_cookies, private_mode=False)


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "https://www.twitch.tv/login"
    output_file = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), "cookies_tmp.json")
    run_login(target_url, output_file)
