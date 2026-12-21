"""Entity tables: organizations, actors, harnesses, models, sources, leads."""

from __future__ import annotations

from pydantic import Field, model_validator

from ..vocab import term
from .common import (
    Assessed,
    Country,
    IncidentId,
    LeadId,
    PartialDate,
    Slug,
    SourceId,
    Strict,
    Url,
)

# ---------------------------------------------------------------- organizations


class OrgCountry(Assessed):
    value: Country | None = None


class Organization(Strict):
    """Victims, AI labs, vendors, agencies and publishers share one table."""

    id: Slug
    name: str
    aliases: list[str] = []
    org_type: term("org_type") | None = None
    country: OrgCountry | None = None
    sector: list[term("sector")] = Field([], description="Broad sectors the organization is in.")
    sector_detail: str | None = Field(None, description="Line of business in specific terms.")
    parent_org: Slug | None = None
    website: Url | None = None
    note: str | None = None


# ---------------------------------------------------------------- actors


class Alias(Strict):
    name: str
    by: str | None = Field(None, description="Who uses this name (vendor or agency).")


class StateNexus(Assessed):
    value: Country


class OperatingOrigin(Assessed):
    value: Country


class ActorRelation(Strict):
    actor: Slug
    relation: str = Field(description="overlaps_with, subgroup_of, renamed_from, affiliate_of …")
    note: str | None = None


class ActorExternalIds(Strict):
    mitre_attack_group: str | None = None
    misp_galaxy: str | None = None


class Actor(Strict):
    """A named, persistent threat cluster. Report-local labels stay on incidents."""

    id: Slug
    name: str
    aliases: list[Alias] = []
    actor_type: term("actor_type") | None = None
    state_nexus: StateNexus | None = None
    operating_origin: OperatingOrigin | None = None
    motivation: list[str] = []
    external_ids: ActorExternalIds = ActorExternalIds()
    related: list[ActorRelation] = []
    note: str | None = None


# ---------------------------------------------------------------- harnesses


class Harness(Strict):
    id: Slug
    name: str
    aliases: list[str] = []
    category: term("harness_category")
    purpose: term("harness_purpose") = "unknown"
    derived_from: Slug | None = Field(None, description="Base harness for forks and derivatives.")
    maintainer: Slug | None = None
    open_source: bool | None = None
    repo: Url | None = None
    note: str | None = None


# ---------------------------------------------------------------- models


class Model(Strict):
    """A node in the model tree: family → series → model → derivative.

    A node's family is found by following parent and derived_from up to a family node.
    """

    id: Slug
    name: str
    level: term("model_level")
    parent: Slug | None = Field(None, description="The next node up: a series or family.")
    derived_from: Slug | None = Field(None, description="For derivatives: the model it was modified from.")
    modification: term("model_modification") | None = None
    developer: Slug | None = Field(None, description="Organization id of the lab, for families and lab-made nodes.")
    weights: term("model_weights") = "unknown"
    identifiers: list[str] = Field([], description="Model strings and API identifiers seen in the wild.")
    note: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.level == "family":
            if self.parent is not None or self.derived_from is not None:
                raise ValueError("a family node has no parent or derived_from")
        elif self.parent is None and self.derived_from is None:
            raise ValueError("non-family nodes need a parent or derived_from")
        if self.level == "derivative" and not self.derived_from:
            raise ValueError("a derivative needs derived_from")
        return self


# ---------------------------------------------------------------- sources


class Source(Strict):
    id: SourceId
    url: Url
    title: str | None = None
    publisher: Slug | None = Field(None, description="Organization id of the publisher, when known.")
    author_type: term("author_type") | None = None
    published: PartialDate | None = None
    updated: list[PartialDate] = Field([], description="Dates of later revisions.")
    language: term("language") | None = None
    retrieved: PartialDate | None = None
    access: term("source_access") = "open"
    archive_url: Url | None = None
    capture_sha256: str | None = None
    note: str | None = None


# ---------------------------------------------------------------- leads


class Lead(Strict):
    """A report that may describe an incident, and the outcome of checking it."""

    id: LeadId
    title: str | None = None
    reported: PartialDate | None = Field(None, description="When the report appeared.")
    urls: list[str] = Field([], description="The report and its original sources.")
    found_via: str | None = Field(None, description="Where we came across it, e.g. an incident index, feed or tip.")
    verdict: term("lead_verdict") = "pending"
    records: list[IncidentId] = Field([], description="Records it was added to, duplicates or folded into.")
    reason: str | None = Field(None, description="Why it got this verdict.")
    checked: PartialDate | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.verdict in ("added", "duplicate", "folded_in") and not self.records:
            raise ValueError(f"verdict {self.verdict!r} needs records")
        return self
