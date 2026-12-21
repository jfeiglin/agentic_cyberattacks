import re

import pytest

from acr.build.tables import all_tables, count_values, split_cell
from acr.validate import load
from acr.viz import tables as T

from test_build import add_child
from test_validate import make_dataset


def incident(id_, operation, role, disclosed, **kw):
    row = {"schema_version": 2, "id": id_, "operation": operation, "ai_role": role,
           "disclosed": disclosed, "activity_start": None,
           "activity_end": None, "harnesses": "", "models": "", "victim_countries": "", "victim_regions": "",
           "attacker_origin": "", "origin_cues": "", "operator_language": "unknown", "actor_type": "unattributed",
           "confidentiality": "unknown", "integrity": "", "availability": "", "discovery_route": None,
           "safeguard_methods": "", "client_controls": "", "model_access_routes": "",
           "safeguard_status": None, "safeguard_sources": "", "safeguard_attempted_only": "",
           "safeguard_none_needed": None, "initial_access": "", "ai_phases": "", "autonomy": "unknown"}
    row.update(kw)
    return row


def synthetic() -> dict[str, list[dict]]:
    """Four records in three operations: C1 (with child C2), C3 (an unsanctioned agent), C4 (AI unconfirmed)."""
    inc = [
        incident("C1", "C1", "attacker_operated_agent", "2026-10-05", activity_start="2026-09-20", harnesses="artex",
                 models="deepseek-v4", victim_countries="USA", attacker_origin="CHN", origin_cues="language",
                 confidentiality="potentially", victim_sectors="finance_insurance; software_it"),
        incident("C2", "C1", "ai_use_stated_unspecified", "2026-11-02", harnesses="artex", victim_countries="GBR",
                 attacker_origin="CHN", origin_cues="attribution", confidentiality="yes",
                 victim_sectors="finance_insurance"),
        incident("C3", "C3", "unsanctioned_agent", "2026-11-10", harnesses="claude-code", models="claude-x",
                 victim_countries="USA", actor_type="ai_developer", confidentiality="yes", victim_sectors="unknown"),
        incident("C4", "C4", "unconfirmed", "2026-09-01", victim_countries="FRA", victim_sectors="retail"),
    ]
    ops = [{"operation": o, "ai_roles": "; ".join(sorted({r["ai_role"] for r in inc if r["operation"] == o})),
            "harness_families": "; ".join(sorted({r["harnesses"] for r in inc if r["operation"] == o and r["harnesses"]})),
            "victim_countries": "; ".join(sorted({r["victim_countries"] for r in inc if r["operation"] == o}))}
           for o in ("C1", "C3", "C4")]
    return {
        "incidents": inc,
        "operations": ops,
        "incident_steps": [],
        "incident_techniques": [],
        "incident_harnesses": [
            {"incident": "C1", "harness": "artex", "family": "artex", "status": "inferred"},
            {"incident": "C2", "harness": "artex", "family": "artex", "status": "reported"},
            {"incident": "C3", "harness": "claude-code", "family": "claude-code", "status": "reported"},
        ],
        "incident_models": [
            {"incident": "C1", "model": "deepseek-v4", "family": "deepseek", "status": "inferred"},
            {"incident": "C3", "model": "claude-x", "family": "claude", "status": "reported"},
        ],
        "incident_countries": [{"incident": r["id"], "country": r["victim_countries"]} for r in inc],
        "harnesses": [{"id": "artex", "name": "ARTEX"}, {"id": "claude-code", "name": "Claude Code"}],
        "models": [{"id": "deepseek", "name": "DeepSeek"}, {"id": "claude", "name": "Claude"}],
        "sources": [{"id": "S1", "author_type": "media"}, {"id": "S2", "author_type": None}],
        "leads": [{"id": "L1", "reported": "2026-10-01", "verdict": "added"},
                  {"id": "L2", "reported": "2026-10-20", "verdict": "folded_in"},
                  {"id": "L3", "reported": None, "verdict": "pending"}],
    }


def rows_by(table, *keys):
    return {tuple(r[k] for k in keys): r for r in table.rows}


def test_operations_by_month_leaves_out_records_without_ai_use():
    t = T.operations_by_month(T.Data(synthetic()))
    by = rows_by(t, "basis", "month")
    assert by[("disclosed", "2026-10")]["operations"] == 1
    assert by[("disclosed", "2026-11")]["operations"] == 1
    assert by[("activity_start", "2026-09")]["operations"] == 1
    assert by[("disclosed", "2026-09")]["operations"] == 0  # C4 is unconfirmed
    assert t.meta["ops_n"] == 2 and t.meta["records_left_out"] == 1


def test_families_count_reported_once_per_operation_and_leave_out_unsanctioned():
    d = T.Data(synthetic())
    h = rows_by(T.harness_families(d), "family", "status")
    assert h[("artex", "reported")]["operations"] == 1
    assert h[("artex", "inferred")]["operations"] == 0
    assert ("claude-code", "reported") not in h
    m = rows_by(T.model_families(d), "family", "status")
    assert m[("deepseek", "inferred")]["operations"] == 1
    assert ("claude", "reported") not in m
    assert T.harness_families(d).meta["unsanctioned_ops"] == 1


def test_geography_and_origin():
    d = T.Data(synthetic())
    v = {r["iso3"]: r["operations"] for r in T.victim_countries(d).rows}
    assert v == {"USA": 2, "GBR": 1}
    o = rows_by(T.attacker_origin(d), "iso3", "cue")
    assert o[("CHN", "Law enforcement or attribution")]["operations"] == 1  # strongest cue wins
    assert T.origin_to_victim(d).meta["ops_with_pair"] == 1


def test_ai_role_flags_non_evidence_and_outcomes_take_strongest():
    d = T.Data(synthetic())
    roles = {r["role"]: r for r in T.ai_role(d).rows}
    assert roles["unconfirmed"]["excluded"] and not roles["unsanctioned_agent"]["excluded"]
    assert list(roles)[-1] == "unconfirmed"
    conf = rows_by(T.outcomes(d), "dimension", "value")
    assert conf[("confidentiality", "yes")]["operations"] == 1
    assert conf[("confidentiality", "potentially")]["operations"] == 0


def test_lead_verdicts_group_and_skip_undated():
    t = T.lead_verdicts(T.Data(synthetic()))
    by = rows_by(t, "month", "verdict")
    assert by[("2026-10", "Added")]["leads"] == 1
    assert by[("2026-10", "Duplicate or merged")]["leads"] == 1
    assert t.meta["undated"] == 1


def test_month_range_crosses_years():
    assert T.month_range(["2026-02", "2025-11"]) == ["2025-11", "2025-12", "2026-01", "2026-02"]


@pytest.fixture(scope="module")
def live():
    return T.Data(all_tables(load()))


def test_operation_counts_match_summary(live):
    """With no scope filter, the visuals count exactly what build/summary.md counts."""
    ops = live.ops
    assert live.op_count("all", live.harness_families) == count_values(ops, "harness_families")
    assert live.op_count("all", live.model_families) == count_values(ops, "model_families")
    assert live.op_count("all", live.victim_countries) == count_values(ops, "victim_countries")
    assert live.op_count("all", lambda r: [r["ai_role"]]) == count_values(ops, "ai_roles")


def test_every_country_is_on_the_basemap(live):
    pytest.importorskip("geopandas")
    from acr.viz.basemap import basemap_key, load_basemap

    keys = set(load_basemap()["iso3"])
    codes = {c for r in live.inc for c in live.victim_countries(r)} | {c for r in live.inc for c in live.origins(r)}
    missing = sorted(c for c in codes if basemap_key(c) not in keys)
    assert not missing, f"countries the maps would drop: {missing}; add an alias in viz/basemap.py"


def test_every_technique_has_a_name(live):
    names = T.attack_names()
    used = {tid for step in live.t["incident_steps"] for tid in split_cell(step["techniques"])}
    assert used
    assert not sorted(k for k in used if not names.get(k))


def test_technique_chart_uses_subtechniques_from_both_pins():
    tables = synthetic()
    tables["incident_steps"] = [
        {"incident": "C1", "step_id": "step-001", "techniques": "T1003.001; AML.T0018.000", "performed_by": "human"},
        {"incident": "C2", "step_id": "step-001", "techniques": "", "performed_by": "ai"},
    ]
    table = T.techniques(T.Data(tables))
    assert table.meta["records_n"] == 1
    assert {r["performed_by"] for r in table.rows if r["records"]} == {"human"}
    assert {row["technique"]: row["name"] for row in table.rows if row["records"]} == {
        "T1003.001": "OS Credential Dumping: LSASS Memory",
        "AML.T0018.000": "Manipulate AI Model Artifact: Modify AI Model Weights",
    }


def test_techniques_assigns_one_segment_per_record_and_technique():
    tables = synthetic()
    tables["incident_steps"] = [
        {"incident": "C1", "step_id": "step-001", "techniques": "T1190; T1059", "performed_by": "ai"},
        {"incident": "C1", "step_id": "step-002", "techniques": "T1190", "performed_by": "human"},
        {"incident": "C1", "step_id": "step-003", "techniques": "T1059", "performed_by": "ai"},
        {"incident": "C2", "step_id": "step-001", "techniques": "T1190; T1059", "performed_by": "both"},
        {"incident": "C2", "step_id": "step-002", "techniques": "T1059", "performed_by": "unknown"},
        {"incident": "C3", "step_id": "step-001", "techniques": "T1190", "performed_by": "human"},
        {"incident": "C4", "step_id": "step-001", "techniques": "T1190", "performed_by": "ai"},
    ]
    tables["incident_techniques"] = [
        {"incident": step["incident"], "step_id": step["step_id"], "technique": tid}
        for step in tables["incident_steps"] for tid in split_cell(step["techniques"])
    ]
    table = T.techniques(T.Data(tables))
    assert table.meta["records_n"] == 3  # Parent and child count separately. C4 is outside the AI scope.
    assert table.meta["techniques_n"] == 2
    assert {(r["technique"], r["performed_by"]): r["records"] for r in table.rows if r["records"]} == {
        ("T1190", "unknown"): 1, ("T1190", "both"): 1, ("T1190", "human"): 1,
        ("T1059", "ai"): 1, ("T1059", "unknown"): 1,
    }
    for tid, total in [("T1190", 3), ("T1059", 2)]:
        rows = [r for r in table.rows if r["technique"] == tid]
        assert {r["total"] for r in rows} == {total}
        assert sum(r["records"] for r in rows) == total
    tables["incident_steps"].reverse()
    assert T.techniques(T.Data(tables)) == table


def test_visualizations_require_v2_step_tables():
    tables = synthetic()
    del tables["incident_steps"]
    with pytest.raises(ValueError, match="v2 incident_steps"):
        T.Data(tables)


def test_visualizations_reject_unversioned_inputs():
    tables = synthetic()
    del tables["incidents"][0]["schema_version"]
    with pytest.raises(ValueError, match="v2 incidents"):
        T.Data(tables)


@pytest.mark.parametrize("name,legacy", [
    ("incidents", {"techniques": "T1190"}),
    ("incidents", {"schema_version": 1}),
    ("incidents", {"schema_version": 2.0}),
    ("incident_steps", {"incident": "C1", "technique": "T1190", "performed_by": "ai"}),
    ("incident_techniques", {"incident": "C1", "technique": "T1190", "performed_by": "ai"}),
    ("incident_techniques", {"incident": "C1", "step_id": "step-001", "technique": "T1190", "performed_by": "ai"}),
])
def test_visualizations_reject_legacy_technique_shapes(name, legacy):
    tables = synthetic()
    if name == "incidents":
        tables[name][0].update(legacy)
    else:
        tables[name].append(legacy)
    with pytest.raises(ValueError, match=f"v2 {name}"):
        T.Data(tables)


def test_techniques_rejects_missing_labels_even_outside_the_display_limit():
    tables = synthetic()
    tables["incident_steps"] = [
        {"incident": "C1", "step_id": "step-001", "techniques": "AML.T9999", "performed_by": "unknown"}
    ]
    with pytest.raises(ValueError, match="AML.T9999"):
        T.techniques(T.Data(tables), top=0)


@pytest.mark.parametrize("framework,filename", [("attack", "enterprise.json"), ("atlas", "atlas.yaml")])
def test_viz_refresh_uses_the_shared_taxonomy_command(monkeypatch, framework, filename):
    from acr import cli, taxonomy

    calls = []
    monkeypatch.setattr(taxonomy, "main", lambda args: calls.append(args) or 0)
    assert cli.main(["viz", f"--refresh-{framework}-names", filename]) == 0
    assert calls == [[f"--{framework}", filename]]


def test_safeguards_separate_evidence_and_count_operations_once_per_finding():
    tables = synthetic()
    parent, child, other, unconfirmed = tables["incidents"]
    parent.update(safeguard_methods="pretext", model_access_routes="reseller_relay", client_controls="modified_client",
                  safeguard_status="reported", safeguard_sources="S1")
    child.update(safeguard_methods="pretext", client_controls="modified_client; reduced_approvals",
                 safeguard_attempted_only="jailbreak_prompt", safeguard_status="inferred", safeguard_sources="S1")
    other.update(safeguard_attempted_only="pretext; stolen_account_or_key", safeguard_sources="S2")
    unconfirmed.update(safeguard_methods="modified_weights", model_access_routes="stolen_account_or_key",
                       client_controls="reduced_approvals", safeguard_status="reported", safeguard_sources="S1")
    d = T.Data(tables)
    methods = T.safeguard_methods(d)
    assert methods.meta["records_n"] == 3 and methods.meta["assessed_n"] == 3
    assert methods.meta["finding_n"] == 2 and methods.meta["finding_ops"] == 1
    assert methods.meta["unknown_n"] == 1
    assert methods.meta["attempted_n"] == 2 and methods.meta["attempted_ops"] == 2
    by = rows_by(methods, "finding", "family")
    assert set(by) == {("pretext", "deepseek"), ("pretext", T.NO_MODEL)}
    pretext = by[("pretext", "deepseek")]
    assert pretext["total"] == 2 and pretext["total_operations"] == 1
    assert pretext["reported"] == 1 and pretext["inferred"] == 0
    assert by[("pretext", T.NO_MODEL)]["inferred"] == 1

    controls, routes = T.client_controls(d), T.model_access_routes(d)
    assert controls.meta["attempted_n"] == 0
    assert controls.meta["finding_n"] == 2 and controls.meta["finding_ops"] == 1
    assert routes.meta["finding_n"] == 1 and routes.meta["attempted_n"] == 1
    assert [r["finding"] for r in routes.rows] == ["reseller_relay"]
    assert [r["finding"] for r in controls.rows] == ["modified_client", "reduced_approvals"]
    assert all("family" not in r and "harness" not in r for r in controls.rows + routes.rows)
    assert controls.rows[0]["operations"] == 1 and controls.rows[0]["records"] == 2
    assert controls.rows[0]["inferred"] == controls.rows[0]["reported"] == 1
    for category, table in [("safeguard", methods), ("client", controls), ("access", routes)]:
        assert {r["category"] for r in table.rows} == {category}
        assert all(r["records"] == r["reported"] + r["inferred"] + r["unspecified"] for r in table.rows)
    tables["incidents"].reverse()
    assert T.safeguard_methods(T.Data(tables)) == methods


def test_explicit_compliance_is_separate_from_methods_and_missing_evidence():
    tables = synthetic()
    parent, child, other, unconfirmed = tables["incidents"]
    parent.update(safeguard_none_needed=True, client_controls="reduced_approvals", safeguard_sources="S1")
    child.update(safeguard_none_needed=True, model_access_routes="self_hosted_open_weights", safeguard_sources="S2")
    other.update(safeguard_sources="S1", safeguard_note="Model response unknown.")
    unconfirmed.update(safeguard_none_needed=True, safeguard_sources="S1")
    d = T.Data(tables)
    methods = T.safeguard_methods(d)
    assert not methods.rows and methods.meta["finding_n"] == 0
    assert methods.meta["none_needed_n"] == 2 and methods.meta["none_needed_ops"] == 1
    assert methods.meta["unknown_n"] == 1 and methods.meta["assessed_n"] == 3
    assert T.client_controls(d).meta["unknown_n"] == 2
    assert T.model_access_routes(d).rows[0]["unspecified"] == 1
    coverage = rows_by(T.field_coverage(d), "field")
    assert coverage[("Model safeguard method or explicit compliance",)]["known"] == 2
    assert coverage[("Client control change",)]["known"] == 1
    assert coverage[("Model access route",)]["known"] == 1
    blank = T.safeguard_methods(T.Data(synthetic()))
    assert blank.meta["unknown_n"] == 3 and blank.meta["assessed_n"] == blank.meta["none_needed_n"] == 0


def test_split_safeguard_fields_required():
    tables = synthetic()
    del tables["incidents"][0]["client_controls"]
    with pytest.raises(ValueError, match="separate safeguard"):
        T.Data(tables)


def test_phase_chart_counts_unknown_entries_within_the_ai_scope_only():
    tables = synthetic()
    tables["incident_phases"] = [
        {"incident": "C1", "phase": "discovery", "performed_by": "ai"},
        {"incident": "C1", "phase": "execution", "performed_by": "unknown"},
        {"incident": "C2", "phase": "execution", "performed_by": "unknown"},
        {"incident": "C2", "phase": "collection", "performed_by": "unknown"},
        {"incident": "C3", "phase": "execution", "performed_by": "human"},
        {"incident": "C4", "phase": "discovery", "performed_by": "unknown"},
    ]
    phases = T.ai_phases(T.Data(tables))
    assert phases.meta["records_n"] == 2
    assert phases.meta["unknown_n"] == 3
    assert sum(r["records"] for r in phases.rows) == 2
    assert all(r["performed_by"] != "unknown" for r in phases.rows)


def test_phase_coverage_requires_a_known_performer():
    tables = synthetic()
    tables["incidents"][0]["ai_phases"] = "discovery:unknown"
    tables["incidents"][1]["ai_phases"] = "discovery:unknown; collection:ai"
    row = next(r for r in T.field_coverage(T.Data(tables)).rows if r["field"] == "Attack phase and performer")
    assert row["known"] == 1


@pytest.mark.parametrize("source", ["synthetic", "fixture"])
def test_render_all_writes_every_visual_deterministically(tmp_path, source):
    pytest.importorskip("geopandas")
    from acr.viz.charts import CHARTS
    from acr.viz.output import render_all

    if source == "synthetic":
        tables = synthetic()
        for name in ("incident_phases", "incident_responses"):
            tables.setdefault(name, [])
    else:  # a real dataset with almost nothing in it: every visual must still draw
        data = make_dataset(tmp_path)
        add_child(data, "C1000", "C999", ["USA"], "yes")
        tables = all_tables(load(data))
    runs = []
    for k in range(2):
        out = tmp_path / f"run{k}"
        render_all(tables, out, stamp=("abc1234", "2026-12-21"))
        runs.append(out)
    for ch in CHARTS:
        for ext in ("svg", "png", "csv"):
            assert (runs[0] / f"{ch.slug}.{ext}").stat().st_size > 0
        for ext in ("svg", "csv"):
            assert (runs[0] / f"{ch.slug}.{ext}").read_bytes() == (runs[1] / f"{ch.slug}.{ext}").read_bytes()
    index = (runs[0] / "index.html").read_text()
    assert "MITRE ATLAS" in index and "Apache License 2.0" in index
    assert all(f'id="{ch.slug}"' in index for ch in CHARTS)
    assert re.search(r'<g id="t-[^"]+"[^>]*><title>', index)


def test_victim_sectors_count_once_per_operation_with_non_values_last():
    d = T.Data(synthetic())
    t = T.victim_sectors(d)
    assert [r["sector"] for r in t.rows] == ["finance_insurance", "software_it", "unknown"]
    by = rows_by(t, "sector")
    assert by[("finance_insurance",)]["operations"] == 1  # C1 and its child C2 are one operation
    assert by[("unknown",)]["muted"] and not by[("software_it",)]["muted"]
    assert ("retail",) not in by  # C4 is unconfirmed
    assert t.meta["ops_with_sector"] == 1 and t.meta["ops_unassessed"] == 0


def test_sector_crosses_use_real_sectors_only():
    d = T.Data(synthetic())
    by = rows_by(T.sector_by_country(d), "sector", "country")
    assert by[("finance_insurance", "USA")]["operations"] == 1
    assert by[("finance_insurance", "GBR")]["operations"] == 1
    assert not any(k[0] == "unknown" for k in by)
    h = rows_by(T.sector_by_harness(d), "sector", "harness")
    assert h[("software_it", "artex")]["operations"] == 1
    assert not any(k[1] == "claude-code" for k in h)  # unsanctioned agent left out


def test_safeguard_methods_split_records_by_linked_model_family():
    tables = synthetic()
    tables["incidents"][0]["safeguard_methods"] = "modified_weights; pretext"   # C1: DeepSeek
    tables["incidents"][1]["safeguard_methods"] = "pretext"                     # C2: only a tool-prevalence link
    tables["incidents"][2]["safeguard_methods"] = "pretext"                     # C3: Claude and DeepSeek
    tables["incidents"][3]["safeguard_methods"] = "pretext"                     # C4: unconfirmed, left out
    tables["incident_models"] += [
        {"incident": "C2", "model": "gpt", "family": "gpt", "status": "inferred", "basis": "tool_prevalence"},
        {"incident": "C3", "model": "deepseek", "family": "deepseek", "status": "inferred", "alternative": True},
    ]
    t = T.safeguard_methods(T.Data(tables))
    by = rows_by(t, "finding", "family")
    assert by[("pretext", "deepseek")]["records"] == 1
    assert by[("pretext", T.SEVERAL)]["records"] == 1
    assert by[("pretext", T.NO_MODEL)]["records"] == 1   # the tool-prevalence link does not count
    assert by[("pretext", "deepseek")]["total"] == 3
    assert by[("modified_weights", "deepseek")]["records"] == 1
    assert ("pretext", "claude") not in by              # Claude never appears alone
    assert t.rows[0]["finding"] == "pretext"
    assert t.meta["parts"] == [("deepseek", "DeepSeek"), (T.SEVERAL, "Several"), (T.NO_MODEL, "Unlinked")]
    assert sum(r["records"] for r in t.rows if r["finding"] == "pretext") == 3


def test_safeguard_chart_counts_match_incident_findings(live):
    records = {r["id"]: r for r in live.records("ai")}
    for category, fn in [("safeguard", T.safeguard_methods), ("client", T.client_controls), ("access", T.model_access_routes)]:
        rows = [r for r in live.t["incident_safeguards"] if r["incident"] in records and r["category"] == category]
        findings = [r for r in rows if not r["attempted_only"]]
        chart = fn(live)
        assert chart.meta["attempted_n"] == len({r["incident"] for r in rows if r["attempted_only"]})
        assert chart.meta["finding_n"] == len({r["incident"] for r in findings})
        assert chart.meta["finding_ops"] == len({records[r["incident"]]["operation"] for r in findings})
        assert sum(r["records"] for r in chart.rows) == len(findings)
        for name in {r["finding"] for r in findings}:
            linked = [records[r["incident"]] for r in findings if r["finding"] == name]
            groups = [r for r in chart.rows if r["finding"] == name]
            assert {r["total_operations"] for r in groups} == {len({r["operation"] for r in linked})}
            for status in ("reported", "inferred"):
                assert sum(r[status] for r in groups) == sum(r["safeguard_status"] == status for r in linked)


def test_safeguard_charts_show_attempts_as_context_and_split_only_methods_by_family():
    pytest.importorskip("matplotlib")
    from acr.viz.charts import CHARTS

    tables = synthetic()
    parent, child, other, _ = tables["incidents"]
    parent.update(safeguard_methods="pretext", client_controls="modified_client", safeguard_status="reported",
                  safeguard_sources="S1")
    child.update(safeguard_methods="pretext", model_access_routes="reseller_relay", safeguard_status="inferred",
                 safeguard_sources="S2")
    other.update(safeguard_attempted_only="jailbreak_prompt", safeguard_sources="S1")
    d = T.Data(tables)
    charts = {c.slug: c for c in CHARTS}
    for slug in ("safeguard-methods", "client-controls", "model-access-routes"):
        ch = charts[slug]
        page = ch.draw(ch, ch.table(d), "Test")
        assert len(page.fig.axes) == (2 if slug == "safeguard-methods" else 1)
        if slug == "safeguard-methods":
            assert any("limited to attempts" in s and "1 record" in s for s in page.notes)
            assert any("Pretext" in s and "Operations" in s and "1" in s for s in page.tips.values())
        page.fig.clear()
