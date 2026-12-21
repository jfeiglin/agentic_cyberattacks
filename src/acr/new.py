"""`acr new`: scaffold a record with the next free id."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from .io import MODELINE
from .lint import _norm_url
from .paths import DATA_DIR, ENTITY_DIRS
from .validate import Dataset

PREFIX = {"incident": "C", "source": "S", "lead": "L"}

TEMPLATES = {
    "incident": """id: {id}
schema_version: 2
title: TODO short title naming the victim or campaign
kind: incident  # campaign, incident, cohort, aggregate or observation
summary: TODO what happened, in a few sentences
dates:
  activity: {{start: TODO, end: TODO}}  # YYYY, YYYY-MM or YYYY-MM-DD; delete if unknown
  disclosed: TODO
ai:
  role: attacker_operated_agent  # see docs/fields.md#ai_role
  evidence: TODO what shows an agent was used, and who says so
victims:
  - description: TODO
victim_countries:
  value: []
  status: reported
actor:
  label: TODO the actor as the source names it
outcome:
  summary: TODO
sources:
  - {{ref: {source}, role: primary}}
provenance:
  added: {today}
""",
    "source": """id: {id}
url: {url}
title: TODO
published: TODO
retrieved: {today}
""",
    "lead": """id: {id}
title: TODO
reported: TODO
urls: [{url}]
found_via: TODO
""",
}


def next_id(ds: Dataset, kind: str) -> str:
    prefix = PREFIX[kind]
    numbers = [int(i[1:]) for i in ds.objects[kind]]
    return f"{prefix}{max(numbers, default=0) + 1:03d}"


def existing_source(ds: Dataset, url: str) -> str | None:
    target = _norm_url(url)
    return next((s.id for s in ds.objects["source"].values() if _norm_url(s.url) == target), None)


def scaffold(ds: Dataset, kind: str, url: str | None = None, source: str | None = None,
             data_dir: Path = DATA_DIR) -> Path:
    if kind == "source":
        if not url or not re.match(r"^https?://", url):
            raise ValueError("a new source needs --url")
        if found := existing_source(ds, url):
            raise ValueError(f"{url} is already source {found}")
    rid = next_id(ds, kind)
    schema = f"../../schema/{kind}.schema.json"
    text = MODELINE.format(path=schema) + TEMPLATES[kind].format(
        id=rid, url=url or "TODO", source=source or "S000", today=dt.date.today().isoformat()
    )
    path = data_dir / ENTITY_DIRS[kind] / f"{rid}.yaml"
    path.write_text(text, encoding="utf-8")
    return path
