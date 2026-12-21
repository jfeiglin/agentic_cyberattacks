import csv
import sqlite3

from acr import io
from acr.build.export import build
from acr.build.tables import all_tables
from acr.lint import lint
from acr.models import Incident, Source
from acr.validate import load

from test_validate import make_dataset


def add_child(data, cid: str, parent: str, countries: list[str], confidentiality: str) -> None:
    base = Incident.model_validate(io.loads((data / "incidents/C999.yaml").read_text()))
    outcome = base.outcome.model_copy(
        update={"veris": base.outcome.veris.model_copy(
            update={"confidentiality": base.outcome.veris.confidentiality.model_copy(update={"value": confidentiality})})}
    )
    child = base.model_copy(
        update={"id": cid, "parent": parent, "outcome": outcome,
                "victim_countries": base.victim_countries.model_copy(update={"value": countries})}
    )
    io.write(child, "incident", data)


def test_build_rolls_children_into_operations(tmp_path):
    data = make_dataset(tmp_path)
    add_child(data, "C1000", "C999", ["USA"], "unknown")
    add_child(data, "C1001", "C1000", ["GBR", "FRA"], "yes")
    out = tmp_path / "build"
    tables = build(load(data), out)

    assert [r["operation"] for r in tables["incidents"]] == ["C999", "C999", "C999"]
    (op,) = tables["operations"]
    assert op["records"] == 3
    assert op["victim_countries"] == "FRA; GBR; USA"
    assert op["confidentiality"] == "yes"  # the strongest outcome in the operation

    with (out / "csv/operations.csv").open() as f:
        assert next(csv.DictReader(f))["operation"] == "C999"
    con = sqlite3.connect(out / "register.sqlite")
    assert con.execute("select count(*) from incident_countries").fetchone()[0] == 4
    assert con.execute("select technique from incident_techniques where performed_by = 'ai'").fetchall() == [("T1190",)] * 3
    assert (out / "register.xlsx").stat().st_size > 0
    assert "Records: 3" in (out / "summary.md").read_text()


def test_export_keeps_link_evidence_and_versions(tmp_path):
    from acr.build.tables import JOIN_COLUMNS
    from acr.models.incident import HarnessLink, ModelLink

    ds = load(make_dataset(tmp_path))
    ai = ds.objects["incident"]["C999"].ai
    ai.harnesses = [HarnessLink(ref="artex", version="1.2", status="reported", sources=["S001"])]
    ai.models = [ModelLink(ref="deepseek", reported_as="DeepSeek", status="reported", sources=["S001"])]
    ds.objects["incident"]["C999"].techniques[0].sources = ["S001"]
    tables = all_tables(ds)
    for name in ("incident_models", "incident_harnesses", "incident_phases", "incident_techniques"):
        assert list(tables[name][0]) == JOIN_COLUMNS[name]
        assert any(row["sources"] == "S001" for row in tables[name])
    assert tables["incident_harnesses"][0]["version"] == "1.2"
    assert tables["incident_models"][0]["reported_as"] == "DeepSeek"


def test_safeguard_evidence_survives_export_without_a_method(tmp_path):
    import pytest

    from acr.models.incident import SafeguardBypass

    ds = load(make_dataset(tmp_path))
    ai = ds.objects["incident"]["C999"].ai
    ai.safeguard_bypass = SafeguardBypass(
        status="reported", source_confidence="assessed", by="Incident responder", sources=["S001"],
        note="The service refused the request.", checked="2026-12-21", attempted_only=["pretext"],
    )
    row = all_tables(ds)["incidents"][0]
    assert row["safeguard_bypass"] == ""
    assert row["safeguard_bypass_attempted_only"] == "pretext"
    assert row["safeguard_bypass_status"] == "reported"
    assert row["safeguard_bypass_by"] == "Incident responder"
    assert row["safeguard_bypass_source_confidence"] == "assessed"
    assert row["safeguard_bypass_sources"] == "S001"
    assert row["safeguard_bypass_note"] == "The service refused the request."
    assert row["safeguard_bypass_checked"] == "2026-12-21"
    ai.safeguard_bypass = SafeguardBypass(
        value=["model_switching", "modified_client"], status="inferred", confidence="medium", sources=["S001"]
    )
    row = all_tables(ds)["incidents"][0]
    assert row["safeguard_bypass"] == "model_switching; modified_client"
    assert row["safeguard_bypass_confidence"] == "medium"
    assert row["safeguard_bypass_source_confidence"] is None
    for invalid in ({"value": ["pretext"], "attempted_only": ["pretext"]}, {"attempted_only": ["none_needed"]}):
        with pytest.raises(ValueError, match="attempted_only"):
            SafeguardBypass(**invalid, note="Refusal.", sources=["S001"])
    with pytest.raises(ValueError, match="sources and a note"):
        SafeguardBypass(attempted_only=["pretext"])


def test_lint_flags_soft_problems(tmp_path):
    data = make_dataset(tmp_path)
    io.write(Source(id="S002", url="https://www.example.org/report/"), "source", data)
    rules = {w.rule for w in lint(load(data))}
    assert "duplicate-source-url" in rules  # same URL as S001 apart from www and the slash
    assert "unreferenced" in rules  # the deepseek model and S002 are cited by no record


def test_new_scaffolds_next_ids(tmp_path):
    import pytest

    from acr.new import scaffold

    data = make_dataset(tmp_path)
    ds = load(data)
    assert scaffold(ds, "incident", source="S001", data_dir=data).name == "C1000.yaml"
    assert scaffold(ds, "source", url="https://example.org/other", data_dir=data).name == "S002.yaml"
    with pytest.raises(ValueError, match="already source S001"):
        scaffold(ds, "source", url="https://www.example.org/report/", data_dir=data)


def test_possible_duplicate_respects_distinct_from(tmp_path):
    data = make_dataset(tmp_path)
    base = Incident.model_validate(io.loads((data / "incidents/C999.yaml").read_text()))
    victim = {"org": "acme", "description": "A company"}
    for cid in ("C1000", "C1001"):
        io.write(Incident.model_validate({**io.to_data(base), "id": cid, "victims": [victim]}), "incident", data)
    assert "possible-duplicate" in {w.rule for w in lint(load(data))}

    other = Incident.model_validate({**io.to_data(base), "id": "C1001", "victims": [victim],
                                     "relationships": [{"type": "distinct_from", "record": "C1000"}]})
    io.write(other, "incident", data)
    assert "possible-duplicate" not in {w.rule for w in lint(load(data))}


def test_victim_sector_falls_back_to_the_organization(tmp_path):
    from acr.models import Organization
    from acr.validate import load
    data = make_dataset(tmp_path)
    io.write(Organization(id="acme-bank", name="Acme Bank", sector=["finance_insurance"],
                          sector_detail="Regional bank"), "organization", data)
    path = data / "incidents/C999.yaml"
    raw = io.loads(path.read_text())
    raw["victims"] = [{"org": "acme-bank"},
                      {"description": "A hosting firm", "sector": ["software_it"], "sector_detail": "Web hosting"}]
    io.write(Incident.model_validate(raw), "incident", data, path)
    t = all_tables(load(data))
    v = {(r["sector"], r["sector_from"], r["sector_detail"]) for r in t["incident_victims"]}
    assert v == {("finance_insurance", "organization", "Regional bank"), ("software_it", "victim", "Web hosting")}
    assert [r["sector"] for r in t["incident_sectors"]] == ["finance_insurance", "software_it"]
    assert t["incidents"][0]["victim_sectors"] == "finance_insurance; software_it"
