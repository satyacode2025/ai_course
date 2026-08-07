"""
launcher.py — Start FastAPI backend, then launch the Electron pet.

Usage:
    python launcher.py

Sequence:
  1. Start api/main.py (FastAPI :8000) in a background thread
  2. Poll GET /health until it responds (max 30s)
  3. Launch Electron (npm start) in electron-pet/
"""

import subprocess
import sys
import time
import threading
import urllib.request
from pathlib import Path

ROOT       = Path(__file__).parent
API_DIR    = ROOT / "api"
PET_DIR    = ROOT / "electron-pet"
HEALTH_URL = "http://127.0.0.1:8000/health"
MAX_WAIT   = 30  # seconds


def check_already_running():
    """Check if FastAPI backend is already up on port 8000."""
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=1) as r:
            return r.status == 200
    except Exception:
        return False


def start_api():
    """Run api/main.py if not already running."""
    if check_already_running():
        print("ℹ️ FastAPI is already running on port 8000.", flush=True)
        return

    def _run():
        subprocess.Popen(
            [sys.executable, str(API_DIR / "main.py")],
            cwd=str(API_DIR),
        ).wait()

    t = threading.Thread(target=_run, daemon=True)
    t.start()


def wait_for_api():
    """Poll /health until it returns 200 or timeout."""
    print("⏳ Waiting for FastAPI to start…", flush=True)
    deadline = time.time() + MAX_WAIT
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=2) as r:
                if r.status == 200:
                    print("✅ FastAPI is up!", flush=True)
                    return True
        except Exception:
            pass
        time.sleep(1)
    print("❌ FastAPI did not start within 30s. Check api/main.py.", flush=True)
    return False


def start_electron():
    """Launch the Electron pet (blocks until window closes)."""
    print("🦛 Launching Hippo…", flush=True)
    proc = subprocess.Popen(
        ["npm", "start"],
        cwd=str(PET_DIR),
        shell=True,      # needed on Windows for npm
    )
    proc.wait()


if __name__ == "__main__":
    start_api()
    if wait_for_api():
        start_electron()
    else:
        sys.exit(1)
