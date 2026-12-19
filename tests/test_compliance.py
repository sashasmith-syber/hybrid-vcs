"""Pytest tests for Hybrid VCS compliance modules."""

from pathlib import Path

from hybrid_vcs.compliance_database import ComplianceDatabaseManager
from hybrid_vcs.compliance_reports import (
    ComplianceDashboardGenerator,
    TIAReportGenerator,
)
from hybrid_vcs.tia_importer import TIAImporter


def test_compliance_workflow(tmp_path: Path) -> None:
    """Verify compliance DB initialization, TIA import, report, and dashboard."""
    db_path = tmp_path / "test_compliance.db"
    db = ComplianceDatabaseManager(str(db_path))
    try:
        db.initialize_master_data()

        importer = TIAImporter(db)
        stats = importer.import_supabase_tia_template()
        assert stats["subprocessors_added"] > 0

        summary = db.get_compliance_summary()
        assert summary["subprocessors"]["total"] > 0
        assert summary["data_transfers"] >= 0

        generator = TIAReportGenerator(db)
        result = generator.generate_tia(
            data_exporter_name="Test Exporter",
            data_importer_name="Amazon Web Services",
            output_format="json",
        )
        assert result["data"]["document_metadata"]["title"]

        dashboard_gen = ComplianceDashboardGenerator(db)
        dashboard = dashboard_gen.generate_dashboard_summary()
        assert dashboard["executive_summary"]["compliance_status"]

        gaps = dashboard_gen.generate_gap_analysis()
        assert "critical_gaps" in gaps
        assert "high_priority_gaps" in gaps
    finally:
        db.close()
