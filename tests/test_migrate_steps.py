from copy import deepcopy

import pytest

from acr import io
from acr.migrate import steps_v2


V1 = """id: C001
title: Example
kind: incident
ai:
  role: attacker_operated_agent
  safeguard_bypass: {value: [pretext], sources: [S001]}
outcome: {summary: Mixed results}
techniques:
  - {id: T1190, performed_by: ai, note: First observation, sources: [S001]}
  - {id: T1190, performed_by: human, sources: [S002, S001]}
  - id: AML.T0054
    note: |-
      An investigator’s note
      with two lines.
sources:
  - {ref: S001, role: primary}
  - {ref: S002}
"""


def test_migration_preserves_order_repeats_and_evidence():
    raw = io.loads(V1)
    original = deepcopy(raw)
    upgraded = steps_v2.upgrade(raw)
    assert raw == original
    assert upgraded == steps_v2.upgrade(dict(raw, schema_version=1))
    assert upgraded == steps_v2.upgrade(upgraded)
    assert upgraded.pop("schema_version") == 2
    assert upgraded.pop("steps") == [
        {"id": "step-001", "techniques": ["T1190"], "performed_by": "ai",
         "note": "First observation", "sources": ["S001"]},
        {"id": "step-002", "techniques": ["T1190"], "performed_by": "human", "sources": ["S002", "S001"]},
        {"id": "step-003", "techniques": ["AML.T0054"], "note": "An investigator’s note\nwith two lines."},
    ]
    original.pop("techniques")
    assert upgraded == original


@pytest.mark.parametrize("record", [
    {"steps": [], "techniques": []},
    {"steps": [], "schema_version": 1},
    {"techniques": [], "schema_version": 2},
    {"schema_version": 3},
    {"schema_version": True},
    {"techniques": {}},
    {"techniques": [{"performed_by": "ai"}]},
    {"techniques": [{"id": "T1190", "outcome": "failed"}]},
])
def test_rejects_ambiguous_or_invalid_legacy_shapes(record):
    with pytest.raises(ValueError):
        steps_v2.upgrade(record)


def test_cli_subset_and_second_pass(tmp_path):
    folder = tmp_path / "incidents"
    folder.mkdir()
    first = folder / "C001.yaml"
    second = folder / "C002.yaml"
    first.write_text(V1)
    second.write_text(V1.replace("C001", "C002"))
    args = ["--data-dir", str(tmp_path)]
    assert steps_v2.main([*args, "--check"]) == 1
    assert first.read_text() == V1
    assert steps_v2.main([*args, "--write", "C001"]) == 0
    assert second.read_text() == V1.replace("C001", "C002")
    migrated = first.read_text()
    assert migrated.splitlines()[0] == "# yaml-language-server: $schema=../../schema/incident.schema.json"
    raw = io.loads(migrated)
    expected = steps_v2.upgrade(io.loads(V1))
    expected.pop("schema_version")  # canonical writer omits the default
    assert raw == expected
    assert steps_v2.main([*args, "--check", "C001"]) == 0
    assert steps_v2.migrate(tmp_path, write=True) == steps_v2.Counts(records=2, entries=3, changed=1)
    assert steps_v2.main([*args, "--check"]) == 0
    assert first.read_text() == migrated


def test_unchanged_records_and_existing_step_ids(tmp_path):
    folder = tmp_path / "incidents"
    folder.mkdir()
    no_steps = V1.split("techniques:")[0] + "sources:\n  - {ref: S001, role: primary}\n"
    (folder / "C001.yaml").write_text(no_steps)
    (folder / "C002.yaml").write_text("schema_version: 1\n" + no_steps.replace("C001", "C002"))
    current = "schema_version: 2\n" + no_steps.replace("C001", "C003") + "steps: [{id: step-090, techniques: [T1190]}]\n"
    (folder / "C003.yaml").write_text(current)
    assert steps_v2.migrate(tmp_path, write=True) == steps_v2.Counts(records=3, entries=0, changed=1)
    assert (folder / "C001.yaml").read_text() == no_steps
    assert "schema_version" not in io.read_raw(folder / "C002.yaml")
    assert (folder / "C003.yaml").read_text() == current


@pytest.mark.parametrize(("old", "bad"), [
    ("T1190", "bad-id"), ("T1190", "T1562"), ("AML.T0054", "AML.T0056"),
    ("[S002, S001]", "[S003, S001]"),
])
def test_entire_batch_checked_before_writing(tmp_path, old, bad):
    folder = tmp_path / "incidents"
    folder.mkdir()
    first = folder / "C001.yaml"
    first.write_text(V1)
    args = ["--data-dir", str(tmp_path), "--write"]
    assert steps_v2.main([*args, "C001", "C002"]) == 2
    assert first.read_text() == V1
    (folder / "C002.yaml").write_text(V1.replace("C001", "C002").replace(old, bad))
    assert steps_v2.main(args) == 2
    assert first.read_text() == V1


@pytest.mark.parametrize("original", ["First observation", "Mixed results"])
def test_evidence_or_unrelated_changes_fail_reconciliation(tmp_path, monkeypatch, original):
    path = tmp_path / "incidents" / "C001.yaml"
    path.parent.mkdir()
    path.write_text(V1)
    dump = io.dumps
    monkeypatch.setattr(io, "dumps", lambda *args: dump(*args).replace(original, "Changed"))
    with pytest.raises(ValueError, match="migration changed"):
        steps_v2.migrate(tmp_path, write=True)
    assert path.read_text() == V1
