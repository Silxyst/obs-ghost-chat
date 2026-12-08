"""Standalone Edge WebView2 login helper that exports session cookies to JSON."""

import json
import os
import sys
import webview


def run_login(url: str, out_path: str) -> None:
    captured_cookies: list[dict] = []

    def on_closing():
        try:
            raw_cookies = window.get_cookies()
            for cookie_jar in raw_cookies:
                for morsel in cookie_jar.values():
                    captured_cookies.append(
                        {
                            "name": morsel.key,
                            "value": morsel.value,
                            "domain": morsel.get("domain") or "",
                            "path": morsel.get("path") or "/",
                            "secure": bool(morsel.get("secure")),
                            "httponly": bool(morsel.get("httponly")),
                        }
                    )
        except Exception:
            pass

    window = webview.create_window(
        "OBS Ghost Chat — Conectar Conta (Feche ao terminar o login)",
        url,
        width=520,
        height=720,
    )
    window.events.closing += on_closing
    webview.start(private_mode=False)

    if captured_cookies:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(captured_cookies, f, indent=2)


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "https://www.twitch.tv/login"
    output_file = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), "cookies_tmp.json")
    run_login(target_url, output_file)
