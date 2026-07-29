from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "desktop" / "config.json"


def load_desktop_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {
            "app_name": "Economic Mycelium",
            "version": "0.0.1",
            "environment": "desktop_native",
            "port_backend": 8000,
            "port_frontend": 5173,
            "auto_start_backend": True,
            "window_width": 1440,
            "window_height": 900,
            "telemetry_enabled": False,
        }
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def check_backend_health(port: int = 8000, timeout: float = 1.0) -> bool:
    url = f"http://127.0.0.1:{port}/health"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "EconomicMyceliumDesktop/0.0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False


def start_backend_process(port: int = 8000) -> subprocess.Popen[bytes] | None:
    if check_backend_health(port):
        print(f"[Desktop Launcher] Backend already running on port {port}.")
        return None

    print(f"[Desktop Launcher] Starting backend process on port {port}...")
    cmd = [sys.executable, "-m", "uvicorn", "backend.main:app", "--port", str(port)]
    process = subprocess.Popen(cmd, cwd=str(PROJECT_ROOT))
    
    # Wait up to 5 seconds for backend health check
    for _ in range(10):
        time.sleep(0.5)
        if check_backend_health(port):
            print(f"[Desktop Launcher] Backend successfully initialized (PID {process.pid}).")
            return process
            
    print("[Desktop Launcher] Backend started, awaiting request routing.")
    return process


def stop_backend_process(process: subprocess.Popen[bytes] | None) -> None:
    if process and process.poll() is None:
        print(f"[Desktop Launcher] Terminating backend process PID {process.pid}...")
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()


def main() -> None:
    config = load_desktop_config()
    port_backend = config.get("port_backend", 8000)

    print("==================================================")
    print(f" {config.get('app_name', 'Economic Mycelium')} Desktop Launcher (v{config.get('version', '0.0.1')})")
    print(" Private Desktop Terminal · Local-First Architecture")
    print("==================================================")

    backend_proc = None
    if config.get("auto_start_backend", True):
        backend_proc = start_backend_process(port_backend)

    def signal_handler(sig: int, frame: Any) -> None:
        print("\n[Desktop Launcher] Shutting down desktop terminal environment...")
        stop_backend_process(backend_proc)
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    print(f"[Desktop Launcher] Desktop environment ready. Open http://localhost:{config.get('port_frontend', 5173)} or file:// index.html.")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_backend_process(backend_proc)


if __name__ == "__main__":
    main()
