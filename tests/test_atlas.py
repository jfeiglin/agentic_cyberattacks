"""The interactive site is a public projection of the validated register."""

import json
import re

import pytest

from acr import cli, validate
from acr.build.tables import all_tables
from acr.models import Actor, Harness, Incident, Model, Organization, Source
from acr.viz.atlas import atlas_data

STAMP = ("123abcd", "2026-08-01")


@pytest.fixture
def dataset():
    ds = validate.Dataset()
    ds.objects["actor"]["group"] = Actor(id="group", name="Group", aliases=[{"name": "Cluster"}])
    ds.objects["organization"]["firm"] = Organization(id="firm", name="Firm", aliases=["Old; Name"], sector=["retail"])
    ds.objects["harness"]["agent"] = Harness(id="agent", name="Agent", aliases=["Bot"], category="agent_platform")
    ds.objects["model"] = {
        "family": Model(id="family", name="Family", level="family"),
        "model": Model(id="model", name="Model", level="model", parent="family", identifiers=["model-v1"]),
        "comparison": Model(id="comparison", name="Comparison", level="family"),
    }
    for ref in ("S001", "S002", "S003"):
        ds.objects["source"][ref] = Source(id=ref, url=f"https://example.org/{ref}", published="2026-06")
    ds.objects["incident"]["C001"] = Incident(
        id="C001", schema_version=2, title="Example", kind="campaign", parent="C003",
        dates={"activity": {"start": "2025", "end": "2026-04", "note": "Approximate."},
               "disclosed": "2026-06-03", "note": "Later disclosure."},
        ai={"role": "attacker_operated_agent",
            "harnesses": [{"ref": "agent", "status": "reported", "source_confidence": "confirmed", "sources": ["S001"]}],
            "models": [{"ref": "comparison", "basis": "tool_prevalence"},
                       {"ref": "model", "status": "inferred", "confidence": "low", "basis": "timeline",
                        "alternative": True, "role": "worker", "sources": ["S002"], "note": "Candidate."}]},
        actor={"refs": ["group"], "label": "Local label", "attribution": "Cited by the report.",
               "infrastructure_countries": ["USA"], "origin": {"value": ["GBR", "europe"], "sources": ["S001"]}},
        victims=[{"org": "firm", "role": "downstream"}, {"description": "An unnamed organization"}],
        victim_countries={"value": ["XKX"], "regions": ["asia"], "status": "reported", "sources": ["S002"]},
        steps=[{"id": f"step-{k:03}", "note": "Step detail.", "outcome": "blocked", "outcome_status": "reported",
                "sources": ["S001"]} for k in (1, 2)],
        relationships=[{"type": "possible_overlap", "record": "C002", "note": "Check.", "sources": ["S002"]},
                       {"type": "follow_up_of", "record": "C003", "sources": ["S003"]}],
        sources=[{"ref": "S001", "role": "primary", "section": "Page 2"}],
    )
    ds.objects["incident"]["C002"] = Incident(
        id="C002", schema_version=2, title="Child", status="disputed", kind="incident", parent="C001",
        ai={"role": "unconfirmed"}, actor={"label": "Local label"},
    )
    ds.objects["incident"]["C003"] = Incident(
        id="C003", schema_version=2, title="Private", status="draft", kind="campaign",
        ai={"role": "unconfirmed"}, sources=[{"ref": "S003", "role": "primary"}],
    )
    assert validate.reference_errors(ds) == []
    return ds


def test_public_records_keep_precision_and_boundaries(dataset):
    data = atlas_data(dataset, all_tables(dataset), {}, STAMP)
    root, child = data["records"]
    assert root["id"] == root["operation"] == child["operation"] == child["parent"] == "C001"
    assert "parent" not in root
    assert root["related"] == [{"type": "possible_overlap", "record": "C002", "note": "Check.", "sources": ["S002"]}]
    assert root["sources"] == [{"id": "S001", "role": "primary", "section": "Page 2"}]
    assert set(data["sources"]) == {"S001", "S002"}
    assert data["sources"]["S002"]["published"] == "2026-06"
    assert (root["start"], root["end"], root["disclosed"]) == ("2025", "2026-04", "2026-06-03")
    assert root["dateNote"] == "Approximate. Later disclosure."
    assert root["origins"] == ["GBR"] and root["countries"] == ["XKX"] and root["regions"] == ["Asia"]
    assert root["countryEvidence"] == {"status": "reported", "sources": ["S002"]}
    assert root["originEvidence"] == {"sources": ["S001"]}
    assert root["outcomes"] == ["blocked"] and child["outcomes"] == ["unknown"]
    assert "disclosed" not in child
    assert data["labels"]["outcome"]["unknown"] == "Unknown"
    assert data["countries"] == {"GBR": "United Kingdom", "XKX": "Kosovo"}
    assert data["iso2"] == {"GBR": "GB", "XKX": "XK"}
    assert all(hidden not in json.dumps(data) for hidden in ("C003", "S003", "Private", "Step detail."))


def test_involvement_confidence_is_separate_from_tool_confidence(dataset):
    ai = dataset.objects["incident"]["C001"].ai
    ai.involvement_confidence = "low"
    ai.evidence = "The investigator found the tool but could only speculate about its use."
    root, child = atlas_data(dataset, all_tables(dataset), {}, STAMP)["records"]
    assert root["aiInvolvementConfidence"] == "low"
    assert "aiInvolvementConfidence" not in child
    assert next(link for link in root["links"] if link["type"] == "harness")["source_confidence"] == "confirmed"


def test_graph_preserves_case_specific_evidence(dataset):
    data = atlas_data(dataset, all_tables(dataset), {}, STAMP)
    root, child = data["records"]
    assert root["actor"] == child["actor"] == "Local label" and child["links"] == []
    assert root["victims"] == ["Firm", "An unnamed organization"] and root["sectors"] == ["retail"]
    links = {link["type"]: link for link in root["links"]}
    assert {link["id"] for link in root["links"]} == {"group", "agent", "model", "firm"}
    assert links["actor"]["note"] == "Cited by the report."
    assert links["org"]["role"] == "downstream"
    assert links["harness"]["source_confidence"] == "confirmed"
    assert links["model"] == {"type": "model", "id": "model", "status": "inferred", "confidence": "low",
                              "basis": "timeline", "alternative": True, "role": "worker", "sources": ["S002"],
                              "note": "Candidate."}
    entities = data["entities"]
    assert entities["actor"]["group"]["aliases"] == ["Cluster"]
    assert entities["org"]["firm"]["aliases"] == ["Old; Name"]
    assert entities["harness"]["agent"]["aliases"] == ["Bot"]
    assert entities["model"]["model"] == {"name": "Model", "aliases": ["model-v1"], "family": "family"}
    assert set(entities["model"]) == {"model", "family"}


def test_site_data_cli_preserves_gallery_and_exports_complete_map(dataset, tmp_path, monkeypatch):
    pytest.importorskip("geopandas")
    pytest.importorskip("matplotlib")
    from acr.viz import output

    def gallery(tables, out, only, stamp):
        assert only is None and stamp == STAMP
        (out / "index.html").write_text("gallery")
        return []

    monkeypatch.setattr(validate, "validate", lambda check_format: (dataset, []))
    monkeypatch.setattr(output, "git_stamp", lambda: STAMP)
    monkeypatch.setattr(output, "render_all", gallery)
    args = ["viz", "--out", str(tmp_path)]
    assert cli.main(args) == 0
    assert not list(tmp_path.glob("*.json"))
    assert cli.main([*args, "--site-data"]) == 0
    assert (tmp_path / "index.html").read_text() == "gallery"
    atlas = json.loads((tmp_path / "atlas.json").read_text())
    world = json.loads((tmp_path / "world.json").read_text())
    assert (atlas["commit"], atlas["date"]) == STAMP
    assert world["width"] == 1200 and 500 < world["height"] < 600
    shapes = {s["id"]: s for s in world["shapes"]}
    assert len(shapes) == len(world["shapes"]) > 200
    assert set(shapes) == set(atlas["countries"])
    assert "KOS" not in shapes and shapes["XKX"]["small"] and not shapes["USA"]["small"]
    assert atlas["countries"]["USA"] == "United States"  # no record names the US as victim or origin
    assert 200 < shapes["USA"]["x"] < 400  # continental US
    assert shapes["ZAF"]["path"].count("M") > 1
    for s in shapes.values():
        assert 0 <= s["x"] <= world["width"] and 0 <= s["y"] <= world["height"]
        assert re.fullmatch(r"(?:M\d+\.\d{2},\d+\.\d{2}(?:L\d+\.\d{2},\d+\.\d{2}){2,}Z)+", s["path"])


def test_site_data_requires_full_gallery():
    with pytest.raises(SystemExit) as exc:
        cli.main(["viz", "--only", "victim-countries", "--site-data"])
    assert exc.value.code == 2
