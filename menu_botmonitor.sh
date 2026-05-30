#!/usr/bin/env bash
set -u

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEY="botmonitor_01"
PID_FILE="$BASE_DIR/runtime/BOTMONITOR_server.pid"
LOG_FILE="$BASE_DIR/logs/BOTMONITOR_server.log"
CONF="$BASE_DIR/config/botmonitor.yaml"
URL1="http://127.0.0.1:8088/"
URL2="http://127.0.0.1:18088/"

pid_running(){ [[ -n "${1:-}" ]] && kill -0 "$1" 2>/dev/null; }
read_pid(){ [[ -f "$PID_FILE" ]] && cat "$PID_FILE"; }

start(){
  mkdir -p "$BASE_DIR/logs" "$BASE_DIR/runtime"
  local pid="$(read_pid)"
  if pid_running "$pid"; then echo "[$KEY] already running pid=$pid"; return 0; fi
  nohup python3 -m src.main --config "$CONF" >> "$LOG_FILE" 2>&1 &
  echo "$!" > "$PID_FILE"
  sleep 0.6
  if ! pid_running "$!"; then echo "[$KEY] failed start"; tail -n 40 "$LOG_FILE"; rm -f "$PID_FILE"; return 1; fi
  echo "[$KEY] started pid=$!"
}

stop(){
  local pid="$(read_pid)"
  if ! pid_running "$pid"; then echo "[$KEY] not running"; rm -f "$PID_FILE"; return 0; fi
  kill "$pid" || true
  sleep 0.6
  if pid_running "$pid"; then kill -9 "$pid" || true; fi
  rm -f "$PID_FILE"
  echo "[$KEY] stopped"
}

status(){
  local pid="$(read_pid)"
  if pid_running "$pid"; then echo "[$KEY] RUNNING pid=$pid"; else echo "[$KEY] STOPPED"; fi
  curl -fsS "$URL1" >/dev/null 2>&1 && echo "[$KEY] url=$URL1" && return 0
  curl -fsS "$URL2" >/dev/null 2>&1 && echo "[$KEY] url=$URL2" && return 0
  echo "[$KEY] url down"
}

open_url(){
  local u="$URL1"
  curl -fsS "$URL1" >/dev/null 2>&1 || u="$URL2"
  if command -v xdg-open >/dev/null 2>&1; then nohup xdg-open "$u" >/dev/null 2>&1 & fi
  echo "[$KEY] open $u"
}

case "${1:-menu}" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  status) status ;;
  logs) tail -n "${2:-80}" "$LOG_FILE" ;;
  open) open_url ;;
  menu)
    echo "1 start | 2 stop | 3 restart | 4 status | 5 open | 6 logs"
    read -r -p "select: " c
    case "$c" in
      1) start;; 2) stop;; 3) stop; start;; 4) status;; 5) open_url;; 6) tail -n 80 "$LOG_FILE";;
      *) echo "invalid";;
    esac
    ;;
  *) echo "usage: $0 {start|stop|restart|status|open|logs [N]|menu}"; exit 1 ;;
esac
