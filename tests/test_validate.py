import shutil
from pathlib import Path

from acr import io
from acr.models import Incident, Model, Source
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
