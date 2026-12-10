#!/usr/bin/env python3
"""
Quick test of compliance modules without importing the full hybrid_vcs package.
"""

import sys
import os

# Windows consoles default to cp1252; test output uses emoji
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Add parent directory to path for direct imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hybrid_vcs'))

# Test compliance database directly (bypass __init__.py)
print("Testing Compliance Database...")
import importlib.util

# Load compliance_database first and add to sys.modules
spec = importlib.util.spec_from_file_location("compliance_database", "hybrid_vcs/compliance_database.py")
compliance_database = importlib.util.module_from_spec(spec)
sys.modules['compliance_database'] = compliance_database
sys.modules['hybrid_vcs.compliance_database'] = compliance_database
spec.loader.exec_module(compliance_database)
ComplianceDatabaseManager = compliance_database.ComplianceDatabaseManager


db = ComplianceDatabaseManager("test_compliance.db")
print("✅ Database initialized")

# Initialize master data
db.initialize_master_data()
print("✅ Master data initialized")

# Test import
print("\nTesting TIA Importer...")
spec = importlib.util.spec_from_file_location("tia_importer", "hybrid_vcs/tia_importer.py")
tia_importer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tia_importer)
TIAImporter = tia_importer.TIAImporter


importer = TIAImporter(db)
stats = importer.import_supabase_tia_template()
print(f"✅ Import complete: {stats['subprocessors_added']} subprocessors added")

# Test summary
print("\nTesting Compliance Summary...")
summary = db.get_compliance_summary()
print(f"✅ Summary: {summary['subprocessors']['total']} subprocessors, {summary['data_transfers']} transfers")

# Test report generation
print("\nTesting Report Generation...")
spec = importlib.util.spec_from_file_location("compliance_reports", "hybrid_vcs/compliance_reports.py")
compliance_reports = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compliance_reports)
TIAReportGenerator = compliance_reports.TIAReportGenerator
ComplianceDashboardGenerator = compliance_reports.ComplianceDashboardGenerator


generator = TIAReportGenerator(db)
result = generator.generate_tia(
    data_exporter_name="Test Exporter",
    data_importer_name="Amazon Web Services",
    output_format="json"
)
print(f"✅ TIA generated: {result['data']['document_metadata']['title']}")

# Test dashboard
dashboard_gen = ComplianceDashboardGenerator(db)
dashboard = dashboard_gen.generate_dashboard_summary()
print(f"✅ Dashboard generated: {dashboard['executive_summary']['compliance_status']}")

# Test gap analysis
gaps = dashboard_gen.generate_gap_analysis()
print(f"✅ Gap analysis: {len(gaps['critical_gaps'])} critical, {len(gaps['high_priority_gaps'])} high priority")

print("\n" + "="*50)
print("All compliance modules working correctly!")
print("="*50)

# Cleanup
db.close()
os.remove("test_compliance.db")
print("\nTest database cleaned up.")
