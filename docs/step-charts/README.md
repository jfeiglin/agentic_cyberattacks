# Step outcomes by primary tactic

The three charts use checked actions in the register's attacker scope. A step counts once under its primary tactic, even if several techniques or both frameworks describe it. The tables preserve distinct tactic IDs for ATT&CK and ATLAS. Each includes a row for an unspecified objective when needed.

| Chart | Observations | Operations | Known | Unknown | Blocked |
|---|---:|---:|---:|---:|---:|
| [Individual actions](https://jfeiglin.github.io/agentic_cyberattacks/step-outcomes.svg) | 4,996 | 537 | 3,702 | 1,294 | 80 |
| [Grouped attempts](https://jfeiglin.github.io/agentic_cyberattacks/aggregate-outcomes.svg) | 1,625 | 370 | 1,223 | 402 | 113 |

The [intervention chart](https://jfeiglin.github.io/agentic_cyberattacks/step-interventions.svg) separates model refusals, provider safeguards, other security controls, human intervention and unspecified defenses. A later account suspension does not by itself demonstrate prevention. The [decision table](../step-review/decisions.md) defines completion for each tactic.

These counts include the [follow-up evidence review](../evidence-recovery/README.md) of 21 December 2026. Victim reports can favor completed actions. Vendors and honeypots can capture more blocked and failed attempts. The mix of objectives and reporting sources varies by tactic. These percentages cannot predict an attacker's odds of success.

## How to read a row

Divide each outcome count by **known outcomes for that tactic in that chart**. For example, 484 of 517 individual ATT&CK Initial Access results with known outcomes succeeded. A further 81 results were unknown. The chart displays 93.6% and accounts for all 598 observations. Bars and percentages are suppressed when fewer than 10 outcomes are known. The CSV retains counts, distinct operation counts and percentages to two decimal places, leaving the percentage blank with no known outcomes.

Each inseparable group counts once, regardless of target count. A report combining successes and failures receives `mixed` when the attempts cannot be separated. A single action that achieved part of its objective receives `partially_succeeded`. Operations can contribute to several rows and both charts.

## Reconciliation

| Filter, in order | Individual | Grouped |
|---|---:|---:|
| All recorded steps | 5,587 | 1,771 |
| Outside attacker scope | −398 | −111 |
| Repeated occurrence in scope | −193 | −35 |
| In scope, unchecked | 0 | 0 |
| **Chart observations** | **4,996** | **1,625** |

The attacker view excludes unconfirmed AI involvement, records explicitly reporting no AI involvement and unsanctioned agents. It counts only canonical occurrences. If a campaign repeats an action whose more specific record is outside scope, the duplicate stays excluded. C190's manual workflow in C192 remains available in the full export. Its agent workflow in C191 counts once in the charts. C158's first and second attempts retain separate results and unknown performers.

Run these commands from the repository root at the chart revision. The last check compares every tactic denominator, outcome count, percentage, distinct operation count and intervention category against the SQLite export and checks both regression cases.

```sh
uv run acr build
uv run acr viz --out build/visuals
uv run python docs/step-charts/reconcile.py
```
