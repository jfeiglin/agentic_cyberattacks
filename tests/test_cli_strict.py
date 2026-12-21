"""Command paths must fail visibly if an incident cannot be read."""

from argparse import Namespace

import pytest

from acr import cli, validate


@pytest.mark.parametrize("command", [cli._cmd_new, cli._cmd_lint])
def test_new_and_lint_reject_unsupported_incidents(tmp_path, monkeypatch, capsys, command):
    data = tmp_path / "data"
    path = data / "incidents" / "C999.yaml"
    path.parent.mkdir(parents=True)
    path.write_text("id: C999\nschema_version: 1\ntitle: Legacy\nkind: incident\n")
    original_load = validate.load
    monkeypatch.setattr(validate, "load", lambda: original_load(data))
    assert command(Namespace()) == 1
    output = capsys.readouterr().out
    assert "schema_version" in output and "C999" in output
    assert list(data.rglob("*.yaml")) == [path]
