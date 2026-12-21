from functools import partial

from acr import cli, io, new, validate
from acr.models import Incident


def test_new_incident_cli_includes_version_without_steps(tmp_path, monkeypatch):
    data = tmp_path / "data"
    (data / "incidents").mkdir(parents=True)
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(validate, "load", partial(validate.load, data))
    monkeypatch.setattr(new, "scaffold", partial(new.scaffold, data_dir=data))

    assert cli.main(["new", "incident", "--source", "S001"]) == 0
    raw = io.read_raw(data / "incidents/C001.yaml")
    assert raw["schema_version"] == 2
    assert "steps" not in raw
    raw.pop("dates")  # The scaffold leaves dates as TODOs for the author.
    assert Incident.model_validate(raw).steps == []
