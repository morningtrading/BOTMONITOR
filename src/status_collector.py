from __future__ import annotations

import time
from .probes import (
    run_http_probe,
    run_local_grep_probe,
    run_local_port_probe,
    run_ssh_grep_probe,
    run_ssh_port_probe,
)


def _machines_by_id(cfg: dict) -> dict:
    return {m["id"]: m for m in cfg["machines"].values()}


def collect_status(cfg: dict) -> dict:
    now = int(time.time())
    poll_cfg = cfg["poll"]
    machines = _machines_by_id(cfg)
    status = {}

    for _, bot in cfg["bots"].items():
        bid = bot["id"]
        machine = machines[bot["machine_id"]]
        probe = bot["probe"]
        mode = probe.get("mode", "disabled")

        item = {
            "bot_id": bid,
            "machine": machine["id"],
            "running": False,
            "pid": None,
            "probe_ok": False,
            "error_code": None,
            "last_checked_ts": now,
        }

        if not machine.get("enabled", True) or mode == "disabled":
            item["error_code"] = "probe_disabled"
            status[bid] = item
            continue

        if mode == "local_port":
            ok, pid, err = run_local_port_probe(int(probe["port"]))
            item.update({"running": ok, "pid": pid, "probe_ok": err is None, "error_code": err})

        elif mode == "local_grep":
            ok, pid, err = run_local_grep_probe(str(probe["grep"]))
            item.update({"running": ok, "pid": pid, "probe_ok": err is None, "error_code": err})

        elif mode == "ssh_port":
            ok, pid, err = run_ssh_port_probe(
                machine["host"], int(probe["port"]),
                int(poll_cfg["ssh_connect_timeout_sec"]), int(poll_cfg["ssh_command_timeout_sec"]),
            )
            item.update({"running": ok, "pid": pid, "probe_ok": err is None, "error_code": err})
            if not ok and probe.get("http_fallback") and probe.get("http_url"):
                hop, herr = run_http_probe(str(probe["http_url"]), int(poll_cfg["http_timeout_sec"]))
                if hop:
                    item.update({"running": True, "probe_ok": True, "error_code": "ssh_failed_http_ok"})
                elif not item["error_code"]:
                    item["error_code"] = herr

        elif mode == "ssh_grep":
            ok, pid, err = run_ssh_grep_probe(
                machine["host"], str(probe["grep"]),
                int(poll_cfg["ssh_connect_timeout_sec"]), int(poll_cfg["ssh_command_timeout_sec"]),
            )
            item.update({"running": ok, "pid": pid, "probe_ok": err is None, "error_code": err})

        elif mode == "http":
            ok, err = run_http_probe(str(probe["url"]), int(poll_cfg["http_timeout_sec"]))
            item.update({"running": ok, "probe_ok": err is None, "error_code": err})

        else:
            item["error_code"] = f"unknown_probe_mode:{mode}"

        status[bid] = item

    status["_updated"] = now
    return status
