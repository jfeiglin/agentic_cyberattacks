"""Load and dump records in the canonical YAML format.

Canonical format:
- first line is a yaml-language-server modeline pointing at the JSON Schema;
- keys in schema field order; fields equal to their schema default are omitted
  (so an omitted ``autonomy`` means ``unknown``), as are empty lists and objects;
- multi-line strings use literal blocks; single-line strings are never wrapped.

Reading follows YAML 1.2 for plain scalars: only true/false are booleans and dates stay
strings, so contributors can write ``start: 2026-09-18``, ``confidentiality: yes`` or the
language code ``no`` without quotes.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from .paths import DATA_DIR, ENTITY_DIRS, SCHEMA_DIR

MODELINE = "# yaml-language-server: $schema={path}\n"


_BOOL = "tag:yaml.org,2002:bool"
_TIMESTAMP = "tag:yaml.org,2002:timestamp"


def _without(resolvers: dict, tags: set[str]) -> dict:
    return {ch: [(t, rx) for t, rx in lst if t not in tags] for ch, lst in resolvers.items()}


class _Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        # A repeated key could silently replace a version, claim or evidence list.
        mapping = super().construct_mapping(node, deep=deep)
        if len(mapping) != len(node.value):
            raise yaml.constructor.ConstructorError(
                "while reading a record", node.start_mark, "duplicate YAML key", node.end_mark
            )
        return mapping


_Loader.yaml_implicit_resolvers = _without(yaml.SafeLoader.yaml_implicit_resolvers, {_BOOL, _TIMESTAMP})
_Loader.add_implicit_resolver(_BOOL, re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF"))


def loads(text: str) -> Any:
    return yaml.load(text, Loader=_Loader)


class _Dumper(yaml.SafeDumper):
    def increase_indent(self, flow=False, indentless=False):  # indent list items under their key
        return super().increase_indent(flow, False)


def _str_representer(dumper: yaml.SafeDumper, value: str):
    if "\n" in value:
        lines = value.split("\n")
        if not any(line != line.rstrip() for line in lines) and "\t" not in value:
            return dumper.represent_scalar("tag:yaml.org,2002:str", value, style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", value)


_Dumper.add_representer(str, _str_representer)

_CODE = re.compile(r"^[A-Za-z0-9_.:-]+$")


def _list_representer(dumper: yaml.SafeDumper, value: list):
    """Lists of ids, codes and numbers go on one line: ``sources: [S001, S002]``."""
    flow = bool(value) and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) or isinstance(v, str) and _CODE.match(v) for v in value
    )
    return dumper.represent_sequence("tag:yaml.org,2002:seq", value, flow_style=flow)


_Dumper.add_representer(list, _list_representer)
# Dates are written bare. YAML 1.1 booleans (yes, no, on, off) stay quoted for other readers.
_Dumper.yaml_implicit_resolvers = _without(yaml.SafeDumper.yaml_implicit_resolvers, {_TIMESTAMP})


# In assessments and links the value or ref comes first and the provenance fields last.
_FRONT = ("id", "value", "ref")
_BACK = ("status", "source_confidence", "confidence", "by", "sources", "note", "checked")


def _order(d: dict) -> dict:
    if "value" not in d and "ref" not in d:
        return d
    keys = [k for k in _FRONT if k in d]
    keys += [k for k in d if k not in _FRONT and k not in _BACK]
    keys += [k for k in _BACK if k in d]
    return {k: d[k] for k in keys}


def _prune(value: Any) -> Any:
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            v = _prune(v)
            if v is None or v == [] or v == {}:
                continue
            out[k] = v
        return _order(out)
    if isinstance(value, list):
        return [_prune(v) for v in value]
    return value


def to_data(obj: BaseModel) -> dict[str, Any]:
    return _prune(obj.model_dump(mode="json", exclude_defaults=True))


def dumps(obj: BaseModel, kind: str, path: Path | None = None) -> str:
    body = yaml.dump(
        to_data(obj),
        Dumper=_Dumper,
        sort_keys=False,
        allow_unicode=True,
        width=10**9,
        default_flow_style=False,
    )
    schema = SCHEMA_DIR / f"{kind}.schema.json"
    if path is not None:
        rel = os.path.relpath(schema, Path(path).parent)
    else:
        rel = f"../../schema/{kind}.schema.json"
    return MODELINE.format(path=rel) + body


def record_path(kind: str, obj: BaseModel, data_dir: Path = DATA_DIR) -> Path:
    base = data_dir / ENTITY_DIRS[kind]
    if kind == "model":
        folder = getattr(obj, "developer", None) or "unknown-developer"
        return base / folder / f"{obj.id}.yaml"
    return base / f"{obj.id}.yaml"


def write(obj: BaseModel, kind: str, data_dir: Path = DATA_DIR, path: Path | None = None) -> Path:
    path = path or record_path(kind, obj, data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(obj, kind, path), encoding="utf-8")
    return path


def read_raw(path: Path) -> Any:
    return loads(Path(path).read_text(encoding="utf-8"))


def iter_files(kind: str, data_dir: Path = DATA_DIR) -> Iterator[Path]:
    base = data_dir / ENTITY_DIRS[kind]
    if not base.exists():
        return iter(())
    return iter(sorted(base.rglob("*.yaml")))
