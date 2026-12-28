# Methodology

How records are chosen, sourced and coded. [docs/fields.md](docs/fields.md) gives the exact fields and allowed values.

## Scope and inclusion

The register covers publicly reported intrusions, exploitation attempts and malicious reconnaissance in which AI took part, from 2024 onward. It is ongoing.

A case is included when its original sources show either of the following:

- an AI agent or model carrying out intrusion or exploitation steps; or
- the victim, a government body or police stating that AI tools or agents were used in the intrusion.

Malware that asks a model for commands during an intrusion and runs them counts as a model carrying out intrusion steps (`ai.role: runtime_model_malware`).

A case is excluded when:

- AI only built or wrote the attacker's tools;
- AI was used only to find bugs offline;
- the AI link comes only from the attacker or from uninvolved commentators;
- the activity is fraud, phishing or extortion messaging without an intrusion.

Intrusions that a source lists as part of a wider AI-driven campaign, where neither the source nor the victim ties AI to that intrusion, are kept as context with `ai.role: unconfirmed` (for example the AI-platform disclosures in Wiz's Black October list). They are not evidence of AI use: leave them out when counting AI-driven intrusions.

### Unsanctioned agents

The register includes intrusions and attempts by AI agents acting without authorization where no attacker directed the harm. These include models run by AI developers or evaluators that reached real systems (for example evaluation escapes), and agents run by security vendors, researchers, bug-bounty participants or users that went beyond an authorized scope.

They are coded `ai.role: unsanctioned_agent`. `actor.type` says who ran the agent (`ai_developer`, `researcher_or_vendor`, `individual_user`), and `authorization` describes the setting. Filter on `ai.role` to separate these from attacker-driven activity.

## Sources

- Records rest on owner disclosures, government records, investigator reports and attributed reporting.
- Each record has exactly one primary source, and supporting sources as needed. Source roles (`sources[].role`) also mark sources that support a country assignment, an attribution, or a model identification or estimate.
- Public reporting only. Copies of articles are not stored in this repository; a source may carry an archive link and a capture checksum.
- Candidates whose original source is unavailable (behind a login, video-only or blocked) stay as leads and are not counted.

## Leads and deduplication

Every candidate becomes a lead (`data/leads/`) with a verdict: added, duplicate, folded in, merged, excluded, source unavailable or pending. Candidates come from searches, vendor and government reporting, reviews, and Frank Ully's AI hacking incidents index (ully.com, CC BY 4.0). Each candidate is checked against the original sources it names. The index itself is never cited as evidence.

A lead is matched against existing records by source URL, victim, date and actor:

- A match is logged as a duplicate and not added again. New detail from it is folded into the existing record.
- Entries describing the same intrusion are merged into one record. The other keeps its id with `status: merged` and `merged_into`.
- Possible overlaps the sources cannot resolve go in `relationships` and `quantities_note` on both records.

## Structure: records, campaigns and operations

- `kind` says what a record describes:
  - `campaign`: a source's aggregate findings about one operation;
  - `incident`: activity against one victim or target;
  - `cohort`: a group of victims or attempts reported together;
  - `aggregate`: counts across many operations, such as a government advisory;
  - `observation`: telemetry such as honeypot or provider-side sightings.
- `parent` places a record inside a campaign or cohort. Campaign totals include their children.
- An **operation** is a record with no parent together with everything under it. The build computes operations: unions of countries, harnesses, models and origins, the strongest confidentiality outcome and the widest dates.
- Government advisories (FBI, CISA, NCSC UK and others) are `aggregate` records. They overlap named-victim and vendor records and are not additive with them.

## Counts

- Each count is a `quantities` entry. It keeps the source's unit (organizations, targets, accounts, tenants, panels, projects, credentials, records, requests, money), its comparator and qualifier ("more than", "up to"), what happened to the counted items, its scope or time window, and the source's own words.
- Different units are never added together. A campaign's organizations and its panels or projects are separate counts.
- Overlapping populations are described in `quantities_note`. Only counts marked `additive: true` may be summed into victim totals.
- Money, downtime and people notified are quantities too: give the currency or unit and the outcome (for example `unit: USD`, `outcome: stolen`).

## AI involvement

- `ai.role` says how AI took part:
  - `attacker_operated_agent`: the attacker's own agent;
  - `runtime_model_malware`: malware that queries a model;
  - `manipulated_victim_agent`: the victim's agent was hijacked;
  - `unsanctioned_agent`;
  - `ai_use_stated_unspecified`: AI use stated with no detail;
  - `unconfirmed`: listed in a source's account of a wider AI-driven campaign, with no source tying AI to this intrusion;
  - `none`: manual activity recorded within a campaign.
- `ai.evidence` states the observed artifacts or the investigator's assessment, and who makes it.
- `ai.involvement_confidence` is an optional assessment by the register of whether AI took part in this activity. Use `low` for indirect evidence with plausible alternatives, `medium` for reasonable evidence with gaps and `high` for strong, specific evidence. Explain the assessment in `ai.evidence`. Omission means unrated. The rating applies only to this record. A well-documented breach can have low confidence in AI involvement. The rating leaves the source’s own wording, individual step assessments and inclusion in counts unchanged.
- `ai.autonomy` records how much a human directed the agent. `ai.phases` records the phases described in the case and who carried them out. The phase chart and performer coverage count only phases with an identified performer.
- Harnesses or platforms examined as targets go in `ai.targeted_platforms`, separate from the attacker's own harnesses.

### Steps and outcomes

An action has one entry in `steps`, with its own evidence, performer and result. The [structural migration](docs/migrations/steps-v2/README.md) preserved each legacy mapping separately. The [step review](docs/step-review/README.md) and [mapping audit](docs/mapping-audit/README.md) identify repeated observations and document the evidence available at each review. The [follow-up ledger](docs/evidence-recovery/README.md) traces the outstanding observations through new evidence, narrower claims, splits and joins. A review date applies to the claim as written. A reviewed question or configuration alone cannot establish execution.

- **Mappings.** ATT&CK and ATLAS mappings are editorial classifications unless a source supplies them. A technique can occur in a test or an unsuccessful attempt. Record a primary `tactic` only when the evidence identifies the objective. The [pinned catalogs](schema/mitre/README.md) list which tactics a technique can serve. Historical `ai.phases` retain the older Defense Evasion category. Enterprise 20.1 distinguishes Stealth (`TA0005`) and Defense Impairment (`TA0112`). No automatic conversion is made.
- **Performer.** The default is `unknown`. A case's AI role, named model or harness alone cannot identify the performer. An inference needs evidence for that particular action, such as logs or an investigator's account. Apply the same standard to `model_refs` and `harness_refs`. A model listed solely as an alternative or on the basis of tool prevalence is ineligible.
- **Result.** Judge the immediate objective of this action. For discovery, identify what was learned. For initial access, look for evidence that access was gained. For exfiltration, look for evidence of transfer. Attempting the action or succeeding elsewhere in the operation cannot establish its result. Use `succeeded` for achievement, `partially_succeeded` for part of a single objective, and `failed` for documented failure without an established intervention. Omit an unestablished result, even after review.
- **Intervention.** Use `blocked` when a defense prevented completion. A documented model refusal or provider safeguard counts. Name the type in `intervention` when known. A later account suspension alone cannot establish that a preceding action was blocked.
- **Aggregates.** Separate attempts when the evidence allows. If a report combines inseparable attempts, mark `aggregate: true`. Use `mixed` for a documented combination of successful and unsuccessful attempts. Retain reported counts and denominators in `quantities` with the local `step_id` and original scope.
- **Counting.** Count each step once regardless of its mappings. If the same action appears in another record of the same operation, link the duplicate directly to the canonical occurrence with `same_as`, such as `C001/step-001`. Count that occurrence once in an operation summary. An aggregate covering several targets is distinct from a single target's step. Do not sum overlapping populations.

Step outcomes are separate from the incident's overall `outcome`. Compare like tactics and show unknowns and sample sizes. Disclosure patterns vary. Victims may report completed actions more often, while vendors and honeypots may observe more blocked attempts. The [outcome charts](docs/step-charts/README.md) use the primary tactic of each checked canonical step in the attacker view, with separate panels for ATT&CK and ATLAS. Each percentage uses known outcomes in that row. Display counts alone below ten known outcomes. The data tables retain unknowns and the denominator.

### Harnesses

`ai.harnesses` links to harness entities. Each link is reported (with how firmly the source says it) or inferred.

- Forks link to their own entity, with `derived_from` pointing to the original. The build groups forks under the root harness as its family.
- A developer's or evaluator's own training or evaluation environment is a harness with `category: developer_eval_harness`.
- If the sources say other harnesses were used without naming them, set `ai.unnamed_harnesses: true`.

### Models

`ai.models` links to the most specific model node the evidence supports, from family to version to derivative (for example a modified build of an open-weight model).

- **Reported links** (`status: reported`): a source identifies the model for at least part of the record. This includes a model an investigator identified across the relevant workers of a shared deployment.
- **Inferred links** (`status: inferred`): our estimate. Each carries a `confidence` and a `basis`.
  - `high`: a consistent worker label, a deployed configuration, or a single campaign family.
  - `medium`: a strong but indirect match.
  - `low`: weaker clues, such as an operator's history, a self-report or a tentative campaign link.
  - These labels are qualitative.
- **Bases** for an inferred link:
  - `shared_deployment`
  - `configuration`
  - `related_activity`
  - `parent_campaign`
  - `tool_prevalence`: a model's share in a tool's other deployments
  - `timeline`
  - `indirect_clue`
- `tool_prevalence` and other comparison-only estimates have no model link to the individual case. Exclude them when you measure use by model.
- Candidates the evidence cannot separate are all linked with `alternative: true`.
- `ai.model_note` keeps the evidence as a whole: alternatives, tests, configured fallbacks and conflicting accounts. Model-evidence sources are linked with role `model_evidence`.
- A named service, test, target or client alone does not establish model use. Counts of model profiles or entries in a tool measure neither model calls nor victims.

## Model safeguards

`ai.safeguards` is a sourced assessment with separate lists for model `methods`, `client_controls` and `access_routes`. The [vocabulary](docs/fields.md#safeguard) limits each list to the appropriate category. Keep outcome and performer on the action.

- **Safeguards.** Record the method when evidence ties it to this activity. Distinguish changes to an agent client from changes to the underlying weights. A model change qualifies only when linked to a restriction or refusal. An agent's normal division of work does not establish evasion.
- **Client controls.** Record reduced human approvals separately from changes to other client safety controls. Unattended operation alone does not establish that a control was changed.
- **Access.** Self-hosting, use of a stolen model account or key, and an unofficial relay describe how the operator reached the model. Each can coexist with intact content safeguards. A public model name, a compatible API, an ordinary router or a key found on a victim system is insufficient by itself.
- **No bypass needed.** Reserve `none_needed` for positive evidence of compliance without circumvention. A successful intrusion with no description of the model's behavior leaves the method unknown.

Use the note to separate what was attempted, what the model did and what remains uncertain. Use `attempted_only` for an identifiable method evidenced only in blocked attempts, requests to a decoy or attempts with no evidence of delivery. Include the source and the outcome. If the same method is also documented in use in this record, list it once in its established category and describe mixed results in the note. A method alone does not measure success.

An assessment with no classified findings can carry cited evidence of a refusal, a test configuration or a campaign finding that cannot be assigned to the individual case. Leave the entire assessment empty where no relevant evidence is available. A refusal by a target website is unrelated to model safety.

Keep an assessment on the campaign unless the source connects it to a child or explicitly covers the shared deployment used for that event. A source may report a claim without independently verifying it. Check `source_confidence` for reported findings and `confidence` for register inferences. The `checked` date refers to the assessment, independent of the incident date.

Use `steps[].safeguard_refs` only for a finding evidenced on that action. Both reviews need dates and a shared citation. Where an access route, change in controls or model behavior is only documented at incident level, keep it there. A recovery of credentials alone does not establish access to a model.

The incidents export includes `safeguard_methods`, `client_controls`, `model_access_routes`, `safeguard_attempted_only` and `safeguard_none_needed` alongside the shared evidence. The [migration report](docs/safeguard-migration/README.md) explains the normalized tables and source reconciliation. The three charts separate methods, controls and routes. Each record counts once per established finding. Attempts without documented use are counted separately. Only the model chart breaks results down by model family. Use `total_operations` once per finding.

## Actors

`actor.label` gives the actor as the source names it. Named, persistent actors also link to an actor entity (`actor.refs`): designations, group names, brands and tracked handles. Real people's names, report-local letters ("attacker B") and hedged attributions do not get actor entities. Arrests are recorded as counts, never names.

`actor.type`:

- **criminal**: any of the following:
  - a named criminal or ransomware group;
  - an arrest or identification by police;
  - a ransom or extortion demand, or a ransomware deployment;
  - fraud or resale of stolen access;
  - an explicit assessment of financial motivation by the reporting organization.
- **state_linked**: a government, investigator or the victim attributes the activity to a state or a state-nexus group. Assessments worded as suspected, likely or low confidence count; `actor.attribution` gives the wording and `source_confidence` its strength.
- **hacktivist_vigilante**: self-described or source-described ideological or vigilante intrusions.
- **insider**: an identified insider.
- **ai_developer**, **researcher_or_vendor**, **individual_user**: who ran an unsanctioned agent.
- **unattributed**: any of the following:
  - no actor assessment;
  - aggregates mixing actor classes;
  - descriptions of capability alone ("consistent with a nation-state");
  - thefts of funds without an actor assessment.

Records nested in a campaign take the campaign's actor type when the source attributes at campaign level. The build takes an operation's actor type from its root record.

### Attacker origin (best guess)

`actor.origin` names the countries or regions the attacker most likely operates from. It uses the strongest cue in the cited sources, in this order:

1. law-enforcement action (arrest or identification)
2. attribution by an investigator or government
3. a stated actor location
4. an identified operator
5. a reported suspicion
6. the operator's language
7. working hours or time-zone settings
8. infrastructure that the source itself reads as the attacker's location
9. target selection
10. tooling and context

`actor.origin.cues` lists every cue used, and the note gives the evidence and its source.

- Languages map to their main country: Chinese to China, Russian to Russia, Portuguese to Brazil, French to France, Turkish to Turkey, Indonesian to Indonesia, Ukrainian to Ukraine.
- English gives no guess. Spanish needs a country-specific cue, otherwise a region is given.
- Rented servers, VPNs, proxies, model providers, public tools and a tool's interface language are never used on their own. Hosting countries go in `actor.infrastructure_countries`.
- A time zone alone gives a region.
- A guess may rest on a linked record that covers the same intrusion; the note names it.
- For unsanctioned agents, origin is the country of the organization or person that ran the agent. Where a third-party evaluator ran it, it is the evaluator's country.
- An empty origin means the sources give no cue. Notes flag weak guesses.

`actor.language` is the operator's working language, from the same evidence. It is `not_applicable` where a developer's own model acted.

## Victims and geography

- `victims` lists the affected organizations. Named victims link to an organization entity; unnamed ones are described ("a regional bank"). `role` separates direct victims from downstream ones.
- `sector` says what each victim does, as one or more terms from the `sector` vocabulary. The terms follow the 2022 NAICS top-level sectors, which VERIS also uses for victim industry, with technology split more finely (software and IT, telecommunications, media and online platforms), plus `individuals` for people, `decoy` for honeypots and `unknown` when the sources were checked and none says. What decides is the victim's activity, not its owner: a state-owned power company is `energy_utilities`, a university hospital `health_care`. A victim entry takes its organization's sector when it has none of its own.
- `sector_detail` keeps the line of business in specific words ("State government (unemployment insurance)", "Hotel booking software"), so the fixed terms never replace what the source said. Charts count the terms; the CSV of incident victims carries both.
- `victim_countries` gives the countries of the affected organizations or the source-defined targets, as ISO 3166-1 alpha-3 codes, or regions when no country is given. Its note explains the assignment.
- A named platform with no stated country takes its legal operator's country from a cited legal page (source role `location_basis`). Customers in other countries stay unallocated.
- Where the sources name no victim country, an index's country assignment may be used, and the note says so.

## Dates

- `dates.activity` is when the activity happened, at year, month or day precision. Leave it out when the sources don't say. A report's publication date is never used as the activity date.
- `dates.discovered`, `dates.disclosed` and `dates.contained` are separate events. `disclosed` is when the activity first became public, so it bounds undated activity.
- Later owner statements update earlier impact descriptions. Each count carries `as_of` and its source date.

## Outcomes (VERIS)

Each record maps reported effects to the VERIS attributes:

- **Confidentiality / possession** (`outcome.veris.confidentiality`):
  - `yes`: non-public data was accessed or disclosed.
  - `potentially`: exposure or loss of control is established, but reading or disclosure is unconfirmed.
  - `no`: requires an explicit observation of no disclosure.
  - `unknown`: the report is insufficient.
  - Data types use the VERIS enumerations.
- **Integrity / authenticity**: observed unauthorized changes.
- **Availability / utility**: observed loss of service or use.
- For integrity and availability, `unknown` means the effect is unspecified, and `none_observed` means an explicit observation with no such effect.
- Failed or proposed actions are not coded as achieved effects.
- Campaign outcomes summarize effects reported within the campaign and may apply to a subset of targets. Case-level evidence stays in the child records.

VERIS labels are the register's standardized mapping of the cited reporting: the sources support the facts, and VERIS supplies the vocabulary. See <https://verisframework.org/attributes.html> and <https://verisframework.org/enums.html>.

## Discovery and response

- `discovery_route` says how the activity first came to light: exposed operator infrastructure, victim disclosure, incident response, vendor telemetry, developer disclosure, honeypot or law enforcement. `detection` adds who detected it and how.
- `responses` records what happened afterwards: AI-provider bans and reports, arrests (count only), charges, takedowns, sanctions, and regulator notices or actions.

## Verification

- `provenance.verification` records how far a record was checked: structural checks only, re-read against its sources, or independently verified.
- Each assessment can carry `checked`, the date its sources were last re-read. An edit date is not a verification date.

## Known limits

- Coverage depends on what is reported publicly in languages the maintainers can read. Some reporting was available only through summaries.
- Anonymous cases reported by different investigators can describe overlapping populations.
- Model and origin estimates are qualitative judgements. Each carries its basis, so you can filter to reported values only.
