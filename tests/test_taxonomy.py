import hashlib
import json

import pytest

from acr import taxonomy


def test_pinned_catalog():
    catalog = taxonomy.get_catalog()
    assert len(catalog.techniques) == 706 + 235
    assert len(catalog.tactics) == 15 + 16
    assert catalog.tactics["TA0005"] == "Stealth"
    assert catalog.tactics["TA0112"] == "Defense Impairment"
    assert not {"T1562", "AML.T0056", "AML.T0058", "T9999"} & catalog.techniques.keys()
    assert catalog.techniques["T1059.006"].name == "Command and Scripting Interpreter: Python"
    assert catalog.techniques["AML.T0051.000"].name == "LLM Prompt Injection: Direct"
    assert catalog.techniques["AML.T0054"].tactics == ("AML.TA0007", "AML.TA0012")
    for tid, technique in catalog.techniques.items():
        assert technique.tactics and set(technique.tactics) <= catalog.tactics.keys()
        assert all(t.startswith("AML.") == tid.startswith("AML.") for t in technique.tactics)
        if technique.parent:
            assert technique.name.startswith(catalog.techniques[technique.parent].name + ": ")


def _enterprise():
    def entry(tid, name, **extra):
        return {"type": "attack-pattern", "name": name, **extra,
                "external_references": [{"source_name": "mitre-attack", "external_id": tid}]}

    return {"objects": [
        {"type": "x-mitre-collection", "name": "Enterprise ATT&CK", "x_mitre_version": "20.1"},
        entry("TA0001", "Initial Access", type="x-mitre-tactic", x_mitre_shortname="initial-access"),
        entry("T0001", "Parent", kill_chain_phases=[{"kill_chain_name": "mitre-attack", "phase_name": "initial-access"}]),
        entry("T0001.001", "Child"),
        entry("T0002", "Retired", revoked=True),
        entry("T0003", "Deprecated", x_mitre_deprecated=True),
    ]}


def _atlas():
    return {
        "collection": {"name": "ATLAS", "version": "2026.11"},
        "tactics": {"AML.TA0000": {"name": "AI Model Access"}, "AML.TA0005": {"name": "Execution"}},
        "techniques": {"AML.T0001": {"name": "Parent"}, "AML.T0001.000": {"name": "Child"},
                       "AML.T0001.001": {"name": "Other"}, "AML.T0002": {"name": "Old", "deprecated": True}},
        "relationships": {
            "AML.T0001": {"achieves": [{"target": "AML.TA0000"}]},
            "AML.T0001.001": {"achieves": [{"target": "AML.TA0005"}]},
        },
    }


def test_attack_active_and_atlas_tactic_inheritance():
    enterprise = taxonomy._attack(_enterprise(), "20.1")
    assert set(enterprise.techniques) == {"T0001", "T0001.001"}
    assert enterprise.techniques["T0001.001"].tactics == ("TA0001",)
    atlas = taxonomy._atlas(_atlas(), "2026.11")
    assert "AML.T0002" not in atlas.techniques
    assert atlas.techniques["AML.T0001.000"].tactics == ("AML.TA0000",)
    assert atlas.techniques["AML.T0001.001"].tactics == ("AML.TA0005",)


def test_invalid_release_or_relationship():
    with pytest.raises(ValueError, match="Expected Enterprise"):
        taxonomy._attack(_enterprise(), "1.0")
    with pytest.raises(ValueError, match="Expected ATLAS"):
        taxonomy._atlas(_atlas(), "2025.01")
    doc = _atlas()
    doc["relationships"]["AML.T0001"]["achieves"][0]["target"] = "AML.TA9999"
    with pytest.raises(ValueError, match="unknown tactics"):
        taxonomy._atlas(doc, "2026.11")
    doc = _atlas()
    del doc["techniques"]["AML.T0001"]
    with pytest.raises(ValueError, match="missing parent"):
        taxonomy._atlas(doc, "2026.11")


def test_offline_refresh_check_and_digest_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(taxonomy, "MITRE_DIR", tmp_path)
    args, releases = [], {}
    for key, doc, version in [("attack", _enterprise(), "20.1"), ("atlas", _atlas(), "2026.11")]:
        src = tmp_path / key
        src.write_text(json.dumps(doc), encoding="utf-8")
        releases[key] = {"version": version, "url": "test", "sha256": hashlib.sha256(src.read_bytes()).hexdigest()}
        args += ["--" + key, str(src)]
    (tmp_path / "releases.json").write_text(json.dumps(releases), encoding="utf-8")
    assert taxonomy.main(args) == 0
    assert taxonomy.main([*args, "--check"]) == 0
    dest = tmp_path / "atlas-techniques.csv"
    expected = dest.read_bytes()
    assert b"Parent: Child" in expected
    dest.write_bytes(b"stale")
    assert taxonomy.main([*args, "--check"]) == 1
    assert dest.read_bytes() == b"stale"
    assert taxonomy.main(["--atlas", str(tmp_path / "atlas")]) == 0
    assert dest.read_bytes() == expected
    (tmp_path / "atlas").write_bytes(b"changed")
    with pytest.raises(SystemExit):
        taxonomy.main(args)
    assert dest.read_bytes() == expected
