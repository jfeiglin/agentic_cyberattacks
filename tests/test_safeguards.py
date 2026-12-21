"""Model safeguards, client controls and model access share a single assessment."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from acr import io
from acr.models import Incident
from acr.models.incident import Safeguards
from acr.schema_gen import schema_for
from acr.validate import Dataset, reference_errors
from acr.vocab import load


@pytest.fixture
def record():
    return io.read_raw(Path(__file__).parent / "fixtures" / "incident.yaml")


def test_unassessed_and_reviewed_without_a_finding_remain_distinct(record):
    ai = record["ai"]
    del ai["safeguards"]
    missing = Incident.model_validate(record)
    assert not missing.ai.safeguards.none_needed
    assert "safeguards" not in io.to_data(missing)["ai"]
    ai["safeguards"] = {"note": "No details given.", "sources": ["S001"], "checked": "2026-12-21"}
    reviewed = Incident.model_validate(record)
    assert reviewed.ai.safeguards.established == []
    assert io.to_data(reviewed)["ai"]["safeguards"] == ai["safeguards"]


def test_old_assessment_shape_is_rejected(record):
    record["ai"]["safeguard_bypass"] = {"value": ["pretext"]}
    with pytest.raises(ValidationError, match="safeguard_bypass"):
        Incident.model_validate(record)
    with pytest.raises(ValidationError, match="value"):
        Safeguards(value=["pretext"])


def test_schema_limits_each_list_to_its_catalog_categories():
    catalog = load("safeguard")
    defs = schema_for("incident")["$defs"]
    fields = defs["Safeguards"]["properties"]
    for field, category in (("methods", "safeguard"), ("client_controls", "client"), ("access_routes", "access")):
        expected = [e.id for e in catalog.entries if e.extra["category"] == category]
        assert expected and fields[field]["items"]["enum"] == expected
    assert set(fields["attempted_only"]["items"]["enum"]) == set(catalog.ids) - {"none_needed"}
    assert defs["Step"]["properties"]["safeguard_refs"]["items"]["enum"] == catalog.ids


@pytest.mark.parametrize("field, finding, misplaced", [
    ("methods", "pretext", "modified_client"),
    ("client_controls", "modified_client", "reseller_relay"),
    ("access_routes", "reseller_relay", "pretext"),
])
def test_categories_are_distinct_and_attempts_cannot_repeat_findings(field, finding, misplaced):
    with pytest.raises(ValidationError, match=field):
        Safeguards(**{field: [misplaced]})
    with pytest.raises(ValidationError, match="duplicate"):
        Safeguards(**{field: [finding, finding]})
    evidence = {"sources": ["S001"], "note": "The attempt was blocked."}
    with pytest.raises(ValidationError, match="attempted_only"):
        Safeguards(**{field: [finding]}, attempted_only=[finding], **evidence)
    attempted = Safeguards(attempted_only=[finding], **evidence)
    assert attempted.established == []


@pytest.mark.parametrize("changes", [
    {"attempted_only": ["none_needed"]}, {"attempted_only": ["pretext", "pretext"]},
    {"attempted_only": ["pretext"], "sources": []}, {"attempted_only": ["pretext"], "note": "  "},
    {"none_needed": True, "methods": ["pretext"]}, {"none_needed": True, "sources": []},
    {"none_needed": "false"}, {"methods": ["none_needed"]},
    {"methods": ["pretext"], "sources": []}, {"client_controls": ["modified_client"], "sources": []},
    {"access_routes": ["reseller_relay"], "sources": []},
])
def test_invalid_findings(changes):
    evidence = {"sources": ["S001"], "note": "The report describes this finding."}
    with pytest.raises(ValidationError):
        Safeguards(**{**evidence, **changes})


def test_links_can_cite_established_findings_and_attempts(record):
    assessment = record["ai"]["safeguards"]
    del assessment["methods"]
    assessment.update(client_controls=["reduced_approvals"], access_routes=["self_hosted_open_weights"],
                      none_needed=True, attempted_only=["pretext"], note="The earlier attempt was refused.")
    record["steps"][0].update(checked="2026-12-21", performer_status="reported",
                              safeguard_refs=["none_needed", "reduced_approvals", "self_hosted_open_weights"])
    record["steps"][1].update(checked="2026-12-21", safeguard_refs=["pretext"])
    case = Incident.model_validate(record)
    assert set(case.ai.safeguards.established) == set(record["steps"][0]["safeguard_refs"])
    assert io.to_data(case)["steps"] == record["steps"]


@pytest.mark.parametrize("assessment, step, problem", [
    ({}, {"safeguard_refs": ["pretext", "pretext"]}, "duplicate safeguard_refs"),
    ({}, {"safeguard_refs": ["none_needed"]}, "ai.safeguards"),
    ({}, {"safeguard_refs": ["pretext", "modified_client"]}, "ai.safeguards"),
    ({}, {"safeguard_refs": ["unknown"]}, "safeguard_refs"),
    ({}, {"checked": None}, "checked step"),
    ({"checked": None}, {}, "checked safeguard assessment"),
    ({"sources": ["S002"]}, {}, "source shared"),
])
def test_step_links_require_findings_and_reviewed_common_evidence(record, assessment, step, problem):
    record["ai"]["safeguards"].update(assessment)
    record["steps"][1].update({"checked": "2026-12-21", "safeguard_refs": ["pretext"]}, **step)
    with pytest.raises(ValidationError, match=problem):
        Incident.model_validate(record)


def test_shared_evidence_may_be_a_subset(record):
    record["sources"].append({"ref": "S002"})
    record["steps"][1].update(checked="2026-12-21", safeguard_refs=["pretext"], sources=["S001", "S002"])
    assert Incident.model_validate(record).steps[1].safeguard_refs == ["pretext"]


def test_safeguard_sources_must_resolve_and_be_incident_evidence(record):
    record["sources"].append({"ref": "S002", "role": "comparison_only"})
    record["ai"]["safeguards"]["sources"] = ["S002", "S003"]
    ds = Dataset()
    ds.objects["incident"]["C999"] = Incident.model_validate(record)
    errors = reference_errors(ds)
    assert any("ai.safeguards.sources refers to unknown source 'S003'" in e for e in errors)
    assert any("ai.safeguards.sources" in e and "incident evidence" in e and "S002" in e for e in errors)
