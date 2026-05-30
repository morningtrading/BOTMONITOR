from __future__ import annotations

import re
import subprocess
import urllib.request


def run_local_port_probe(port: int) -> tuple[bool, int | None, str | None]:
    try:
        out = subprocess.check_output(["ss", "-tlnp", f"sport = :{port}"], text=True, timeout=5)
        m = re.search(r"pid=(\d+)", out)
        pid = int(m.group(1)) if m else None
        running = len([ln for ln in out.splitlines() if ln.strip()]) > 1
        return running, pid, None
    except Exception as exc:
        return False, None, f"local_port_error:{exc.__class__.__name__}"


def run_local_grep_probe(pattern: str) -> tuple[bool, int | None, str | None]:
    try:
        out = subprocess.check_output(["pgrep", "-f", pattern], text=True, timeout=5)
        lines = [x for x in out.splitlines() if x.strip()]
        if not lines:
            return False, None, None
        return True, int(lines[0]), None
    except subprocess.CalledProcessError:
        return False, None, None
    except Exception as exc:
        return False, None, f"local_grep_error:{exc.__class__.__name__}"


def ssh_run(host: str, command: str, connect_timeout: int, command_timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            "ssh", "-o", f"ConnectTimeout={connect_timeout}", "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=no", host, command,
        ], capture_output=True, text=True, timeout=command_timeout
    )


def ssh_error_code(stderr: str) -> str:
    s = (stderr or "").lower()
    if "permission denied" in s:
        return "ssh_auth_failed"
    if "could not resolve hostname" in s:
        return "ssh_host_unresolved"
    if "connection timed out" in s:
        return "ssh_timeout"
    if "connection refused" in s:
        return "ssh_refused"
    return "ssh_error"


def run_ssh_port_probe(host: str, port: int, connect_timeout: int, command_timeout: int) -> tuple[bool, int | None, str | None]:
    try:
        r = ssh_run(host, f"ss -tlnp sport = :{port}", connect_timeout, command_timeout)
        if r.returncode != 0:
            return False, None, ssh_error_code(r.stderr)
        m = re.search(r"pid=(\d+)", r.stdout)
        pid = int(m.group(1)) if m else None
        running = len([ln for ln in r.stdout.splitlines() if ln.strip()]) > 1
        return running, pid, None
    except subprocess.TimeoutExpired:
        return False, None, "ssh_timeout"
    except Exception as exc:
        return False, None, f"ssh_probe_error:{exc.__class__.__name__}"


def run_ssh_grep_probe(host: str, pattern: str, connect_timeout: int, command_timeout: int) -> tuple[bool, int | None, str | None]:
    try:
        r = ssh_run(host, f"pgrep -f '{pattern}'", connect_timeout, command_timeout)
        if r.returncode != 0:
            return False, None, ssh_error_code(r.stderr)
        lines = [x for x in r.stdout.splitlines() if x.strip()]
        if not lines:
            return False, None, None
        return True, int(lines[0]), None
    except subprocess.TimeoutExpired:
        return False, None, "ssh_timeout"
    except Exception as exc:
        return False, None, f"ssh_probe_error:{exc.__class__.__name__}"


def run_http_probe(url: str, timeout_sec: int) -> tuple[bool, str | None]:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_sec) as res:
            code = int(getattr(res, "status", 200))
            return code < 500, None
    except Exception as exc:
        return False, f"http_unreachable:{exc.__class__.__name__}"
