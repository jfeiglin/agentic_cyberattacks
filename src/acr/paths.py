"""Repository paths."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
SCHEMA_DIR = ROOT / "schema"
VOCAB_DIR = SCHEMA_DIR / "vocab"
BUILD_DIR = ROOT / "build"

ENTITY_DIRS = {
    "incident": "incidents",
    "organization": "organizations",
    "actor": "actors",
    "harness": "harnesses",
    "model": "models",
    "source": "sources",
    "lead": "leads",
}
