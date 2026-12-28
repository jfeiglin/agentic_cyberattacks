import csv
import sqlite3

from openpyxl import load_workbook

from acr import io
from acr.build.export import build
from acr.build.tables import JOIN_COLUMNS, all_tables
from acr.lint import lint
from acr.models import Incident, Source
from acr.models.incident import Safeguards, Step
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
    assert {r["schema_version"] for r in tables["incidents"]} == {2}
    (op,) = tables["operations"]
    assert op["records"] == 3
    assert op["victim_countries"] == "FRA; GBR; USA"
    assert op["confidentiality"] == "yes"  # the strongest outcome in the operation

    with (out / "csv/operations.csv").open() as f:
        assert next(csv.DictReader(f))["operation"] == "C999"
    con = sqlite3.connect(out / "register.sqlite")
    assert con.execute("select count(*) from incident_countries").fetchone()[0] == 4
    assert con.execute(
        "SELECT technique FROM incident_techniques JOIN incident_steps USING (incident, step_id)"
        " WHERE performed_by = 'ai'"
    ).fetchall() == [("T1190",)] * 3
    con.close()
    assert (out / "register.xlsx").stat().st_size > 0
    assert "Records: 3" in (out / "summary.md").read_text()


def test_ai_involvement_confidence_is_record_specific(tmp_path):
    data = make_dataset(tmp_path)
    add_child(data, "C1000", "C999", ["USA"], "unknown")
    ds = load(data)
    ai = ds.objects["incident"]["C999"].ai
    ai.involvement_confidence = "low"
    ai.evidence = "The owner suspects AI based on timing alone."
    tables = all_tables(ds)
    root, child = tables["incidents"]
    assert root["ai_involvement_confidence"] == "low"
    assert child["ai_involvement_confidence"] is None
    assert tables["operations"][0]["root_ai_involvement_confidence"] == "low"


def test_export_keeps_link_evidence_and_versions(tmp_path):
    from acr.models.incident import HarnessLink, ModelLink

    ds = load(make_dataset(tmp_path))
    ai = ds.objects["incident"]["C999"].ai
    ai.harnesses = [HarnessLink(ref="artex", version="1.2", status="reported", sources=["S001"])]
    ai.models = [ModelLink(ref="deepseek", reported_as="DeepSeek", status="reported", sources=["S001"])]
    step = ds.objects["incident"]["C999"].steps[0]
    step.sources = ["S001"]
    step.note = "The report links this action to the named model and harness."
    step.harness_refs = ["artex"]
    step.model_refs = ["deepseek"]
    tables = all_tables(ds)
    for name in ("incident_models", "incident_harnesses", "incident_phases", "incident_steps"):
        assert list(tables[name][0]) == JOIN_COLUMNS[name]
        assert any(row["sources"] == "S001" for row in tables[name])
    assert tables["incident_harnesses"][0]["version"] == "1.2"
    assert tables["incident_models"][0]["reported_as"] == "DeepSeek"
    assert [(r["harness_refs"], r["model_refs"]) for r in tables["incident_steps"]] == [
        ("artex", "deepseek"), ("", ""),
    ]


def test_steps_export_once_even_with_several_or_no_mappings(tmp_path):
    ds = load(make_dataset(tmp_path))
    inc = ds.objects["incident"]["C999"]
    inc.steps = [
        Step(id="step-004", techniques=["T1190", "AML.T0051"], performed_by="ai", performer_status="reported",
             sources=["S001"],
             note="One action with two mappings.", outcome="blocked", outcome_status="reported",
             outcome_source_confidence="confirmed", outcome_by="Responder", checked="2026-12-21"),
        Step(id="step-001", note="Observed action with no mapping.", sources=["S001"]),
        Step(id="step-002", techniques=["T1190"], performed_by="human", note="Separate attempt.", sources=["S001"]),
    ]
    inc.quantities[0].step_id = "step-004"
    out = tmp_path / "build"
    tables = build(ds, out)
    assert "techniques" not in tables["incidents"][0]
    steps = tables["incident_steps"]
    assert [(s["step_id"], s["step_index"], s["techniques"], s["outcome"]) for s in steps] == [
        ("step-004", 1, "T1190; AML.T0051", "blocked"),
        ("step-001", 2, "", "unknown"),
        ("step-002", 3, "T1190", "unknown"),
    ]
    assert steps[1]["performed_by"] == "unknown"
    assert inc.steps[1].outcome is None
    mapping_header = ["incident", "step_id", "technique"]
    mappings = [
        ("C999", "step-002", "T1190"),
        ("C999", "step-004", "T1190"),
        ("C999", "step-004", "AML.T0051"),
    ]
    assert tables["incident_techniques"] == [dict(zip(mapping_header, row, strict=True)) for row in mappings]
    with (out / "csv/incidents.csv").open() as f:
        assert "techniques" not in next(csv.reader(f))
    with (out / "csv/incident_techniques.csv").open() as f:
        header, *rows = csv.reader(f)
        assert header == mapping_header
        assert [tuple(row) for row in rows] == mappings
    with (out / "csv/incident_steps.csv").open() as f:
        first = next(csv.DictReader(f))
        assert first["techniques"] == "T1190; AML.T0051"
        assert first["performed_by"] == "ai"
        assert first["note"] == "One action with two mappings."
        assert first["sources"] == "S001"
        assert first["outcome_source_confidence"] == "confirmed"
        assert first["outcome_by"] == "Responder"
        assert first["checked"] == "2026-12-21"
    with (out / "csv/quantities.csv").open() as f:
        quantity = next(csv.DictReader(f))
        assert (quantity["incident"], quantity["step_id"]) == ("C999", "step-004")
    con = sqlite3.connect(out / "register.sqlite")
    assert "techniques" not in [r[1] for r in con.execute("PRAGMA table_info(incidents)")]
    assert [r[1] for r in con.execute("PRAGMA table_info(incident_techniques)")] == mapping_header
    assert con.execute("SELECT incident_steps.outcome FROM incident_steps"
                       " JOIN quantities USING (incident, step_id)").fetchall() == [("blocked",)]
    assert con.execute(
        "SELECT technique, performed_by, note, sources FROM incident_techniques"
        " JOIN incident_steps USING (incident, step_id) WHERE outcome = 'blocked' ORDER BY technique"
    ).fetchall() == [
        ("AML.T0051", "ai", "One action with two mappings.", "S001"),
        ("T1190", "ai", "One action with two mappings.", "S001"),
    ]
    con.close()
    workbook = load_workbook(out / "register.xlsx", read_only=True)
    assert "techniques" not in next(workbook["incidents"].values)
    header, *rows = workbook["incident_techniques"].values
    assert list(header) == mapping_header
    assert rows == mappings
    header, *rows = workbook["incident_steps"].values
    assert list(header) == JOIN_COLUMNS["incident_steps"]
    assert [r[header.index("step_id")] for r in rows] == [s["step_id"] for s in steps]
    assert rows[0][header.index("techniques")] == "T1190; AML.T0051"
    assert rows[0][header.index("note")] == "One action with two mappings."
    header, row = workbook["quantities"].values
    assert (row[header.index("incident")], row[header.index("step_id")]) == ("C999", "step-004")
    workbook.close()


def test_empty_step_and_safeguard_tables_keep_headers(tmp_path):
    ds = load(make_dataset(tmp_path))
    inc = ds.objects["incident"]["C999"]
    inc.steps = []
    inc.ai.safeguards = Safeguards()
    out = tmp_path / "build"
    tables = build(ds, out)
    assert "techniques" not in tables["incidents"][0]
    assert tables["incidents"][0]["safeguard_none_needed"] is None
    con = sqlite3.connect(out / "register.sqlite")
    workbook = load_workbook(out / "register.xlsx", read_only=True)
    for name in ("incident_steps", "incident_techniques", "incident_safeguards", "step_safeguards"):
        assert tables[name] == []
        with (out / f"csv/{name}.csv").open() as f:
            assert list(csv.reader(f)) == [JOIN_COLUMNS[name]]
        assert [r[1] for r in con.execute(f"PRAGMA table_info({name})")] == JOIN_COLUMNS[name]
        assert list(workbook[name].values) == [tuple(JOIN_COLUMNS[name])]
    con.close()
    workbook.close()


def test_safeguard_evidence_survives_export_without_a_finding(tmp_path):
    ds = load(make_dataset(tmp_path))
    inc = ds.objects["incident"]["C999"]
    inc.steps = []
    inc.ai.safeguards = Safeguards(
        status="reported", source_confidence="assessed", by="Incident responder", sources=["S001"],
        note="The service refused the request.", checked="2026-12-21",
    )
    tables = all_tables(ds)
    row = tables["incidents"][0]
    assert row["safeguard_methods"] == row["client_controls"] == row["model_access_routes"] == ""
    assert row["safeguard_attempted_only"] == ""
    assert row["safeguard_none_needed"] is None
    assert row["safeguard_status"] == "reported"
    assert row["safeguard_by"] == "Incident responder"
    assert row["safeguard_source_confidence"] == "assessed"
    assert row["safeguard_sources"] == "S001"
    assert row["safeguard_note"] == "The service refused the request."
    assert row["safeguard_checked"] == "2026-12-21"
    assert tables["incident_safeguards"] == tables["step_safeguards"] == []


def test_safeguard_findings_and_explicit_step_links_across_exports(tmp_path):
    data = make_dataset(tmp_path)
    add_child(data, "C1000", "C999", ["USA"], "unknown")
    add_child(data, "C1001", "C999", ["FRA"], "unknown")
    ds = load(data)
    incidents = ds.objects["incident"]
    evidence = {"sources": ["S001"], "checked": "2026-12-21"}
    incidents["C999"].ai.safeguards = Safeguards(
        methods=["pretext", "jailbreak_prompt"], client_controls=["modified_client"], access_routes=["reseller_relay"],
        status="inferred", confidence="medium", note="Two prompt methods and separate client and access findings.", **evidence,
    )
    incidents["C999"].steps = [
        Step(id="step-001", safeguard_refs=["pretext", "jailbreak_prompt"], note="One prompt with both methods.", **evidence),
        Step(id="step-002", note="Unrelated observation.", **evidence),
    ]
    incidents["C1000"].ai.safeguards = Safeguards(
        attempted_only=["pretext", "stolen_account_or_key"], status="reported",
        note="Both requests reached a decoy.", **evidence,
    )
    incidents["C1000"].steps = [
        Step(id="step-001", safeguard_refs=["pretext"], note="The decoy recorded the pretext.", **evidence),
    ]
    incidents["C1001"].ai.safeguards = Safeguards(
        none_needed=True, client_controls=["reduced_approvals"], status="reported",
        note="The model complied without circumvention. Local approvals were disabled.", **evidence,
    )
    incidents["C1001"].steps = [
        Step(id="step-001", safeguard_refs=["none_needed"], note="Unrestricted response.", **evidence),
    ]
    out = tmp_path / "build"
    tables = build(ds, out)
    parent, attempted, explicit = tables["incidents"]
    assert parent["safeguard_methods"] == "jailbreak_prompt; pretext"
    assert parent["client_controls"] == "modified_client"
    assert parent["model_access_routes"] == "reseller_relay"
    assert parent["safeguard_confidence"] == "medium"
    assert parent["safeguard_source_confidence"] is None
    assert attempted["safeguard_methods"] == attempted["model_access_routes"] == ""
    assert attempted["safeguard_attempted_only"] == "pretext; stolen_account_or_key"
    assert parent["safeguard_none_needed"] is attempted["safeguard_none_needed"] is None
    assert explicit["safeguard_none_needed"] is True
    assert [r["safeguard_refs"] for r in tables["incident_steps"]] == [
        "pretext; jailbreak_prompt", "", "pretext", "none_needed",
    ]

    findings = [
        ("C999", "jailbreak_prompt", "safeguard", False),
        ("C999", "modified_client", "client", False),
        ("C999", "pretext", "safeguard", False),
        ("C999", "reseller_relay", "access", False),
        ("C1000", "pretext", "safeguard", True),
        ("C1000", "stolen_account_or_key", "access", True),
        ("C1001", "none_needed", "no_bypass", False),
        ("C1001", "reduced_approvals", "client", False),
    ]
    links = [
        ("C999", "step-001", "pretext"),
        ("C999", "step-001", "jailbreak_prompt"),
        ("C1000", "step-001", "pretext"),
        ("C1001", "step-001", "none_needed"),
    ]
    assert JOIN_COLUMNS["incident_safeguards"] == ["incident", "finding", "category", "attempted_only"]
    assert JOIN_COLUMNS["step_safeguards"] == ["incident", "step_id", "finding"]
    with (out / "csv/incidents.csv").open() as f:
        assert [r["safeguard_none_needed"] for r in csv.DictReader(f)] == ["", "", "True"]
    con = sqlite3.connect(out / "register.sqlite")
    workbook = load_workbook(out / "register.xlsx", read_only=True)
    header, *rows = workbook["incidents"].values
    assert [r[header.index("safeguard_none_needed")] for r in rows] == [None, None, True]
    for name, expected in (("incident_safeguards", findings), ("step_safeguards", links)):
        with (out / f"csv/{name}.csv").open() as f:
            header, *rows = csv.reader(f)
            assert header == JOIN_COLUMNS[name]
            assert rows == [list(map(str, r)) for r in expected]
        header, *rows = workbook[name].values
        assert list(header) == JOIN_COLUMNS[name]
        assert rows == expected
        assert con.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall() == expected
    assert con.execute(
        "SELECT s.incident, s.step_id, f.finding FROM step_safeguards s"
        " JOIN incident_safeguards f USING (incident, finding)"
        " JOIN incident_steps USING (incident, step_id) WHERE f.attempted_only"
    ).fetchall() == [("C1000", "step-001", "pretext")]
    assert con.execute("SELECT safeguard_none_needed FROM incidents ORDER BY rowid").fetchall() == [(None,), (None,), (1,)]
    con.close()
    workbook.close()


def test_invalid_attempts_are_rejected_before_export():
    import pytest

    for invalid in ({"methods": ["pretext"], "attempted_only": ["pretext"]}, {"attempted_only": ["none_needed"]}):
        with pytest.raises(ValueError, match="attempted_only"):
            Safeguards(**invalid, note="Refusal.", sources=["S001"])
    with pytest.raises(ValueError, match="sources and a note"):
        Safeguards(attempted_only=["pretext"])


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
    fields = {**io.to_data(base), "schema_version": 2, "victims": [victim]}
    for cid in ("C1000", "C1001"):
        io.write(Incident.model_validate({**fields, "id": cid}), "incident", data)
    assert "possible-duplicate" in {w.rule for w in lint(load(data))}

    other = Incident.model_validate({**fields, "id": "C1001",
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
