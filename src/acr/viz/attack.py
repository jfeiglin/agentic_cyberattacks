"""Names of the MITRE ATT&CK and ATLAS techniques the register uses, cached as a small CSV.

Refresh with ``acr viz --refresh-attack-names <enterprise-attack.json>``, using MITRE's
STIX bundle (github.com/mitre-attack/attack-stix-data, enterprise-attack/enterprise-attack.json).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .tables import ATTACK_NAMES

SOURCE = "MITRE ATT&CK Enterprise (attack-stix-data)"


def refresh_attack_names(bundle: Path, ids: set[str], out: Path = ATTACK_NAMES) -> int:
    """Refresh Enterprise names and retain the ATLAS labels still in use."""
    doc = json.loads(Path(bundle).read_text(encoding="utf-8"))
    names: dict[str, str] = {}
    # MITRE publishes ATLAS separately from the Enterprise STIX bundle.
    if out.exists():
        with out.open(encoding="utf-8") as f:
            names.update((r["id"], r["name"]) for r in csv.DictReader(f) if r["id"].startswith("AML."))
    for obj in doc.get("objects", []):
        if obj.get("type") != "attack-pattern" or obj.get("revoked") or obj.get("x_mitre_deprecated"):
            continue
        for ref in obj.get("external_references", []):
            if ref.get("source_name") == "mitre-attack" and ref.get("external_id"):
                names[ref["external_id"]] = obj["name"]
    # Sub-techniques read better with their parent's name in front.
    rows = []
    for tid in sorted(ids):
        name = names.get(tid)
        if name is None:
            continue
        if "." in tid and tid.split(".")[0] in names:
            name = f"{names[tid.split('.')[0]]}: {name}"
        rows.append({"id": tid, "name": name})
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return len(rows)
