from __future__ import annotations

from pathlib import Path
import json


def build_cards_json(cfg: dict) -> str:
    cards = []
    for _, bot in cfg["bots"].items():
        cards.append(
            {
                "id": bot["id"],
                "machine_id": bot["machine_id"],
                "bot_type": bot.get("bot_type", "bot"),
                "title": bot["static"].get("title", bot["id"]),
                "badge": bot["static"].get("badge", "INFO"),
                "description": bot["static"].get("description"),
                "command_hint": bot["static"].get("command_hint"),
                "links": bot["static"].get("links", []),
            }
        )
    return json.dumps(cards)


def render_index(cfg: dict, template_path: str, output_path: str, api_url: str) -> None:
    tpl = Path(template_path).read_text(encoding="utf-8")
    out = tpl.replace("__BOTMONITOR_PROJECT__", cfg["project"]["name"])
    out = out.replace("__BOTMONITOR_CARDS_JSON__", build_cards_json(cfg))
    out = out.replace("__BOTMONITOR_API_URL__", api_url)
    Path(output_path).write_text(out, encoding="utf-8")
