"""Offline MITRE technique names, parents and valid tactics. See schema/mitre/README.md."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

from .paths import SCHEMA_DIR

MITRE_DIR = SCHEMA_DIR / "mitre"


@dataclass(frozen=True)
class Technique:
    name: str
    parent: str | None
    tactics: tuple[str, ...]


@dataclass(frozen=True)
class Catalog:
    tactics: dict[str, str]
    techniques: dict[str, Technique]


@cache
def get_catalog() -> Catalog:
    """Load the same two snapshots for validation, export and rendering."""
    tactics, techniques = {}, {}
    for framework in ("attack", "atlas"):
        with (MITRE_DIR / f"{framework}-tactics.csv").open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                tactics[row["id"]] = row["name"]
        with (MITRE_DIR / f"{framework}-techniques.csv").open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                techniques[row["id"]] = Technique(row["name"], row["parent"] or None, tuple(row["tactics"].split()))
    return Catalog(tactics, techniques)


def _catalog(tactics: dict[str, str], names: dict[str, str], links: dict[str, set[str]]) -> Catalog:
    techniques = {}
    for tid, name in names.items():
        # Both releases append a three-digit suffix to the parent's ID.
        parent = tid.rsplit(".", 1)[0] if re.search(r"\.\d{3}$", tid) else None
        if parent:
            if parent not in names:
                raise ValueError(f"{tid} has missing parent {parent}")
            name = f"{names[parent]}: {name}"
        allowed = links[tid] or (links[parent] if parent else set())
        if not allowed or not allowed.issubset(tactics):
            raise ValueError(f"Missing or unknown tactics for {tid}: {sorted(allowed)}")
        techniques[tid] = Technique(name, parent, tuple(sorted(allowed)))
    return Catalog(tactics, techniques)


def _attack(doc: dict, version: str) -> Catalog:
    objects = [x for x in doc["objects"] if not x.get("revoked") and not x.get("x_mitre_deprecated")]
    releases = [(x["name"], x["x_mitre_version"]) for x in objects if x["type"] == "x-mitre-collection"]
    if releases != [("Enterprise ATT&CK", version)]:
        raise ValueError(f"Expected Enterprise ATT&CK {version}, found {releases}")

    def external_id(obj):
        for ref in obj["external_references"]:
            if ref["source_name"] == "mitre-attack" and "external_id" in ref:
                return ref["external_id"]
        raise ValueError(f"Missing MITRE ID for {obj['name']}")

    phases = [x for x in objects if x["type"] == "x-mitre-tactic"]
    tactics = {external_id(x): x["name"] for x in phases}
    by_shortname = {x["x_mitre_shortname"]: external_id(x) for x in phases}
    names, links = {}, {}
    for obj in objects:
        if obj["type"] == "attack-pattern":
            tid = external_id(obj)
            names[tid] = obj["name"]
            links[tid] = {by_shortname[p["phase_name"]] for p in obj.get("kill_chain_phases", [])
                          if p["kill_chain_name"] == "mitre-attack"}
    return _catalog(tactics, names, links)


def _atlas(doc: dict, version: str) -> Catalog:
    collection = doc["collection"]
    if collection["name"] != "ATLAS" or collection["version"] != version:
        raise ValueError(f"Expected ATLAS {version}, found {collection['name']} {collection['version']}")

    def active(kind):
        return {k: v["name"] for k, v in doc[kind].items() if not v.get("deprecated") and not v.get("revoked")}

    names = active("techniques")
    links = {k: {r["target"] for r in doc["relationships"].get(k, {}).get("achieves", [])} for k in names}
    return _catalog(active("tactics"), names, links)


def _csv(header, rows) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(sorted(rows))
    return buf.getvalue().encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate pinned MITRE catalogs from local release files.")
    parser.add_argument("--attack", type=Path, help="Enterprise ATT&CK STIX JSON")
    parser.add_argument("--atlas", type=Path, help="ATLAS v6 YAML")
    parser.add_argument("--check", action="store_true", help="Fail on drift without writing files")
    args = parser.parse_args(argv)
    if not args.attack and not args.atlas:
        parser.error("supply --attack, --atlas or both")

    releases = json.loads((MITRE_DIR / "releases.json").read_text(encoding="utf-8"))
    outputs = {}
    for framework, path in (("attack", args.attack), ("atlas", args.atlas)):
        if not path:
            continue
        release = releases[framework]
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != release["sha256"]:
            parser.error(f"{path} does not match pinned {framework} {release['version']}. See {release['url']}")
        if framework == "attack":
            catalog = _attack(json.loads(data), release["version"])
        else:
            catalog = _atlas(yaml.safe_load(data), release["version"])
        outputs[MITRE_DIR / f"{framework}-tactics.csv"] = _csv(("id", "name"), catalog.tactics.items())
        outputs[MITRE_DIR / f"{framework}-techniques.csv"] = _csv(
            ("id", "name", "parent", "tactics"),
            ((tid, t.name, t.parent, " ".join(t.tactics)) for tid, t in catalog.techniques.items()),
        )

    stale = [path for path, data in outputs.items() if not path.exists() or path.read_bytes() != data]
    if args.check:
        for path in stale:
            print(f"Out of date: {path.name}")
        return int(bool(stale))
    for path in stale:
        path.write_bytes(outputs[path])
    get_catalog.cache_clear()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
