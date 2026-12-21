"""Incident records: one file per record in data/incidents/."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from ..vocab import term
from .common import (
    Assessed,
    Country,
    DateRange,
    ExternalRef,
    IncidentId,
    PartialDate,
    Place,
    Quantity,
    Region,
    Slug,
    SourceId,
    SourceRef,
    Strict,
)

# ---------------------------------------------------------------- relationships


class Relationship(Strict):
    type: term("relationship")
    record: IncidentId
    note: str | None = None
    sources: list[SourceId] = []


# ---------------------------------------------------------------- AI involvement


class HarnessLink(Assessed):
    """An agent harness or framework the attacker (or the hijacked agent) ran."""

    ref: Slug = Field(description="Harness id (data/harnesses/).")
    version: str | None = None
    reported_as: str | None = Field(None, description="How the source names it, when that differs from the harness name.")


class ModelLink(Assessed):
    """A model the agent ran on, reported by a source or inferred by us."""

    ref: Slug = Field(description="Model id (data/models/). Link the most specific node the evidence supports.")
    role: term("model_role") | None = None
    access_route: term("access_route") | None = None
    provider: Slug | None = Field(None, description="Organization serving the model, when not the developer (a router or reseller).")
    basis: term("model_basis") | None = Field(None, description="For inferred links: what the inference rests on.")
    alternative: bool = Field(False, description="One of several candidates; the evidence does not decide between them.")
    reported_as: str | None = Field(None, description="The model string or name as the source gives it.")

    @model_validator(mode="after")
    def _check(self):
        if self.basis and self.status == "reported":
            raise ValueError("basis is for inferred links only")
        return self


class Agent(Strict):
    architecture: term("agent_architecture") | None = None
    workers: int | None = Field(None, ge=1, description="How many agents or workers ran in parallel, as reported.")
    capabilities: list[term("agent_capability")] = []
    note: str | None = None


class PhaseRole(Strict):
    """Who carried out one phase of the attack."""

    phase: term("attack_phase")
    performed_by: term("performer")
    note: str | None = None
    sources: list[SourceId] = []


class SafeguardBypass(Assessed):
    value: list[term("safeguard_bypass")] = Field(
        [], description="Methods or access routes linked to this record. Empty means no method established. See the note for outcomes."
    )
    attempted_only: list[term("safeguard_bypass")] = Field(
        [], description="Methods documented only in attempts that were blocked, reached a decoy or had no evidence of delivery."
    )

    @model_validator(mode="after")
    def _check_attempts(self):
        if "none_needed" in self.attempted_only or set(self.value).intersection(self.attempted_only):
            raise ValueError("attempted_only cannot include none_needed or repeat an established method")
        if self.attempted_only and not (self.sources and self.note):
            raise ValueError("attempted_only requires sources and a note explaining the outcome")
        return self


class Artifact(Strict):
    """A fingerprint of the agent that defenders can look for."""

    type: term("artifact_type")
    value: str
    note: str | None = None
    source: SourceId | None = None


class AI(Strict):
    role: term("ai_role")
    autonomy: term("autonomy") = "unknown"
    evidence: str | None = Field(None, description="What shows that AI or an agent was used, and who says so.")
    harnesses: list[HarnessLink] = []
    unnamed_harnesses: bool = Field(
        False,
        description="True when the sources say other harnesses were used besides those listed, without naming them. "
        "Leave false when no harness is named at all: an empty list already says that.",
    )
    harness_note: str | None = Field(None, description="On the harness evidence as a whole, e.g. why none is identified.")
    models: list[ModelLink] = []
    model_note: str | None = Field(None, description="On the model evidence as a whole, e.g. why the model is unknown.")
    tools: list[str] = Field([], description="Other tooling named alongside the agent: C2, scanners, exploit kits.")
    targeted_platforms: list[Slug] = Field(
        [], description="Harnesses or agent platforms that were the target of the activity, not used by the attacker."
    )
    agent: Agent | None = None
    phases: list[PhaseRole] = Field([], description="Attack phases described in the case and who carried them out (unknown when not established).")
    safeguard_bypass: SafeguardBypass = SafeguardBypass()
    artifacts: list[Artifact] = []
    failures: str | None = Field(
        None, description="Where the agent went wrong: false claims of success, loops, noise that led to detection."
    )

    @model_validator(mode="after")
    def _check(self):
        if self.unnamed_harnesses and not self.harnesses:
            raise ValueError("unnamed_harnesses is for records that also list a harness; leave harnesses empty instead")
        return self


# ---------------------------------------------------------------- dates


class Dates(Strict):
    activity: DateRange | None = None
    discovered: PartialDate | None = Field(None, description="When the victim or a defender detected the activity.")
    disclosed: PartialDate | None = Field(None, description="When the activity first became public.")
    contained: PartialDate | None = None
    note: str | None = None


# ---------------------------------------------------------------- victims


class Victim(Strict):
    org: Slug | None = Field(None, description="Organization id, when the victim is named.")
    description: str | None = Field(None, description="Who the victim is when unnamed (e.g. 'a regional bank'), or added detail.")
    sector: list[term("sector")] = Field([], description="Broad sectors the victim is in. Empty until assessed; `unknown` when no source says. A named organization's own sector applies when this is empty.")
    sector_detail: str | None = Field(None, description="The victim's line of business in the source's own terms, e.g. 'State government (unemployment insurance)'.")
    role: term("victim_role") = "direct"
    note: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if not (self.org or self.description):
            raise ValueError("a victim needs org or description")
        return self


class VictimCountries(Assessed):
    value: list[Country] = Field([], description="Victim countries (ISO 3166-1 alpha-3).")
    regions: list[Region] = Field([], description="Regions, when the source gives no country.")


# ---------------------------------------------------------------- actor


class ActorType(Assessed):
    value: term("actor_type") = "unattributed"


class AttackerOrigin(Assessed):
    value: list[Place] = Field([], description="Where the operators are based; empty means unknown.")
    cues: list[term("origin_cue")] = Field([], description="What the origin rests on, strongest first.")


class OperatorLanguage(Assessed):
    value: list[term("language")] | Literal["unknown", "not_applicable"] = "unknown"


class ActorInfo(Strict):
    refs: list[Slug] = Field([], description="Actor ids (data/actors/), for named, persistent clusters.")
    label: str | None = Field(None, description="The actor as the source names it, including report-local labels.")
    type: ActorType = ActorType()
    attribution: str | None = Field(None, description="Who attributes the activity, and on what basis.")
    origin: AttackerOrigin = AttackerOrigin()
    language: OperatorLanguage = OperatorLanguage()
    infrastructure_countries: list[Country] = Field([], description="Where attack infrastructure was hosted. Never read as origin.")


# ---------------------------------------------------------------- outcome


class VerisConfidentiality(Strict):
    value: term("confidentiality") = "unknown"
    data: list[term("veris_data")] = []


class Veris(Strict):
    confidentiality: VerisConfidentiality = VerisConfidentiality()
    integrity: list[term("veris_integrity")] = ["unknown"]
    availability: list[term("veris_availability")] = ["unknown"]


class Outcome(Strict):
    summary: str | None = None
    data_access: str | None = Field(None, description="What data or access the attacker obtained.")
    veris: Veris = Veris()
    note: str | None = None


# ---------------------------------------------------------------- provenance


class Vulnerability(Strict):
    cve: Annotated[str, StringConstraints(pattern=r"^CVE-\d{4}-\d{4,}$")] | None = None
    product: str | None = None
    zero_day: bool | None = Field(None, description="Unknown to the vendor when exploited.")
    note: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if not (self.cve or self.product):
            raise ValueError("a vulnerability needs a cve or a product")
        return self


class Technique(Strict):
    id: Annotated[str, StringConstraints(pattern=r"^(T\d{4}(\.\d{3})?|AML\.T\d{4}(\.\d{3})?)$")] = Field(
        description="MITRE ATT&CK (T1190) or ATLAS (AML.T0051) technique id."
    )
    performed_by: term("performer") = "unknown"
    note: str | None = None
    sources: list[SourceId] = Field([], description="Sources for the observed action and its performer, where established.")


class Detection(Strict):
    by: Slug | None = Field(None, description="Organization that detected the activity.")
    method: str | None = Field(None, description="How it was detected, e.g. EDR alert, honeypot, anomalous API usage.")
    note: str | None = None


class Response(Strict):
    """An action taken afterwards by an AI provider, police or a regulator."""

    type: term("response_type")
    by: Slug | None = Field(None, description="Organization that acted.")
    country: Country | None = None
    date: PartialDate | None = None
    count: int | None = Field(None, ge=0, description="How many: accounts banned, people arrested. Never record names.")
    note: str | None = None
    sources: list[SourceId] = []


class Provenance(Strict):
    added: PartialDate | None = None
    last_verified: PartialDate | None = None
    verification: Literal["structural_only", "source_checked", "independently_verified"] | None = None
    note: str | None = None


# ---------------------------------------------------------------- incident


class Incident(Strict):
    id: IncidentId
    schema_version: Literal[1] = 1
    status: term("record_status") = "published"
    merged_into: IncidentId | None = None
    title: str
    kind: term("kind")
    additive: bool | None = Field(None, description="Overrides the kind's default for unique-victim totals.")
    parent: IncidentId | None = Field(None, description="The campaign or cohort this record belongs to.")
    relationships: list[Relationship] = []
    summary: str | None = Field(None, description="What happened, in a few sentences.")
    dates: Dates = Dates()
    ai: AI
    victims: list[Victim] = []
    victim_countries: VictimCountries = VictimCountries()
    actor: ActorInfo = ActorInfo()
    outcome: Outcome = Outcome()
    authorization: str | None = Field(None, description="Authorization or claimed purpose, e.g. a sanctioned test that went out of scope.")
    quantities: list[Quantity] = []
    quantities_note: str | None = Field(None, description="How the counts relate: populations, overlaps, what they leave out.")
    initial_access: list[term("initial_access")] = []
    vulnerabilities: list[Vulnerability] = []
    techniques: list[Technique] = []
    discovery_route: term("discovery_route") | None = None
    detection: Detection | None = None
    responses: list[Response] = []
    sources: list[SourceRef] = []
    external_refs: list[ExternalRef] = []
    provenance: Provenance = Provenance()
    notes: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.status == "merged" and not self.merged_into:
            raise ValueError("status 'merged' requires merged_into")
        if self.merged_into and self.status != "merged":
            raise ValueError("merged_into is only allowed with status 'merged'")
        if self.parent == self.id:
            raise ValueError("a record cannot be its own parent")
        primaries = [s for s in self.sources if s.role == "primary"]
        if self.status == "published" and len(primaries) != 1:
            raise ValueError(f"expected exactly one primary source, found {len(primaries)}")
        return self
