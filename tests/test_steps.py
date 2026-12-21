"""Structural checks for step evidence, assessed findings and operation links."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from acr import io
from acr.models import Incident
from acr.models.incident import Step
from acr.validate import Dataset, reference_errors, step_errors, structure_errors


def action(**changes):
    return dict({"id": "step-001", "techniques": ["T1190"], "note": "Action documented.",
                 "sources": ["S001"]}, **changes)


def incident(**changes):
    raw = io.read_raw(Path(__file__).parent / "fixtures" / "incident.yaml")
    return Incident.model_validate({**raw, **changes})


def test_step_review_is_independent_of_result_and_performer():
    step = Step(**action(checked="2026-12-21", techniques=[]))
    assert step.performed_by == "unknown" and step.outcome is None
    assert "outcome" not in io.to_data(step)
    step = Step(**action(performed_by="ai", performer_status="inferred", performer_confidence="high",
                         outcome="blocked", outcome_status="reported", outcome_source_confidence="confirmed",
                         intervention="model_refusal", checked="2026-12-21"))
    assert step.outcome_confidence is None and step.performer_source_confidence is None
    mixed = action(aggregate=True, outcome="mixed", outcome_status="reported")
    assert incident(steps=[mixed], quantities=[{"step_id": "step-001", "value": 2}]).steps[0].aggregate


def test_unreviewed_mapping_retains_evidence_without_implying_an_assessment():
    raw = action(performed_by="ai")
    assert io.to_data(Step(**raw)) == raw


@pytest.mark.parametrize("field", ["note", "sources"])
def test_unreviewed_mapping_requires_both_evidence_fields(field):
    raw = action()
    del raw[field]
    with pytest.raises(ValidationError, match=field):
        Step(**raw)


@pytest.mark.parametrize("changes", [
    {"techniques": ["T1190", "T1190"]}, {"sources": ["S001", "S001"]},
    {"sources": []}, {"sources": None}, {"note": None}, {"note": ""}, {"note": " \t\n "},
    {"outcome": "unknown"}, {"outcome": "failed"}, {"outcome_status": "reported"},
    {"intervention": "human", "outcome": "failed", "outcome_status": "reported"},
    {"outcome": "mixed", "outcome_status": "reported"},
    {"outcome": "partially_succeeded", "aggregate": True, "outcome_status": "reported"},
    {"outcome": "succeeded", "outcome_status": "inferred"},
    {"outcome": "succeeded", "outcome_status": "reported", "outcome_confidence": "high"},
    {"performer_status": "reported"}, {"performed_by": "ai", "performer_status": "inferred"},
    {"performed_by": "ai", "checked": "2026-12-21"},
    {"checked": "2026-12-21", "sources": []},
    {"performed_by": "human", "performer_status": "reported", "note": " "},
    {"techniques": [], "sources": []}, {"model_refs": ["some-model"], "note": None},
])
def test_invalid_claims(changes):
    with pytest.raises(ValidationError):
        Step(**action(**changes))


def test_step_and_quantity_ids_are_local_and_stable():
    case = incident()
    case.steps.reverse()
    assert [s.id for s in Incident.model_validate(io.to_data(case)).steps] == ["step-002", "step-001"]
    with pytest.raises(ValidationError, match="duplicate step"):
        incident(steps=[action(), action()])
    with pytest.raises(ValidationError, match="retired step"):
        incident(retired_step_ids=["step-001"])
    with pytest.raises(ValidationError, match="unknown step"):
        incident(quantities=[{"step_id": "step-003", "value": 1}])


def test_only_case_specific_model_and_harness_references():
    steps = [action(model_refs=["deepseek-flash"], harness_refs=["artex"])]
    with pytest.raises(ValidationError, match="case-specific"):
        incident(steps=steps)  # fixture uses tool prevalence
    ai = incident().ai
    ai.models[0].basis = "configuration"
    ai.models[0].alternative = True
    with pytest.raises(ValidationError, match="case-specific"):
        incident(steps=steps, ai=ai)
    ai.models[0].alternative = False
    assert incident(steps=steps, ai=ai).steps[0].model_refs == ["deepseek-flash"]
    with pytest.raises(ValidationError, match="harness links"):
        incident(steps=[action(harness_refs=["another"])])


@pytest.mark.parametrize("checked", [None, "2026-12-21"])
def test_step_sources_must_be_evidence_on_this_incident(checked):
    sources = [{"ref": "S001", "role": "primary"}, {"ref": "S002", "role": "comparison_only"}]
    for ref, problem in [("S002", "incident evidence"), ("S003", "missing from the incident")]:
        case = incident(sources=sources, steps=[action(checked=checked, sources=["S001", ref])])
        assert any(problem in e for e in step_errors(case))


def test_tactics_and_techniques_must_match_the_pinned_releases():
    for tid in ["T1562", "T9999", "AML.T0056", "AML.T0058"]:
        case = incident(steps=[action(techniques=[tid])])
        assert "not an active technique" in step_errors(case)[0]
    for tactic in ["TA0001", "AML.TA0007", "AML.TA0012"]:
        assert step_errors(incident(steps=[action(tactic=tactic, techniques=["T1190", "AML.T0054"])])) == []
    assert "does not match" in step_errors(incident(steps=[action(tactic="TA0002")]))[0]
    assert "unknown tactic" in step_errors(incident(steps=[action(tactic="TA9999")]))[0]


def test_canonical_actions_must_resolve_directly_within_an_operation():
    ds = Dataset()
    records = ds.objects["incident"]
    records["C999"] = incident()
    records["C998"] = incident(id="C998", parent="C999", steps=[action(same_as="C999/step-001")])
    assert not structure_errors(ds)
    records["C997"] = incident(id="C997", parent="C999", steps=[action(same_as="C998/step-001")])
    assert "directly" in structure_errors(ds)[0]
    records["C997"].steps[0].same_as = "C999/step-004"
    assert "unknown step" in structure_errors(ds)[0]
    records["C997"].steps[0].same_as = "C996/step-001"
    assert any("same_as" in e and "C996" in e for e in reference_errors(ds))
    records["C996"] = incident(id="C996")
    assert "same operation" in structure_errors(ds)[0]
    records["C997"].steps[0].same_as = "C997/step-001"
    assert "another record" in structure_errors(ds)[0]
