from pathlib import Path

import pydantic
import pytest
import yaml

from acr.io import dumps, loads
from acr.models import Incident, Lead, Model
from acr.schema_gen import drift, schema_for
from acr.vocab import all_vocabularies

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def incident() -> dict:
    return loads((FIXTURES / "incident.yaml").read_text(encoding="utf-8"))


def test_fixture_validates(incident):
    inc = Incident.model_validate(incident)
    assert inc.dates.activity.start == "2026-09-18"
    assert inc.outcome.veris.confidentiality.value == "yes"


def test_ai_involvement_confidence_is_optional_and_explained(incident):
    ai = incident["ai"]
    assert Incident.model_validate(incident).ai.involvement_confidence is None
    ai.update(involvement_confidence="low", evidence="  ")
    with pytest.raises(pydantic.ValidationError, match="ai.evidence"):
        Incident.model_validate(incident)
    ai["evidence"] = "The owner suspects AI based on timing alone."
    saved = loads(dumps(Incident.model_validate(incident), "incident"))
    assert saved["ai"]["involvement_confidence"] == "low"
    ai["involvement_confidence"] = "suspected"
    with pytest.raises(pydantic.ValidationError, match="involvement_confidence"):
        Incident.model_validate(incident)


def test_canonical_yaml_is_stable(incident):
    out = dumps(Incident.model_validate(incident), "incident")
    assert dumps(Incident.model_validate(loads(out)), "incident") == out
    assert "schema_version: 2\n" in out
    # Plain YAML 1.1 readers get the same values: "yes" is quoted, dates parse as dates.
    assert yaml.safe_load(out)["outcome"]["veris"]["confidentiality"]["value"] == "yes"
    assert "sources: [S001]" in out


def test_incident_without_steps_still_requires_explicit_version(incident):
    incident.pop("steps")
    saved = loads(dumps(Incident.model_validate(incident), "incident"))
    assert saved["schema_version"] == 2
    assert "steps" not in saved
    assert Incident.model_validate(saved).steps == []
    saved.pop("schema_version")
    with pytest.raises(pydantic.ValidationError, match="schema_version"):
        Incident.model_validate(saved)


@pytest.mark.parametrize("version", [None, 1, 3, "1", "2", True, False, 2.0, [2]])
def test_incident_version_is_strict(incident, version):
    with pytest.raises(pydantic.ValidationError, match="schema_version"):
        Incident.model_validate({**incident, "schema_version": version})


def test_incident_schema_requires_version_and_step_evidence():
    schema = schema_for("incident")
    assert "schema_version" in schema["required"]
    version = schema["properties"]["schema_version"]
    assert version["const"] == 2 and version["type"] == "integer"
    assert "default" not in version
    assert schema["additionalProperties"] is False
    assert "steps" not in schema["required"]
    step = schema["$defs"]["Step"]
    assert {"note", "sources"} <= set(step["required"])
    assert "checked" not in step["required"]
    assert step["properties"]["note"]["pattern"] == r"\S"
    assert step["properties"]["sources"]["minItems"] == 1


def test_yaml_12_scalars():
    assert loads("a: yes\nb: no\nc: 2026-09-18\nd: true") == {"a": "yes", "b": "no", "c": "2026-09-18", "d": True}


def test_date_objects_accepted(incident):
    incident["dates"]["disclosed"] = __import__("datetime").date(2026, 10, 28)
    assert Incident.model_validate(incident).dates.disclosed == "2026-10-28"


@pytest.mark.parametrize(
    "patch, message",
    [
        ({"kind": "target"}, "not a valid kind"),
        ({"victims": [{"sector": ["finance_insurance"]}]}, "needs org or description"),
        ({"victims": [{"org": "x", "sector": ["banking"]}]}, "not a valid sector"),
        ({"dates": {"activity": {"start": "2026-10", "end": "2026-09-30"}}}, "before start"),
        ({"dates": {"disclosed": "2026-13"}}, "invalid month"),
        ({"victim_countries": {"value": ["XXX"]}}, "alpha-3"),
        ({"sources": [{"ref": "S001"}]}, "exactly one primary"),
        ({"status": "merged"}, "requires merged_into"),
        ({"unexpected": 1}, "Extra inputs"),
        ({"techniques": []}, "Extra inputs"),
        ({"techniques": [{"id": "T1190"}], "steps": []}, "Extra inputs"),
        ({"steps": [{"id": "T1190", "note": "Example", "sources": ["S001"]}]}, "should match pattern"),
        (
            {"ai": {"role": "attacker_operated_agent", "models": [{"ref": "x", "status": "reported", "basis": "timeline"}]}},
            "inferred links only",
        ),
        ({"steps": [{"id": "step-001", "techniques": ["T19"], "note": "Example", "sources": ["S001"]}]},
         "should match pattern"),
        ({"vulnerabilities": [{"zero_day": True}]}, "needs a cve or a product"),
        ({"responses": [{"type": "arrest", "count": -1}]}, "greater than or equal to 0"),
        ({"ai": {"role": "attacker_operated_agent", "unnamed_harnesses": True}}, "also list a harness"),
    ],
)
def test_invalid_incidents(incident, patch, message):
    with pytest.raises(pydantic.ValidationError, match=message):
        Incident.model_validate({**incident, **patch})


def test_model_tree_rules():
    Model.model_validate({"id": "deepseek", "name": "DeepSeek", "level": "family", "developer": "deepseek"})
    Model.model_validate({"id": "deepseek-v4", "name": "DeepSeek V4", "level": "model", "parent": "deepseek"})
    with pytest.raises(pydantic.ValidationError, match="needs derived_from"):
        Model.model_validate({"id": "x", "name": "X", "level": "derivative", "parent": "deepseek"})
    with pytest.raises(pydantic.ValidationError, match="no parent"):
        Model.model_validate({"id": "x", "name": "X", "level": "family", "parent": "deepseek"})


def test_lead_rules():
    Lead.model_validate({"id": "L001", "verdict": "excluded", "reason": "Not agentic."})
    with pytest.raises(pydantic.ValidationError, match="needs records"):
        Lead.model_validate({"id": "L002", "verdict": "added"})
    with pytest.raises(pydantic.ValidationError):
        Lead.model_validate({"id": "AR01", "verdict": "pending"})


def test_vocabularies_are_clean():
    for name, vocab in all_vocabularies().items():
        for entry in vocab.entries:
            assert entry.label, f"{name}.{entry.id} has no label"
            assert all(v is not None for v in entry.extra.values()), f"{name}.{entry.id} has a broken key"


def test_schema_files_match_models():
    assert drift() == [], "run `acr schema` and commit schema/"
