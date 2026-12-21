"""Shared types: IDs, partial dates, countries, sources, assessments, quantities."""

from __future__ import annotations

import datetime as dt
import re
from typing import Annotated

import pycountry
from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator

from ..vocab import term

# ---------------------------------------------------------------- base


class Strict(BaseModel):
    """Base for every schema object: unknown keys are errors."""

    model_config = ConfigDict(extra="forbid", validate_default=True)


# ---------------------------------------------------------------- identifiers

IncidentId = Annotated[str, StringConstraints(pattern=r"^C\d{3,}$")]
StepId = Annotated[str, StringConstraints(pattern=r"^step-[0-9]{3,}$")]
SourceId = Annotated[str, StringConstraints(pattern=r"^S\d{3,}$")]
LeadId = Annotated[str, StringConstraints(pattern=r"^L\d{3,}$")]
Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:[-.][a-z0-9]+)*$", max_length=80)]
Url = Annotated[str, StringConstraints(pattern=r"^https?://\S+$")]

# ---------------------------------------------------------------- dates

_PARTIAL_DATE = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def _check_partial_date(value: str) -> str:
    m = _PARTIAL_DATE.match(value)
    if not m:
        raise ValueError(f"{value!r} is not YYYY, YYYY-MM or YYYY-MM-DD")
    year, month, day = m.groups()
    if month and not 1 <= int(month) <= 12:
        raise ValueError(f"{value!r} has an invalid month")
    if day:
        dt.date(int(year), int(month), int(day))  # raises on invalid day
    return value


def _date_to_str(value):
    """Accept date objects from YAML 1.1 readers that convert bare dates."""
    return value.isoformat() if isinstance(value, dt.date) else value


PartialDate = Annotated[
    str,
    BeforeValidator(_date_to_str),
    AfterValidator(_check_partial_date),
    Field(description="A date at year, month or day precision: YYYY, YYYY-MM or YYYY-MM-DD."),
]


def date_precision(value: str) -> str:
    return {4: "year", 7: "month", 10: "day"}[len(value)]


class DateRange(Strict):
    start: PartialDate | None = None
    end: PartialDate | None = None
    note: str | None = Field(None, description="Anything the dates cannot say: ongoing, approximate, how they were derived.")

    @model_validator(mode="after")
    def _ordered(self):
        if self.start and self.end and self.end < self.start[: len(self.end)]:
            raise ValueError(f"end {self.end} is before start {self.start}")
        return self


# ---------------------------------------------------------------- countries

EXTRA_COUNTRY_CODES = {"XKX": "Kosovo"}


def _check_iso3(value: str) -> str:
    if value in EXTRA_COUNTRY_CODES or pycountry.countries.get(alpha_3=value):
        return value
    raise ValueError(f"{value!r} is not an ISO 3166-1 alpha-3 code")


Country = Annotated[str, AfterValidator(_check_iso3), Field(description="ISO 3166-1 alpha-3 code")]
Region = term("region")


def _check_place(value: str) -> str:
    """A country code or a region id."""
    if re.fullmatch(r"[A-Z]{3}", value):
        return _check_iso3(value)
    from ..vocab import load

    if value in load("region").ids:
        return value
    raise ValueError(f"{value!r} is neither an ISO3 country code nor a region id")


Place = Annotated[
    str,
    AfterValidator(_check_place),
    Field(description="ISO 3166-1 alpha-3 country code, or a region id when no country is known"),
]

# ---------------------------------------------------------------- sources


class SourceRef(Strict):
    ref: SourceId
    role: term("source_role") = "supporting"
    section: str | None = Field(None, description="Where in the source, e.g. a heading, page or figure.")
    note: str | None = None


class ExternalRef(Strict):
    """An entry for the same event in another index or database."""

    scheme: str = Field(description="The index or database, e.g. 'VERIS Community Database', 'AIID'.")
    id: str | None = None
    url: Url | None = None


# ---------------------------------------------------------------- assessments


class Assessed(Strict):
    """Fields shared by every judgement: who says it, how strongly, and how sure we are."""

    status: term("assessment_status") | None = Field(None, description="reported: a source states it; inferred: we concluded it.")
    source_confidence: term("source_confidence") | None = Field(None, description="For reported values: how firmly the source states it.")
    confidence: term("confidence") | None = Field(None, description="For inferred values: how sure we are.")
    by: str | None = Field(None, description="Who asserts it, e.g. victim, investigator, government, police.")
    sources: list[SourceId] = []
    note: str | None = None
    checked: PartialDate | None = Field(None, description="Last date the sources were re-read for this claim.")


# ---------------------------------------------------------------- quantities


class Quantity(Strict):
    """A reported count or measurement, kept with its unit, qualifier and scope."""

    value: float | int | None = None
    comparator: term("comparator") = "eq"
    qualifier: str | None = Field(None, description="The source's own qualifier (e.g. 'more than', 'up to'), when it adds to the comparator.")
    unit: str | None = Field(None, description="What one unit is, e.g. organizations, requests, USD.")
    description: str | None = Field(None, description="What was counted, in the source's words.")
    quote: str | None = Field(None, description="The source's exact words for this figure.")
    outcome: str | None = Field(None, description="What happened to the counted items, e.g. breached, blocked, notified.")
    scope: str | None = Field(None, description="Population, time window or denominator.")
    geography: str | None = None
    additive: bool = Field(False, description="May be summed into unique-victim totals.")
    source: SourceId | None = None
    source_section: str | None = None
    source_date: PartialDate | None = None
    as_of: PartialDate | None = None
    step_id: StepId | None = Field(None, description="Step in this record measured by the quantity.")
