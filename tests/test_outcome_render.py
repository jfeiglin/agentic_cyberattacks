"""Chart checks for known denominators, missing results and distinct reporting units."""

import pytest

pytest.importorskip("matplotlib")

from acr.viz import tables as T
from acr.viz.charts import CHARTS


def draw(slug, samples):
    rows = [
        {"incident": "C001", "step_id": f"step-{i:03}", "techniques": "", "performed_by": "unknown",
         "tactic": tactic, "outcome": result, "aggregate": group, "checked": "2026-12-21", "intervention": intervention}
        for i, (tactic, result, group, intervention) in enumerate(samples, start=1)
    ]
    d = T.Data({"incidents": [{"id": "C001", "schema_version": 2,
                               "safeguard_methods": "", "client_controls": "", "model_access_routes": "",
                               "safeguard_attempted_only": "", "safeguard_none_needed": None,
                               "safeguard_status": None, "safeguard_sources": "",
                               "operation": "C001", "ai_role": "attacker_operated_agent"}],
                "operations": [], "incident_steps": rows, "incident_techniques": []})
    chart = next(c for c in CHARTS if c.slug == slug)
    return chart.draw(chart, chart.table(d), "Register")


def test_tactic_labels_and_denominators():
    samples = ([("TA0001", "succeeded", False, None)] * 9
               + [("TA0001", "partially_succeeded", False, None), ("TA0001", "unknown", False, None)]
               + [("AML.TA0004", "succeeded", False, None)] * 9
               + [("AML.TA0004", "unknown", False, None), (None, "unknown", False, None)])
    page = draw("step-outcomes", samples)
    text = [artist.get_text() for artist in page.fig.axes[0].texts]
    assert "MITRE ATT&CK" in text and "MITRE ATLAS" in text
    assert text.count("Initial Access") == 2
    assert "10 / 11" in text and "9 / 10" in text and "0 / 1" in text
    assert "Partial" in text and "Mixed" not in text
    assert sorted(s for s in text if "%" in s) == ["10.0%", "90.0%"]
    assert any("TA0001" in tip and "9 of 10 known" in tip for tip in page.tips.values())
    assert all("%" not in tip for tip in page.tips.values() if "AML.TA0004" in tip)


def test_group_shares_include_mixed_and_exclude_individuals():
    samples = ([("TA0002", "mixed", True, None)] * 2 + [("TA0002", "succeeded", True, None)] * 8
               + [("TA0002", "unknown", True, None), ("TA0002", "succeeded", False, None)])
    page = draw("aggregate-outcomes", samples)
    text = [artist.get_text() for artist in page.fig.axes[0].texts]
    assert "Mixed" in text and "Partial" not in text
    assert "10 / 11" in text and "20.0%" in text and "80.0%" in text
    assert any("1 of 11 outcomes unknown" in tip for tip in page.tips.values())


def test_blocks_remain_in_separate_panels():
    samples = [("TA0002", "blocked", False, "human"), ("TA0002", "blocked", True, None)]
    page = draw("step-interventions", samples)
    assert len(page.fig.axes) == 2
    assert any("Individual actions" in t and "Human intervention" in t for t in page.tips.values())
    assert any("Grouped attempts" in t and "Unspecified intervention" in t for t in page.tips.values())


@pytest.mark.parametrize("slug", ["step-outcomes", "aggregate-outcomes", "step-interventions"])
def test_empty_chart_has_no_estimates(slug):
    page = draw(slug, [])
    assert not page.tips
    assert not page.fig.axes
    assert any(t.get_text().startswith("No ") for t in page.fig.texts)
