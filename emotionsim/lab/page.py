"""A recording as one self-contained HTML page: no server, no network, no build step."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Any

from emotionsim.lab.outcomes import outcomes, rows

TEMPLATE = Path(__file__).with_name("replay.html")


def render(recording: dict[str, Any]) -> str:
    """The page for *recording*."""
    result = outcomes(recording)
    data = {
        **recording,
        "outcome": [[label, value] for label, (value,) in rows([[result]])],
    }
    # "</script>" in something a model wrote would end the data block early.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    title = f"{recording['run']['scenario']}: a recorded EmotionSim run"
    return (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("{{title}}", escape(title))
        .replace("{{recording}}", payload)
    )
