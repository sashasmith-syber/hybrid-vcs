"""
Command-line interface for the Hybrid VCS compliance platform.

Usage: python -m hybrid_vcs.compliance_cli <command> [options]
"""

import argparse
import json
import sys
from typing import List, Optional

from .compliance_database import ComplianceDatabaseManager
from .tia_importer import TIAImporter
from .compliance_reports import TIAReportGenerator, ComplianceDashboardGenerator

DEFAULT_DB = "compliance.db"


def _open_db(args: argparse.Namespace) -> ComplianceDatabaseManager:
    return ComplianceDatabaseManager(getattr(args, "db", DEFAULT_DB))


def cmd_init(args: argparse.Namespace) -> int:
    db = _open_db(args)
    db.initialize_master_data()
    db.close()
    print(f"Compliance database initialized: {args.db}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    db = _open_db(args)
    importer = TIAImporter(db)
    if args.source == "supabase_template":
        stats = importer.import_supabase_tia_template()
    elif args.source == "json":
        stats = importer.import_json_file(args.file)
    elif args.source == "csv":
        stats = importer.import_csv_file(args.file, data_type=args.data_type)
    else:
        print(f"Unknown import source: {args.source}", file=sys.stderr)
        db.close()
        return 2
    db.close()
    print(json.dumps(stats, indent=2))
    return 0


def cmd_generate_tia(args: argparse.Namespace) -> int:
    db = _open_db(args)
    generator = TIAReportGenerator(db)
    result = generator.generate_tia(args.exporter, args.importer, output_format=args.format)
    db.close()
    if args.output:
        payload = result["content"] if result["content"] is not None \
            else json.dumps(result["data"], indent=2)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(payload)
        print(f"TIA written to {args.output} (report id {result['report_id']})")
    elif result["content"] is not None:
        print(result["content"])
    else:
        print(json.dumps(result["data"], indent=2))
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    db = _open_db(args)
    print(json.dumps(db.get_compliance_summary(), indent=2))
    db.close()
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    db = _open_db(args)
    dashboard = ComplianceDashboardGenerator(db).generate_dashboard_summary()
    db.close()
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(dashboard, f, indent=2)
        print(f"Dashboard exported to {args.json}")
    else:
        print(json.dumps(dashboard, indent=2))
    return 0


def cmd_gap_analysis(args: argparse.Namespace) -> int:
    db = _open_db(args)
    gaps = ComplianceDashboardGenerator(db).generate_gap_analysis()
    db.close()
    print(json.dumps(gaps, indent=2))
    return 0


def cmd_list_subprocessors(args: argparse.Namespace) -> int:
    db = _open_db(args)
    subs = db.list_subprocessors(jurisdiction=args.jurisdiction)
    db.close()
    for s in subs:
        print(f"[{s['id']}] {s['name']} ({s.get('jurisdiction', '?')}) "
              f"- DPF: {'yes' if s.get('dpf_certified') else 'no'}, "
              f"TIA: {'done' if s.get('tia_completed') else 'pending'}")
    print(f"{len(subs)} subprocessor(s)")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    db = _open_db(args)
    data = db.export_all()
    db.close()
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Compliance data exported to {args.output}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .compliance_web import serve
    serve(db_path=args.db, host="localhost", port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="compliance_cli",
                                     description="Hybrid VCS compliance platform CLI")
    parser.add_argument("--db", default=DEFAULT_DB, help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize database with master data").set_defaults(func=cmd_init)

    p_import = sub.add_parser("import", help="Import compliance data")
    p_import.add_argument("source", choices=["supabase_template", "json", "csv"])
    p_import.add_argument("--file", help="Input file for json/csv sources")
    p_import.add_argument("--data-type", default="subprocessors")
    p_import.set_defaults(func=cmd_import)

    p_tia = sub.add_parser("generate-tia", help="Generate a Transfer Impact Assessment")
    p_tia.add_argument("exporter", help="Data exporter name")
    p_tia.add_argument("importer", help="Data importer (subprocessor) name")
    p_tia.add_argument("--format", default="json", choices=["json", "markdown", "html"])
    p_tia.add_argument("--output", help="Output file (prints to stdout if omitted)")
    p_tia.set_defaults(func=cmd_generate_tia)

    sub.add_parser("summary", help="Show compliance summary").set_defaults(func=cmd_summary)

    p_dash = sub.add_parser("dashboard", help="Show detailed dashboard")
    p_dash.add_argument("--json", help="Export dashboard to a JSON file")
    p_dash.set_defaults(func=cmd_dashboard)

    sub.add_parser("gap-analysis", help="Show compliance gap analysis").set_defaults(func=cmd_gap_analysis)

    p_list = sub.add_parser("list-subprocessors", help="List subprocessors")
    p_list.add_argument("--jurisdiction", help="Filter by jurisdiction")
    p_list.set_defaults(func=cmd_list_subprocessors)

    p_export = sub.add_parser("export", help="Export all compliance data")
    p_export.add_argument("--output", required=True, help="Output JSON file")
    p_export.set_defaults(func=cmd_export)

    p_serve = sub.add_parser("serve", help="Start the compliance web dashboard")
    p_serve.add_argument("--port", type=int, default=8082)
    p_serve.set_defaults(func=cmd_serve)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
