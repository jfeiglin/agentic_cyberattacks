"""The dashboard's numbers must equal the records they open, and its sentences must follow the numbers."""

import json

import pytest

from acr.build.tables import all_tables, split_cell
from acr.validate import load
from acr.viz import dashboard as D
from acr.viz.dashboard import CASES, dashboard_data, trend

from test_viz import incident, synthetic

STAMP = ("123abcd", "2026-12-23")


def build(tables, stamp=STAMP):
    return dashboard_data(tables, {r["id"]: r["operation"] for r in tables["incidents"]}, stamp)


def section(data, id_):
    return next(s for s in data["sections"] if s["id"] == id_)


def text(data, parts):
    return "".join(p if isinstance(p, str) else str(data["findings"][p["finding"]]["count"]) for p in parts)


def months(*counts, artex=()):
    """Attacks disclosed in each month from September 2026, the first ``artex`` of them using ARTEX."""
    tables = synthetic()
    tables["incidents"], tables["incident_harnesses"], tables["incident_countries"] = [], [], []
    for k, n in enumerate(counts):
        for i in range(n):
            id_ = f"C{k + 1}{i:02d}"
            tables["incidents"].append(incident(id_, id_, "attacker_operated_agent", f"2026-{9 + k:02d}-05"))
            if i < (artex[k] if artex else 0):
                tables["incident_harnesses"].append({"incident": id_, "family": "artex", "status": "reported"})
    return tables


@pytest.fixture(scope="module")
def tables():
    ds = load()
    assert not ds.errors
    return all_tables(ds)


@pytest.fixture(scope="module")
def live(tables):
    return build(tables)


def test_counts_equal_the_operations_of_their_records(live, tables):
    operation = {r["id"]: r["operation"] for r in tables["incidents"]}
    for key, f in live["findings"].items():
        assert f["count"] == len({operation[i] for i in f["records"]}), key
        assert len(f["records"]) == len(set(f["records"])), key


def test_scopes_never_mix(live, tables):
    role = {r["id"]: r["ai_role"] for r in tables["incidents"]}
    for key, f in live["findings"].items():
        roles = {role[i] for i in f["records"]}
        assert not roles & {"unconfirmed", "none"}, key
        if key == "agents" or key.startswith(("runner:", "agent-damage:")):
            assert roles == {"unsanctioned_agent"}, key
        else:
            assert "unsanctioned_agent" not in roles, key


def test_counts_match_the_built_tables(live, tables):
    attacks = [r for r in tables["incidents"]
               if r["ai_role"] not in ("unconfirmed", "none", "unsanctioned_agent")]
    ids = {r["id"]: r["operation"] for r in attacks}
    count = {k: f["count"] for k, f in live["findings"].items()}
    assert count["attacks"] == len(set(ids.values()))

    def ops(test):
        return len({r["operation"] for r in attacks if test(r)})
    for vector in D.ACCESS:
        assert count.get(f"access:{vector}", 0) == ops(lambda r: vector in split_cell(r["initial_access"]))
    assert count["damage:exposed"] == ops(lambda r: r["confidentiality"] == "yes")
    assert count["damage:interruption"] == ops(lambda r: "interruption" in split_cell(r["availability"]))
    countries = {(c["country"], ids[c["incident"]]) for c in tables["incident_countries"] if c["incident"] in ids}
    assert count["victim:USA"] == sum(c == "USA" for c, _ in countries)
    assert live["countries"] == len({c for c, _ in countries})
    for known, missing in (("access:known", "unknown:access"), ("origin:known", "unknown:origin"),
                           ("victim:known", "unknown:country"), ("damage:known", "unknown:exposure")):
        assert count[known] + count[missing] == count["attacks"]


def test_every_attack_has_one_place_in_the_monthly_chart(live):
    count = {k: f["count"] for k, f in live["findings"].items()}
    rows = section(live, "changing")["panels"][0]["months"]
    assert len(rows) == 12 and [r["month"] for r in rows if r["partial"]] == ["2026-12"]
    assert all(count[r["total"]] == count[r["highlight"]] + count[r["other"]] for r in rows)
    assert (sum(count[r["total"]] for r in rows) + count["month:earlier"] + count["month:undated"]
            == count["attacks"])


def test_examples_are_public_agent_cases(live):
    cases = next(p for p in section(live, "agents")["panels"] if p["kind"] == "cases")["cases"]
    assert [c["id"] for c in cases] == list(CASES)
    assert all(c["id"] in live["findings"]["agents"]["records"] and c["disclosed"] for c in cases)


def test_operations_use_the_first_disclosure_and_strongest_scope():
    data = build(synthetic())
    f = data["findings"]
    assert f["attacks"] == {"group": "Attacks", "label": "All attacks involving AI", "count": 1,
                            "records": ["C1", "C2"]}
    assert f["month:2026-10:artex"]["records"] == ["C1", "C2"] and f["month:2026-11"]["count"] == 0
    assert f["damage:exposed"]["records"] == ["C2"]
    assert f["agents"]["records"] == ["C3"]
    assert "victim:FRA" not in f  # AI use is unconfirmed there
    assert "origin:language" in f and f["origin:language"]["count"] == 0  # another record adds attribution


def test_only_public_records_appear():
    data = dashboard_data(synthetic(), {"C1": "C1", "C3": "C3"}, STAMP)
    assert {i for f in data["findings"].values() for i in f["records"]} == {"C1", "C3"}


@pytest.mark.parametrize("values,move", [([1, 2, 3], "rose"), ([1, 1, 3], "rose"), ([3, 2, 1], "fell"),
                                         ([2, 2, 2], "held"), ([1, 3, 2], "varied")])
def test_trend(values, move):
    assert trend(values) == move


@pytest.mark.parametrize("counts,expected", [
    ((1, 2, 3, 9), "Newly reported attacks rose from 1 in September to 2 in October and 3 in November."),
    ((3, 2, 1, 9), "Newly reported attacks fell from 3 in September to 2 in October and 1 in November."),
    ((2, 2, 2, 9), "Newly reported attacks held at 2 a month from September to November."),
    ((1, 3, 2, 9), "Newly reported attacks: 1 in September, 3 in October and 2 in November."),
])
def test_monthly_answer_follows_complete_months(counts, expected):
    data = build(months(*counts))
    assert text(data, section(data, "changing")["answer"]) == expected


def test_highlighted_tool_has_its_own_trend():
    data = build(months(1, 2, 3, 9, artex=(0, 1, 2, 9)))
    assert "Those using ARTEX, an open-source AI hacking tool, rose from 0 in September to 1 in October and 2 in " \
           "November." in text(data, section(data, "changing")["answer"])


def test_leaders_and_ties():
    tables = months(3)
    for r, route in zip(tables["incidents"], ("phishing", "phishing", "supply_chain")):
        r["initial_access"] = route
    data = build(tables)
    answer = text(data, section(data, "working")["panels"][0]["answer"])
    assert answer == ("The most common way in was phishing: 2 of the 3 attacks where it is known. "
                      "Next was coming through a supplier or dependency, with 1.")
    tables["incidents"][0]["initial_access"] = ""
    data = build(tables)
    assert text(data, section(data, "working")["panels"][0]["answer"]) == (
        "The most common way in was a tie between coming through a supplier or dependency and phishing: "
        "1 each, of the 2 attacks where it is known.")


def test_date_follows_the_data_not_the_commit():
    tables = months(1, 2, 3, 9)
    before, after = build(tables), build(tables, ("abc1234", "2027-02-01"))
    assert before["date"] == after["date"] == "2026-12-05"
    assert before["sections"] == after["sections"] and before["findings"] == after["findings"]
    rows = section(after, "changing")["panels"][0]["months"]
    assert [r["month"] for r in rows if r["partial"]] == ["2026-12"]
    assert build(months())["date"] == STAMP[1]


def test_empty_data_still_builds():
    data = build(months())
    assert data["findings"]["attacks"]["count"] == 0
    assert text(data, section(data, "working")["panels"][0]["answer"]) == "Not known for any attack yet."
    assert "No attacker country" in json.dumps(section(data, "victims"))
