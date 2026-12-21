"""Upgrade v1 incident files with `python -m acr.migrate.steps_v2 --write [C001 ...]`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import yaml

from .. import io
from ..models import Incident
from ..paths import DATA_DIR
from ..validate import step_errors


def upgrade(raw: dict) -> dict:
    """Translate v1. Files with neither a version nor a technique list already work as v2."""
    if not isinstance(raw, dict):
        raise ValueError("expected an incident mapping")
    version = raw.get("schema_version", 1 if "techniques" in raw else 2)
    if type(version) is not int or version not in (1, 2):
        raise ValueError(f"unsupported schema_version {version!r}")
    if "steps" in raw and "techniques" in raw:
        raise ValueError("cannot combine steps and techniques")
    if version == 2:
        if "techniques" in raw:
            raise ValueError("schema_version 2 cannot contain top-level techniques")
        return raw
    if "steps" in raw:
        raise ValueError("schema_version 1 cannot contain steps")

    result = dict(raw, schema_version=2)
    techniques = result.pop("techniques", [])
    if not isinstance(techniques, list):
        raise ValueError("techniques must be a list")
    steps = []
    for i, entry in enumerate(techniques, 1):
        if not isinstance(entry, dict) or "id" not in entry or entry.keys() - {"id", "performed_by", "note", "sources"}:
            raise ValueError(f"invalid v1 technique entry {i}")
        details = entry.copy()
        technique = details.pop("id")
        steps.append({"id": f"step-{i:03}", "techniques": [technique], **details})
    if steps:
        result["steps"] = steps
    return result


def _verify(raw: dict, incident: Incident) -> None:
    """Require the migrated model to project back to the same incident and ordered observations."""
    original = raw.copy()
    original.pop("schema_version", None)
    entries = original.pop("techniques", [])
    if incident.model_copy(update={"steps": []}) != Incident.model_validate(original):
        raise ValueError("migration changed non-technique fields")
    if len(incident.steps) != len(entries):
        raise ValueError("migration changed the number of entries")
    for i, (step, entry) in enumerate(zip(incident.steps, entries), 1):
        if (
            step.id != f"step-{i:03}"
            or step.techniques != [entry["id"]]
            or step.performed_by != entry.get("performed_by", "unknown")
            or step.note != entry.get("note")
            or step.sources != entry.get("sources", [])
            or io.to_data(step).keys() - {"id", "techniques", "performed_by", "note", "sources"}
        ):
            raise ValueError(f"migration changed the evidence for entry {i}")


@dataclass
class Counts:
    records: int = 0
    entries: int = 0
    changed: int = 0


def migrate(data_dir: Path = DATA_DIR, ids: Iterable[str] = (), *, write: bool = False) -> Counts:
    """Check the entire selection before writing any file. Leave existing v2 files untouched."""
    selected = set(ids)
    seen: set[str] = set()
    pending: dict[Path, str] = {}
    counts = Counts()
    for path in io.iter_files("incident", data_dir):
        if selected and path.stem not in selected:
            continue
        try:
            raw = io.read_raw(path)
            upgraded = upgrade(raw)
            incident = Incident.model_validate(upgraded)
            if incident.id != path.stem or incident.id in seen:
                raise ValueError(f"duplicate or mismatched incident id {incident.id}")
            errors = step_errors(incident)
            if errors:
                raise ValueError("\n".join(errors))
            seen.add(incident.id)
            counts.records += 1
            if upgraded != raw:
                # A snapshot must keep the register's relative schema link, even
                # when --data-dir points outside the checkout running this tool.
                text = io.dumps(incident, "incident", DATA_DIR / path.relative_to(data_dir))
                _verify(raw, Incident.model_validate(io.loads(text)))
                counts.entries += len(incident.steps)
                pending[path] = text
        except (ValueError, yaml.YAMLError) as exc:
            raise ValueError(f"{path}: {exc}") from exc

    if selected - seen:
        raise ValueError("unknown incident ids: " + ", ".join(sorted(selected - seen)))
    if not seen:
        raise ValueError(f"no incident files in {data_dir}")
    counts.changed = len(pending)
    if write:
        for path, text in pending.items():
            path.write_text(text, encoding="utf-8")
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="exit 1 if a migration is needed, without writing")
    action.add_argument("--write", action="store_true", help="upgrade the selected incidents in place")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("ids", metavar="INCIDENT", nargs="*", help="limit to these IDs (default: all)")
    args = parser.parse_args(argv)
    try:
        result = migrate(args.data_dir, args.ids, write=args.write)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    verb = "upgraded" if args.write else "to upgrade"
    print(f"{result.records} incidents checked, {result.changed} {verb}, {result.entries} v1 entries reconciled")
    return 1 if args.check and result.changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
