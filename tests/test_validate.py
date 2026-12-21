import shutil
from pathlib import Path

import pytest

from acr import io
from acr.models import Actor, Incident, Model, Organization, Source
from acr.validate import fmt, validate

FIXTURES = Path(__file__).parent / "fixtures"


def make_dataset(root: Path) -> Path:
    data = root / "data"
    incident = Incident.model_validate(io.loads((FIXTURES / "incident.yaml").read_text()))
    incident = incident.model_copy(update={"victims": [], "ai": incident.ai.model_copy(update={"harnesses": [], "models": []})})
    io.write(incident, "incident", data)
    io.write(Source(id="S001", url="https://example.org/report"), "source", data)
    io.write(Model(id="deepseek", name="DeepSeek", level="family"), "model", data, data / "models/deepseek/deepseek.yaml")
    return data


def test_clean_dataset(tmp_path):
    data = make_dataset(tmp_path)
    ds, errors = validate(data)
    assert errors == []
    assert len(ds.objects["incident"]) == 1


@pytest.mark.parametrize(("replacement", "problem"), [
    ("", "schema_version"),
    ("schema_version: 1\n", "schema_version"),
    ("schema_version: 2.0\n", "schema_version"),
    ("schema_version: 1\nschema_version: 2\n", "duplicate YAML key"),
])
def test_invalid_version_fails_validation_and_is_never_rewritten(tmp_path, replacement, problem):
    data = make_dataset(tmp_path)
    path = data / "incidents/C999.yaml"
    invalid = path.read_text().replace("schema_version: 2\n", replacement)
    path.write_text(invalid)
    ds, errors = validate(data, check_format=False)
    assert not ds.objects["incident"]
    assert any(problem in e for e in errors)
    changed, errors = fmt(data)
    assert not changed and errors
    assert path.read_text() == invalid


def test_unreviewed_step_cannot_cite_a_comparison_even_alongside_evidence(tmp_path):
    data = make_dataset(tmp_path)
    path = data / "incidents/C999.yaml"
    case = io.read_raw(path)
    case["sources"].append({"ref": "S002", "role": "comparison_only"})
    case["steps"][0]["sources"].append("S002")
    io.write(Incident.model_validate(case), "incident", data)
    io.write(Source(id="S002", url="https://example.org/comparison"), "source", data)
    _, errors = validate(data)
    assert len(errors) == 1
    assert "C999/step-001" in errors[0] and "comparison-only source S002" in errors[0]


def test_steps_and_entity_assessments_resolve_their_sources(tmp_path):
    data = make_dataset(tmp_path)
    case = Incident.model_validate(io.loads((data / "incidents/C999.yaml").read_text()))
    case.steps[0].sources = ["S401"]
    io.write(case, "incident", data)
    io.write(Organization(id="company", name="Company", country={"value": "USA", "sources": ["S402"]}),
             "organization", data)
    io.write(Actor(id="group", name="Group", state_nexus={"value": "USA", "sources": ["S403"]},
                   operating_origin={"value": "USA", "sources": ["S404"]}), "actor", data)
    _, errors = validate(data)
    for field, sid in (("steps", "S401"), ("country", "S402"),
                       ("state_nexus", "S403"), ("operating_origin", "S404")):
        assert any(f"{field}.sources refers to unknown source '{sid}'" in e for e in errors)


def test_detects_problems(tmp_path):
    data = make_dataset(tmp_path)
    # unknown reference
    path = data / "incidents/C999.yaml"
    path.write_text(path.read_text().replace("ref: S001", "ref: S404"))
    # model in the wrong folder
    shutil.move(data / "models/deepseek", data / "models/wrong")
    # file name not matching id, and hand-edited formatting
    (data / "sources/S001.yaml").rename(data / "sources/S002.yaml")
    _, errors = validate(data)
    text = "\n".join(errors)
    assert "unknown source 'S404'" in text
    assert "expected folder 'deepseek'" in text
    assert "does not match id" in text


def test_fmt_restores_canonical_form(tmp_path):
    data = make_dataset(tmp_path)
    path = data / "incidents/C999.yaml"
    path.write_text(path.read_text().replace("value: [GBR]", "value:\n    - GBR"))
    assert any("canonical" in e for e in validate(data)[1])
    changed, errors = fmt(data)
    assert (changed, errors) == (1, [])
    assert validate(data)[1] == []
