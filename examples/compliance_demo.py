#!/usr/bin/env python3
"""
Compliance platform demo: initialize a database, import the Supabase TIA
template, then generate a TIA, dashboard summary and gap analysis.

Run from the repository root:

    python examples/compliance_demo.py
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hybrid_vcs.compliance_database import ComplianceDatabaseManager  # noqa: E402
from hybrid_vcs.tia_importer import TIAImporter  # noqa: E402
from hybrid_vcs.compliance_reports import (  # noqa: E402
    TIAReportGenerator, ComplianceDashboardGenerator,
)


def main() -> None:
    db_path = os.path.join(tempfile.mkdtemp(prefix="hybrid_vcs_demo_"), "compliance_demo.db")

    db = ComplianceDatabaseManager(db_path)
    db.initialize_master_data()

    stats = TIAImporter(db).import_supabase_tia_template()
    print(f"Imported: {stats}")

    summary = db.get_compliance_summary()
    print(f"Summary: {summary['subprocessors']['total']} subprocessors, "
          f"{summary['data_transfers']} transfers")

    tia = TIAReportGenerator(db).generate_tia(
        data_exporter_name="Demo Organization",
        data_importer_name="Amazon Web Services",
        output_format="markdown",
    )
    print(f"\nGenerated TIA (report id {tia['report_id']}):\n")
    print(tia["content"])

    dashboard = ComplianceDashboardGenerator(db)
    gaps = dashboard.generate_gap_analysis()
    print(f"Gap analysis: {len(gaps['critical_gaps'])} critical, "
          f"{len(gaps['high_priority_gaps'])} high priority")

    db.close()
    print(f"\nDemo database: {db_path}")


if __name__ == "__main__":
    main()
