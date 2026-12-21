"""Controlled vocabularies, loaded from schema/vocab/*.yaml.

Each vocabulary file has a ``values`` list of entries with an ``id``, a ``label``,
an optional ``description`` and optional extra attributes (e.g. ``additive`` on ``kind``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import AfterValidator, WithJsonSchema

from .paths import VOCAB_DIR


@dataclass(frozen=True)
class Entry:
    id: str
    label: str
    description: str = ""
    extra: dict[str, Any] = field(default_factory=dict, hash=False, compare=False)


@dataclass(frozen=True)
class Vocabulary:
    name: str
    description: str
    entries: tuple[Entry, ...]

    @property
    def ids(self) -> list[str]:
        return [e.id for e in self.entries]

    def get(self, id_: str) -> Entry:
        for e in self.entries:
            if e.id == id_:
                return e
        raise KeyError(f"{id_!r} is not in vocabulary {self.name!r}")


def _load_file(path: Path) -> Vocabulary:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = []
    for raw in doc["values"]:
        raw = dict(raw)
        entries.append(
            Entry(
                id=raw.pop("id"),
                label=raw.pop("label"),
                description=raw.pop("description", ""),
                extra=raw,
            )
        )
    ids = [e.id for e in entries]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate ids in {path}")
    return Vocabulary(doc["name"], doc.get("description", ""), tuple(entries))


@lru_cache(maxsize=None)
def load(name: str) -> Vocabulary:
    path = VOCAB_DIR / f"{name}.yaml"
    if not path.exists():
        raise KeyError(f"no vocabulary file {path}")
    vocab = _load_file(path)
    if vocab.name != name:
        raise ValueError(f"{path} declares name {vocab.name!r}")
    return vocab


def all_vocabularies() -> dict[str, Vocabulary]:
    return {p.stem: load(p.stem) for p in sorted(VOCAB_DIR.glob("*.yaml"))}


def term(name: str, *, categories: tuple[str, ...] = ()):
    """A str field restricted to vocabulary ids, optionally within named categories.

    The model validator and the JSON Schema enum use the same allowed ids.
    """
    vocab = load(name)
    ids = [e.id for e in vocab.entries if not categories or e.extra.get("category") in categories]

    def check(value: str) -> str:
        if value not in ids:
            raise ValueError(f"{value!r} is not a valid {name} (allowed: {', '.join(ids)})")
        return value

    schema = {"type": "string", "enum": ids, "description": f"Vocabulary: {name}"}
    return Annotated[str, AfterValidator(check), WithJsonSchema(schema)]
