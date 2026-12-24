"""Command-line interface: `acr <command>`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _cmd_schema(args: argparse.Namespace) -> int:
    from .schema_gen import drift, write_all

    if args.check:
        stale = drift()
        for kind in stale:
            name = kind if "/" in kind else f"schema/{kind}.schema.json"
            print(f"{name} is out of date; run `acr schema` and commit the result")
        return 1 if stale else 0
    paths = write_all()
    print(f"Wrote {len(paths)} files: schema/*.schema.json and docs/fields.md")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    from .validate import validate

    ds, errors = validate(check_format=not args.no_format)
    for e in errors:
        print(e)
    counts = ", ".join(f"{len(objs)} {kind}" for kind, objs in ds.objects.items())
    print(f"{'FAILED' if errors else 'OK'}: {counts}; {len(errors)} errors")
    return 1 if errors else 0


def _cmd_fmt(args: argparse.Namespace) -> int:
    from .validate import fmt

    changed, errors = fmt()
    for e in errors:
        print(e)
    print(f"Reformatted {changed} files")
    return 1 if errors else 0


def _cmd_new(args: argparse.Namespace) -> int:
    from .new import scaffold
    from .validate import load

    ds = load()
    if ds.errors:
        print(*ds.errors, sep="\n")
        return 1
    try:
        path = scaffold(ds, args.kind, url=args.url, source=args.source)
    except ValueError as e:
        print(e)
        return 1
    print(f"Wrote {path.relative_to(ROOT)}. Fill in the TODOs, then run `acr fmt` and `acr validate`.")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    from .build.export import build
    from .validate import validate

    ds, errors = validate(check_format=False)
    if errors:
        for e in errors:
            print(e)
        print(f"{len(errors)} validation errors; not building")
        return 1
    tables = build(ds, Path(args.out))
    print(f"Built {len(tables)} tables in {args.out}: csv/, register.sqlite, register.xlsx, summary.md")
    return 0


def _cmd_viz(args: argparse.Namespace) -> int:
    if args.refresh_attack_names or args.refresh_atlas_names:
        from . import taxonomy

        # Keep the existing viz entry point independent of the data and plotting extras.
        bundles = []
        if args.refresh_attack_names:
            bundles.extend(["--attack", args.refresh_attack_names])
        if args.refresh_atlas_names:
            bundles.extend(["--atlas", args.refresh_atlas_names])
        return taxonomy.main(bundles)
    try:
        import geopandas  # noqa: F401
        import matplotlib  # noqa: F401
    except ImportError:
        print("acr viz needs the viz extra: uv run --extra viz acr viz")
        return 1
    if args.refresh_basemap:
        from .viz.basemap import BASEMAP, make_basemap

        n = make_basemap(Path(args.refresh_basemap))
        print(f"Wrote {n} countries to {BASEMAP}")
        return 0
    from .build.tables import all_tables
    from .validate import validate

    ds, errors = validate(check_format=False)
    if errors:
        for e in errors:
            print(e)
        print(f"{len(errors)} validation errors; not drawing")
        return 1
    from .viz.output import git_stamp, render_all

    tables, out, stamp = all_tables(ds), Path(args.out), git_stamp()
    done = render_all(tables, out, only=args.only or None, stamp=stamp)
    noun = "visual" if len(done) == 1 else "visuals"
    print(f"Drew {len(done)} {noun} in {args.out}" + ("" if args.only else ", with index.html"))
    if args.site_data:
        from .viz.atlas import write_site_data

        write_site_data(ds, tables, out, stamp)
        print(f"Wrote atlas.json, dashboard.json and world.json in {args.out}")
    return 0


def _cmd_lint(args: argparse.Namespace) -> int:
    from .lint import RULES, lint, summary
    from .validate import load

    ds = load()
    if ds.errors:
        print(*ds.errors, sep="\n")
        return 1
    warnings = lint(ds)
    for w in warnings:
        if not args.rule or w.rule in args.rule:
            print(f"{w.rule}: {w.where}: {w.message}")
    print()
    for rule, n in summary(warnings).items():
        if n:
            print(f"{n:5} {rule}: {RULES[rule].description}")
    print(f"{len(warnings)} warnings")
    return 1 if args.strict and warnings else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="acr", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("schema", help="write schema/*.schema.json from the models")
    p.add_argument("--check", action="store_true", help="fail if the committed schema is out of date")
    p.set_defaults(func=_cmd_schema)

    p = sub.add_parser("validate", help="check every record: schema, references, structure, format")
    p.add_argument("--no-format", action="store_true", help="skip the canonical-format check")
    p.set_defaults(func=_cmd_validate)

    p = sub.add_parser("fmt", help="rewrite records in canonical YAML")
    p.set_defaults(func=_cmd_fmt)

    p = sub.add_parser("new", help="scaffold a record with the next free id")
    p.add_argument("kind", choices=["incident", "source", "lead"])
    p.add_argument("--url", help="the source or lead URL")
    p.add_argument("--source", help="primary source id, for a new incident")
    p.set_defaults(func=_cmd_new)

    p = sub.add_parser("lint", help="list soft warnings: possible problems that are not errors")
    p.add_argument("--rule", action="append", help="only print warnings for this rule (repeatable)")
    p.add_argument("--strict", action="store_true", help="exit 1 if there are any warnings")
    p.set_defaults(func=_cmd_lint)

    p = sub.add_parser("build", help="build CSV, SQLite, XLSX and a summary from data/")
    p.add_argument("--out", default=str(ROOT / "build"))
    p.set_defaults(func=_cmd_build)

    p = sub.add_parser("viz", help="draw charts and maps (SVG, PNG, CSV) and an index page from data/")
    p.add_argument("--out", default=str(ROOT / "build" / "visuals"))
    output = p.add_mutually_exclusive_group()
    output.add_argument("--only", nargs="+", metavar="SLUG", help="draw only these visuals (no index page)")
    output.add_argument("--site-data", action="store_true", help="also export atlas.json, dashboard.json and world.json for the interactive site")
    p.add_argument("--refresh-basemap", metavar="ZIP", help="rebuild the basemap from a Natural Earth admin-0 zip")
    p.add_argument("--refresh-attack-names", metavar="JSON",
                   help="refresh the pinned Enterprise ATT&CK catalog from a MITRE STIX bundle")
    p.add_argument("--refresh-atlas-names", metavar="YAML",
                   help="refresh the pinned ATLAS catalog from a MITRE ATLAS release")
    p.set_defaults(func=_cmd_viz)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
