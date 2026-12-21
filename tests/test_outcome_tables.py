"""Action results use checked observations, independently of the number of technique links."""

import pytest

from acr.viz import tables as T


def step(incident, number, outcome, tactic="TA0001", **fields):
    return {"incident": incident, "step_id": f"step-{number:03}", "techniques": "T1078; AML.T0012",
            "tactic": tactic, "performed_by": "unknown", "outcome": outcome, "aggregate": False,
            "checked": "2026-12-21", "same_as": None, "intervention": None, **fields}


def data(*steps):
    incidents = [
        {"schema_version": 2,
         "safeguard_methods": "", "client_controls": "", "model_access_routes": "",
         "safeguard_attempted_only": "", "safeguard_none_needed": None,
         "safeguard_status": None, "safeguard_sources": "",
         "id": record, "operation": op, "ai_role": role}
        for record, op, role in [
            ("C001", "C001", "attacker_operated_agent"),
            ("C002", "C001", "ai_use_stated_unspecified"),
            ("C003", "C003", "manipulated_victim_agent"),
            ("C004", "C004", "unsanctioned_agent"),
            ("C005", "C005", "unconfirmed"),
            ("C006", "C006", "none"),
        ]
    ]
    return T.Data({"incidents": incidents, "operations": [], "incident_steps": list(steps),
                   "incident_techniques": [
                       {"incident": s["incident"], "step_id": s["step_id"], "technique": tid}
                       for s in steps for tid in T.split_cell(s["techniques"])
                   ]})


def test_individual_results_count_steps_once_and_explain_exclusions():
    d = data(
        step("C001", 1, "succeeded"),
        step("C002", 1, "succeeded", same_as="C001/step-001"),
        step("C002", 2, "partially_succeeded"),
        step("C003", 1, "failed"),
        step("C003", 2, "blocked"),
        step("C003", 3, "unknown"),
        step("C003", 4, "succeeded", checked=None),
        step("C004", 1, "succeeded"),
        step("C005", 1, "blocked"),
        step("C006", 1, "unknown"),
        step("C001", 2, "mixed", aggregate=True),
    )
    table = T.step_outcomes(d)
    assert table.rows == [{
        "tactic": "TA0001", "label": "Initial Access", "succeeded": 1, "partially_succeeded": 1,
        "failed": 1, "blocked": 1, "mixed": 0, "unknown": 1, "known": 4, "total": 5, "operations": 2,
        "succeeded_pct": 25, "partially_succeeded_pct": 25, "failed_pct": 25, "blocked_pct": 25, "mixed_pct": 0,
    }]
    m = table.meta
    assert (m["operations"], m["total"], m["unknown"], m["known"]) == (2, 5, 1, 4)
    assert (m["excluded_scope"], m["excluded_same_as"], m["excluded_unchecked"]) == (3, 1, 1)
    assert not any(k.endswith("_pct") for k in m)


def test_primary_tactic_distinguishes_identical_catalog_names_and_missing_values():
    d = data(
        step("C001", 1, "unknown", tactic=None, techniques=""),
        step("C001", 2, None, tactic="", techniques=""),
        step("C001", 3, "succeeded", tactic="TA0001"),
        step("C001", 4, "blocked", tactic="AML.TA0004"),
    )
    table = T.step_outcomes(d)
    assert [(r["tactic"], r["label"]) for r in table.rows] == [
        ("AML.TA0004", "Initial Access"), ("TA0001", "Initial Access"), ("unspecified", "Unspecified"),
    ]
    assert table.meta["operations"] == 1
    assert table.rows[0]["blocked_pct"] == 100
    missing = table.rows[-1]
    assert (missing["known"], missing["unknown"], missing["total"]) == (0, 2, 2)
    assert all(missing[f"{k}_pct"] is None for k in ("succeeded", "partially_succeeded", "failed", "blocked", "mixed"))


def test_aggregates_keep_mixed_as_one_known_observation_and_accept_csv_flags():
    d = data(
        step("C001", 1, "succeeded", aggregate="False"),
        step("C001", 2, "mixed", aggregate="True"),
        step("C002", 1, "mixed", aggregate=True, same_as="C001/step-002"),
        step("C002", 2, "unknown", aggregate=True),
        step("C003", 1, "failed", aggregate=True),
        step("C003", 2, "succeeded", aggregate=True, checked=""),
    )
    assert T.step_outcomes(d).meta["total"] == 1
    table = T.aggregate_outcomes(d)
    row, = table.rows
    assert (row["mixed"], row["mixed_pct"], row["failed_pct"], row["succeeded_pct"]) == (1, 50, 50, 0)
    assert (row["total"], row["known"], row["unknown"], row["operations"]) == (3, 2, 1, 2)
    assert (table.meta["excluded_same_as"], table.meta["excluded_unchecked"]) == (1, 1)


def test_interventions_separate_blocked_groups_from_actions_and_keep_unspecified():
    d = data(
        step("C001", 1, "blocked", intervention="model_refusal"),
        step("C002", 1, "blocked", intervention="model_refusal"),
        step("C002", 2, "blocked", intervention="model_refusal", same_as="C001/step-001"),
        step("C003", 1, "blocked"),
        step("C003", 2, "failed"),
        step("C003", 3, "blocked", intervention="security_control", aggregate=True),
        step("C003", 4, "blocked", intervention="", aggregate=True),
        step("C004", 1, "blocked"),
        step("C001", 2, "blocked", checked=None),
    )
    table = T.step_interventions(d)
    rows = {r["intervention"]: r for r in table.rows}
    assert list(rows) == ["model_refusal", "security_control", "unknown"]
    assert rows["model_refusal"] == {"intervention": "model_refusal", "label": "Model refusal",
                                     "individuals": 2, "aggregates": 0,
                                     "individual_operations": 1, "aggregate_operations": 0}
    assert (rows["security_control"]["individuals"], rows["security_control"]["aggregates"]) == (0, 1)
    assert (rows["unknown"]["individuals"], rows["unknown"]["aggregates"]) == (1, 1)
    for cohort, outcomes, ops in [("individuals", T.step_outcomes, 2), ("aggregates", T.aggregate_outcomes, 1)]:
        meta = table.meta[cohort]
        assert meta["blocked"] == sum(r["blocked"] for r in outcomes(d).rows)
        assert (meta["blocked_operations"], meta["unspecified"]) == (ops, 1)


def test_filtered_view_does_not_reinstate_omitted_records_or_duplicate_observations():
    d = data(step("C001", 1, "blocked"), step("C002", 1, "blocked", same_as="C001/step-001"))
    d.t["incidents"] = [r for r in d.inc if r["id"] == "C002"]
    filtered = T.Data(d.t)
    assert T.step_outcomes(filtered).meta["excluded_same_as"] == 1
    assert T.step_outcomes(filtered).rows == T.aggregate_outcomes(filtered).rows == T.step_interventions(filtered).rows == []


def test_unrecognized_tactic_does_not_become_unspecified():
    with pytest.raises(ValueError, match="No pinned tactic name"):
        T.step_outcomes(data(step("C001", 1, "unknown", tactic="TA9999")))
