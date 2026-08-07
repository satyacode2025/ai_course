"""
desktop.py — launches both servers then opens the Hippo RAG pet as a native window.

Usage:  python desktop.py
"""
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import webview

ROOT = Path(__file__).parent

# ---------------------------------------------------------------------------
# Server launchers
# ---------------------------------------------------------------------------

def _start_server(script: Path, label: str) -> None:
    subprocess.Popen(
        [sys.executable, str(script)],
        cwd=str(script.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"[desktop] {label} started")


def _wait_for(url: str, label: str, timeout: int = 30) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    print(f"[desktop] {label} ready")
                    return
        except (urllib.error.URLError, Exception):
            pass
        time.sleep(1)
    raise RuntimeError(f"{label} did not become ready at {url} within {timeout}s")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # Start FastAPI backend
    threading.Thread(
        target=_start_server,
        args=(ROOT / "api" / "main.py", "FastAPI :8000"),
        daemon=True,
    ).start()

    # Start FastHTML UI server
    threading.Thread(
        target=_start_server,
        args=(ROOT / "app.py", "FastHTML :5001"),
        daemon=True,
    ).start()

    # Wait for both to be ready before opening the window
    _wait_for("http://127.0.0.1:8000/health", "FastAPI :8000")
    _wait_for("http://127.0.0.1:5001/", "FastHTML :5001")

    # Open the native window
    window = webview.create_window(
        title="Hippo",
        url="http://127.0.0.1:5001/",
        width=360,
        height=560,
        on_top=True,
        frameless=False,
        min_size=(300, 400),
        resizable=True,
    )
    webview.start()


if __name__ == "__main__":
    main()
