## What this changes

<!-- Records, leads or entities added or changed, and why. Link the issue if there is one. -->

## Review checklist

- [ ] Each fact is supported by a cited source, and each new record has exactly one primary source.
- [ ] Sources were read in the original, not only through summaries or an index.
- [ ] Attribution wording matches the source ("suspected", "likely", "assessed").
- [ ] Reported values use `status: reported`; our own conclusions use `status: inferred` with a confidence and basis.
- [ ] Counts are in `quantities` with unit, scope and quote; nothing with different units is added together.
- [ ] Activity dates are not the report's publication date.
- [ ] Checked for duplicates and overlaps: by URL, victim, actor and dates. Overlaps are in `parent` or `relationships`.
- [ ] No names of private individuals.
- [ ] `acr fmt`, `acr validate` and `acr lint` were run; remaining lint warnings are explained below.

## Lint warnings left in place

<!-- e.g. "possible-duplicate C509/C510: two separate KEPCO breaches" -->
