from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

from .config_loader import load_config
from .server import ReusableHTTPServer, make_handler
from .status_collector import collect_status
from .template_renderer import render_index


def start_poll_loop(cfg: dict, state: dict):
    interval = int(cfg["poll"]["interval_sec"])
    while True:
        snap = collect_status(cfg)
        with state["lock"]:
            state["data"] = snap
        time.sleep(interval)


def run(config_path: str):
    cfg = load_config(config_path)
    base_dir = Path(config_path).resolve().parents[1]
    output_html = str(base_dir / "BOTMONITOR_index.html")
    render_index(cfg, str(base_dir / "templates" / "index.template.html"), output_html, "/api/status")

    state = {"lock": threading.Lock(), "data": {"_updated": int(time.time())}}
    t = threading.Thread(target=start_poll_loop, args=(cfg, state), daemon=True)
    t.start()

    host = cfg["server"]["host"]
    p1 = int(cfg["server"]["port_primary"])
    p2 = int(cfg["server"]["port_fallback"])

    try:
        httpd = ReusableHTTPServer((host, p1), make_handler(state, str(base_dir)))
        port = p1
    except OSError:
        httpd = ReusableHTTPServer((host, p2), make_handler(state, str(base_dir)))
        port = p2

    print(f"[BOTMONITOR] serving at http://{host}:{port}/", flush=True)
    httpd.serve_forever()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/botmonitor.yaml")
    args = parser.parse_args()
    run(args.config)


if __name__ == "__main__":
    main()
