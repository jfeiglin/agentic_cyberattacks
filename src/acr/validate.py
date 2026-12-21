"""Validate every record in data/: schema, file names, references, cycles and format."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pydantic
import yaml

from . import io
from .models import KINDS, Incident
from .paths import DATA_DIR
from .taxonomy import get_catalog


@dataclass
class Dataset:
    objects: dict[str, dict[str, object]] = field(default_factory=lambda: {k: {} for k in KINDS})
    paths: dict[tuple[str, str], Path] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def model_family(self, model_id: str) -> str | None:
        """Follow parent and derived_from up to the family node."""
        models = self.objects["model"]
        seen = set()
        while model_id in models and model_id not in seen:
            seen.add(model_id)
            node = models[model_id]
            if node.level == "family":
                return model_id
            model_id = node.parent or node.derived_from
        return None

    def root(self, incident_id: str) -> str:
        incidents = self.objects["incident"]
        seen = set()
        while incidents[incident_id].parent and incident_id not in seen:
            seen.add(incident_id)
            incident_id = incidents[incident_id].parent
        return incident_id


def load(data_dir: Path = DATA_DIR) -> Dataset:
    ds = Dataset()
    for kind, model in KINDS.items():
        for path in io.iter_files(kind, data_dir):
            rel = path.relative_to(data_dir.parent) if data_dir.parent in path.parents else path
            try:
                obj = model.model_validate(io.read_raw(path))
            except pydantic.ValidationError as e:
                for err in e.errors():
                    loc = ".".join(str(x) for x in err["loc"])
                    ds.errors.append(f"{rel}: {loc}: {err['msg']}")
                continue
            except yaml.YAMLError as e:
                ds.errors.append(f"{rel}: not valid YAML: {e}")
                continue
            if path.stem != obj.id:
                ds.errors.append(f"{rel}: file name does not match id {obj.id!r}")
            if obj.id in ds.objects[kind]:
                ds.errors.append(f"{rel}: duplicate {kind} id {obj.id!r} (also {ds.paths[(kind, obj.id)]})")
                continue
            ds.objects[kind][obj.id] = obj
            ds.paths[(kind, obj.id)] = rel
    return ds


def iter_references(ds: Dataset):
    """Every reference between records: (from id, target kind, target id, field)."""
    for inc in ds.objects["incident"].values():
        w = inc.id
        yield w, "incident", inc.parent, "parent"
        yield w, "incident", inc.merged_into, "merged_into"
        for r in inc.relationships:
            yield w, "incident", r.record, "relationships"
        for h in inc.ai.harnesses:
            yield w, "harness", h.ref, "ai.harnesses"
        for h in inc.ai.targeted_platforms:
            yield w, "harness", h, "ai.targeted_platforms"
        for m in inc.ai.models:
            yield w, "model", m.ref, "ai.models"
            yield w, "organization", m.provider, "ai.models.provider"
        for a in inc.actor.refs:
            yield w, "actor", a, "actor.refs"
        for v in inc.victims:
            yield w, "organization", v.org, "victims.org"
        for s in inc.sources:
            yield w, "source", s.ref, "sources"
        for q in inc.quantities:
            yield w, "source", q.source, "quantities.source"
        for assessed in (inc.victim_countries, inc.actor.type, inc.actor.origin, inc.actor.language,
                         *inc.ai.harnesses, *inc.ai.models):
            for s in assessed.sources:
                yield w, "source", s, "sources (in an assessment)"
        for s in inc.ai.safeguards.sources:
            yield w, "source", s, "ai.safeguards.sources"
        for p in inc.ai.phases:
            for s in p.sources:
                yield w, "source", s, "ai.phases.sources"
        for step in inc.steps:
            for s in step.sources:
                yield w, "source", s, "steps.sources"
            if step.same_as:
                yield w, "incident", step.same_as.split("/")[0], "steps.same_as"
        for a in inc.ai.artifacts:
            yield w, "source", a.source, "ai.artifacts.source"
        if inc.detection:
            yield w, "organization", inc.detection.by, "detection.by"
        for r in inc.responses:
            yield w, "organization", r.by, "responses.by"
            for s in r.sources:
                yield w, "source", s, "responses.sources"
        for r in inc.relationships:
            for s in r.sources:
                yield w, "source", s, "relationships.sources"
    for h in ds.objects["harness"].values():
        yield h.id, "harness", h.derived_from, "derived_from"
        yield h.id, "organization", h.maintainer, "maintainer"
    for m in ds.objects["model"].values():
        yield m.id, "model", m.parent, "parent"
        yield m.id, "model", m.derived_from, "derived_from"
        yield m.id, "organization", m.developer, "developer"
    for o in ds.objects["organization"].values():
        yield o.id, "organization", o.parent_org, "parent_org"
        if o.country:
            for s in o.country.sources:
                yield o.id, "source", s, "country.sources"
    for a in ds.objects["actor"].values():
        for r in a.related:
            yield a.id, "actor", r.actor, "related"
        for field in ("state_nexus", "operating_origin"):
            assessment = getattr(a, field)
            if assessment:
                for s in assessment.sources:
                    yield a.id, "source", s, f"{field}.sources"
    for s in ds.objects["source"].values():
        yield s.id, "organization", s.publisher, "publisher"
    for lead in ds.objects["lead"].values():
        for r in lead.records:
            yield lead.id, "incident", r, "records"


def reference_errors(ds: Dataset) -> list[str]:
    errors = [
        f"{where}: {field_name} refers to unknown {kind} {ref!r}"
        for where, kind, ref, field_name in iter_references(ds)
        if ref and ref not in ds.objects[kind]
    ]
    for inc in ds.objects["incident"].values():
        errors.extend(step_errors(inc))
        evidence = {s.ref for s in inc.sources if s.role != "comparison_only"}
        for ref in inc.ai.safeguards.sources:
            if ref not in evidence:
                errors.append(f"{inc.id}: ai.safeguards.sources cites {ref} outside this record's incident evidence")
    return errors


def step_errors(inc: Incident) -> list[str]:
    """Check every step's local evidence links and pinned mappings."""
    errors = []
    catalog = get_catalog()
    linked = {s.ref for s in inc.sources}
    evidence = {s.ref for s in inc.sources if s.role != "comparison_only"}
    for step in inc.steps:
        where = f"{inc.id}/{step.id}"
        for ref in step.sources:
            if ref not in linked:
                errors.append(f"{where}: source {ref} is missing from the incident sources")
            elif ref not in evidence:
                errors.append(f"{where}: comparison-only source {ref} cannot serve as incident evidence")
        allowed = set()
        for tid in step.techniques:
            technique = catalog.techniques.get(tid)
            if technique is None:
                errors.append(f"{where}: {tid} is not an active technique in the pinned releases")
            else:
                allowed.update(technique.tactics)
        if step.tactic and step.tactic not in catalog.tactics:
            errors.append(f"{where}: unknown tactic {step.tactic}")
        elif step.tactic and step.techniques and step.tactic not in allowed:
            errors.append(f"{where}: tactic {step.tactic} does not match any mapped technique")
    return errors


def structure_errors(ds: Dataset) -> list[str]:
    errors = []
    incidents = ds.objects["incident"]
    roots = {}
    for inc in incidents.values():
        seen, cur = set(), inc.id
        while cur and cur in incidents:
            if cur in seen:
                errors.append(f"{inc.id}: parent chain loops through {cur}")
                break
            seen.add(cur)
            parent = incidents[cur].parent
            if not parent:
                roots[inc.id] = cur
            cur = parent
    # References go directly to the canonical occurrence. Chains would make it
    # ambiguous which step should be counted when an operation is rolled up.
    for inc in incidents.values():
        for step in inc.steps:
            if not step.same_as:
                continue
            other, step_id = step.same_as.split("/")
            if other not in incidents:
                continue  # Reported by reference_errors.
            where = f"{inc.id}/{step.id}"
            target = next((s for s in incidents[other].steps if s.id == step_id), None)
            if other == inc.id or roots.get(inc.id) != roots.get(other):
                errors.append(f"{where}: same_as must refer to another record in the same operation")
            elif target is None:
                errors.append(f"{where}: same_as refers to unknown step {step.same_as}")
            elif target.same_as:
                errors.append(f"{where}: same_as must point directly to a canonical step")
    models = ds.objects["model"]
    for m in models.values():
        family = ds.model_family(m.id)
        if family is None:
            errors.append(f"model {m.id}: parent/derived_from chain does not reach a family")
            continue
        path = ds.paths[("model", m.id)]
        if path.parent.name != family:
            errors.append(f"{path}: models live in data/models/<family>/; expected folder {family!r}")
    harnesses = ds.objects["harness"]
    for h in harnesses.values():
        seen, cur = {h.id}, h.derived_from
        while cur and cur in harnesses:
            if cur in seen:
                errors.append(f"harness {h.id}: derived_from loops through {cur}")
                break
            seen.add(cur)
            cur = harnesses[cur].derived_from
    return errors


def format_errors(ds: Dataset, data_dir: Path = DATA_DIR) -> list[str]:
    errors = []
    for (kind, oid), rel in ds.paths.items():
        path = data_dir.parent / rel if not rel.is_absolute() else rel
        if path.read_text(encoding="utf-8") != io.dumps(ds.objects[kind][oid], kind, path):
            errors.append(f"{rel}: not in canonical format (run `acr fmt`)")
    return errors


def validate(data_dir: Path = DATA_DIR, check_format: bool = True) -> tuple[Dataset, list[str]]:
    ds = load(data_dir)
    errors = ds.errors + reference_errors(ds) + structure_errors(ds)
    if check_format:
        errors += format_errors(ds, data_dir)
    return ds, errors


def fmt(data_dir: Path = DATA_DIR) -> tuple[int, list[str]]:
    """Rewrite every valid record in canonical form. Returns (files changed, errors)."""
    ds = load(data_dir)
    changed = 0
    for (kind, oid), rel in ds.paths.items():
        path = data_dir.parent / rel if not rel.is_absolute() else rel
        text = io.dumps(ds.objects[kind][oid], kind, path)
        if path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
            changed += 1
    return changed, ds.errors
