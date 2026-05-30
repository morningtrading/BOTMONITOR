from __future__ import annotations

from pathlib import Path
import yaml


def load_config(config_path: str) -> dict:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing config: {config_path}")
    with path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    validate_config(cfg)
    return cfg


def validate_config(cfg: dict) -> None:
    required_top = ["project", "server", "poll", "machines", "bots"]
    for key in required_top:
        if key not in cfg:
            raise ValueError(f"Missing top-level config key: {key}")

    machine_ids = set()
    for _, machine in cfg["machines"].items():
        mid = machine.get("id")
        if not mid:
            raise ValueError("Each machine must have id")
        machine_ids.add(mid)

    bot_ids = set()
    for bkey, bot in cfg["bots"].items():
        bid = bot.get("id")
        if not bid:
            raise ValueError(f"{bkey}: missing bot id")
        if bid in bot_ids:
            raise ValueError(f"Duplicate bot id: {bid}")
        bot_ids.add(bid)
        if bot.get("machine_id") not in machine_ids:
            raise ValueError(f"{bkey}: unknown machine_id {bot.get('machine_id')}")
        if "probe" not in bot:
            raise ValueError(f"{bkey}: missing probe block")
