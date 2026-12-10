# Hybrid VCS Compliance Platform

**Data Governance & Transfer Impact Assessment (TIA) Management System**

Built on top of Hybrid VCS, this compliance platform provides enterprise-grade data governance capabilities for managing international data transfers, subprocessors, and regulatory compliance.

## Overview

The Compliance Platform transforms TIA-quality structured datatables into actionable compliance intelligence:

- **Subprocessor Management**: Track 100+ subprocessors with DPF certifications, TIAs, and risk profiles
- **Automated TIA Generation**: Create audit-ready Transfer Impact Assessments in JSON, Markdown, or HTML
- **Risk Assessment Engine**: Calculate and track risk scores across data transfers and processing activities
- **Regulatory Framework Mapping**: Monitor FISA 702, EO 12333, PDPA, GDPR, and other frameworks
- **Gap Analysis**: Identify compliance gaps and generate remediation recommendations
- **Web Dashboard**: Interactive compliance dashboard with real-time metrics

## Quick Start

### 1. Initialize Database

```bash
python -m hybrid_vcs.compliance_cli init
```

### 2. Import Supabase TIA Template

```bash
python -m hybrid_vcs.compliance_cli import supabase_template
```

### 3. Generate TIA Document

```bash
python -m hybrid_vcs.compliance_cli generate-tia "Your Organization" "Amazon Web Services" --format markdown --output aws_tia.md
```

### 4. Start Web Dashboard

```bash
python -m hybrid_vcs.compliance_cli serve --port 8082
```

Then open http://localhost:8082/compliance in your browser.

### 5. Run Demo

```bash
python examples/compliance_demo.py
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Compliance Platform                       │
├─────────────────────────────────────────────────────────────┤
│  CLI Layer          │  Web Layer         │  API Layer       │
│  compliance_cli.py  │  compliance_web.py │  REST Endpoints  │
├─────────────────────────────────────────────────────────────┤
│  Report Generation  │  Data Import       │  Risk Analysis   │
│  compliance_reports │  tia_importer.py   │  Dashboard Gen   │
├─────────────────────────────────────────────────────────────┤
│              Compliance Database Layer                       │
│         compliance_database.py (SQLite)                     │
├─────────────────────────────────────────────────────────────┤
│  Subprocessors  │  Data Transfers  │  Risk Assessments    │
│  Legal Frameworks │  Processing Acts │  Compliance Reports  │
└─────────────────────────────────────────────────────────────┘
```

## Database Schema

### Core Tables

- **subprocessors**: Subprocessor inventory with DPF certifications, addresses, services
- **data_processing_activities**: Processing purposes, legal bases, data categories
- **data_transfers**: International transfers with mechanisms (SCCs, adequacy)
- **legal_frameworks**: Jurisdiction-specific laws (FISA 702, EO 12333, PDPA, etc.)
- **risk_assessments**: Risk scores, factors, mitigating measures, review dates
- **compliance_reports**: Generated TIAs, DPIAs, audit reports

### Master Data Tables

- **data_categories_master**: Standard data categories (authentication, contact, payment, etc.)
- **jurisdictions_master**: Jurisdictions with adequacy status and key legislation

## CLI Commands

### Database Management
```bash
# Initialize database with master data
python -m hybrid_vcs.compliance_cli init

# Export all compliance data
python -m hybrid_vcs.compliance_cli export --output compliance_backup.json
```

### Data Import
```bash
# Import Supabase TIA template (10+ subprocessors, frameworks, assessments)
python -m hybrid_vcs.compliance_cli import supabase_template

# Import from JSON file
python -m hybrid_vcs.compliance_cli import json --file custom_data.json

# Import from CSV
python -m hybrid_vcs.compliance_cli import csv --file subprocessors.csv --data-type subprocessors
```

### TIA Generation
```bash
# Generate TIA in Markdown
python -m hybrid_vcs.compliance_cli generate-tia "Exporter Inc" "Amazon Web Services" --format markdown

# Generate TIA in HTML
python -m hybrid_vcs.compliance_cli generate-tia "Exporter Inc" "Google Cloud" --format html --output google_tia.html

# Generate TIA in JSON
python -m hybrid_vcs.compliance_cli generate-tia "Exporter Inc" "Stripe" --format json
```

### Reporting & Analysis
```bash
# Show compliance summary
python -m hybrid_vcs.compliance_cli summary

# Show detailed dashboard
python -m hybrid_vcs.compliance_cli dashboard --json dashboard_export.json

# Show gap analysis
python -m hybrid_vcs.compliance_cli gap-analysis

# List subprocessors
python -m hybrid_vcs.compliance_cli list-subprocessors --jurisdiction "United States"
```

### Web Dashboard
```bash
# Start web server on port 8082
python -m hybrid_vcs.compliance_cli serve --port 8082
```

## API Endpoints

### GET Endpoints
- `/compliance/api/summary` - Compliance summary statistics
- `/compliance/api/subprocessors` - List all subprocessors
- `/compliance/api/transfers` - List all data transfers
- `/compliance/api/assessments` - List all risk assessments
- `/compliance/api/dashboard` - Full dashboard data
- `/compliance/api/gap-analysis` - Compliance gap analysis
- `/compliance/tia/{id}?format=json|html|markdown` - Generate TIA document

### POST Endpoints
- `/compliance/api/import` - Import compliance data
  ```json
  {"type": "supabase_template"}
  ```
- `/compliance/api/generate-tia` - Generate TIA document
  ```json
  {
    "exporter_name": "Your Organization",
    "importer_name": "Amazon Web Services",
    "format": "markdown"
  }
  ```

## TIA Document Structure

Generated TIA documents include:

1. **Document Metadata**: Title, date, version, document ID
2. **Parties**: Data exporter and importer details
3. **Transfer Overview**: Description, legal mechanism, countries involved
4. **Systematic Description**: Processing purposes, data categories, technical measures
5. **Regulatory Framework**: Applicable laws (FISA 702, EO 12333, PDPA, etc.)
6. **Requests for Access**: Historical requests, transparency reporting
7. **Mitigating Measures**: Transit security, rest encryption, contractual safeguards
8. **Risk Assessment**: Risk scores, factors, residual risk
9. **Conclusion**: Overall assessment, recommendations, review schedule
10. **Appendices**: Subprocessor inventory, processing activities

## Risk Assessment

Risk assessments include:

- **Risk Factors**: Jurisdiction, data sensitivity, certifications, encryption
- **Risk Score**: 0-100 scale
- **Risk Level**: Low, Medium, High, Critical
- **Mitigating Measures**: Technical, organizational, contractual safeguards
- **Residual Risk**: Score after applying measures
- **Review Schedule**: Next review date

## Integration with Hybrid VCS

The compliance platform integrates with the core Hybrid VCS system:

```python
from hybrid_vcs import HybridVCS, ComplianceDatabaseManager

# Initialize both systems
vcs = HybridVCS()
compliance_db = ComplianceDatabaseManager()

# Tag captured content with compliance metadata
vcs.save_state("webpage_001", {
    "title": "Example Page",
    "url": "https://example.com",
    "compliance_tags": {
        "data_category": "content",
        "jurisdiction": "EU",
        "legal_basis": "legitimate_interests"
    }
})
```

## Data Import Formats

### JSON Format
```json
{
  "subprocessors": [
    {
      "name": "Example Inc",
      "legal_name": "Example Inc.",
      "address": "123 Main St, City, Country",
      "jurisdiction": "United States",
      "entity_type": "subprocessor",
      "services": ["Cloud hosting"],
      "data_categories": ["content", "metadata"],
      "dpf_certified": true,
      "dpf_url": "https://example.com/dpf"
    }
  ],
  "processing_activities": [...],
  "legal_frameworks": [...],
  "data_transfers": [...],
  "risk_assessments": [...]
}
```

### CSV Format (Subprocessors)
```csv
name,legal_name,address,jurisdiction,entity_type,services,data_categories,dpf_certified,dpf_url
Example Inc,Example Inc.,"123 Main St, City",United States,subprocessor,"Cloud hosting;Storage","content;metadata",true,https://example.com/dpf
```

## Compliance Features

### Subprocessor Management
- Track DPF certifications and TIA completion status
- Monitor by jurisdiction (US, Singapore, EU, etc.)
- Store addresses, services, and data categories processed
- Link to certification URLs and documentation

### Legal Framework Tracking
- FISA Section 702 (US surveillance)
- Executive Order 12333 (US intelligence)
- Executive Order 14086 (US redress mechanism)
- Singapore PDPA, CPC, OSA
- EU GDPR, UK GDPR
- Track safeguards and redress mechanisms per framework

### Data Transfer Management
- Map source and destination jurisdictions
- Record transfer mechanisms (SCCs, adequacy decisions)
- Link to subprocessors involved
- Track TIA references and risk assessments

### Automated Reporting
- Generate TIAs for any subprocessor
- Create compliance summaries
- Export data for audits
- Gap analysis with recommendations

## Security & Privacy

- All data stored locally in SQLite database
- No cloud dependencies
- Encryption at rest (AES-256)
- Access controls through file permissions
- Audit logging of all operations

## Use Cases

1. **GDPR Compliance**: Manage Article 46 transfer mechanisms and TIAs
2. **Vendor Management**: Track subprocessor certifications and risk profiles
3. **Audit Preparation**: Generate comprehensive compliance reports
4. **Risk Management**: Monitor and mitigate data transfer risks
5. **Documentation**: Maintain audit-ready TIA documentation

## Extending the Platform

### Custom Importers
```python
from hybrid_vcs.tia_importer import TIAImporter

class CustomImporter(TIAImporter):
    def import_from_custom_format(self, data):
        # Your custom import logic
        pass
```

### Custom Reports
```python
from hybrid_vcs.compliance_reports import TIAReportGenerator

class CustomReportGenerator(TIAReportGenerator):
    def generate_custom_report(self, data):
        # Your custom report generation
        pass
```

## License

This compliance platform is part of Hybrid VCS and follows the same license terms.

## Support

For issues, questions, or contributions related to the compliance platform:
- Review the examples in `examples/compliance_demo.py`
- Check CLI help: `python -m hybrid_vcs.compliance_cli --help`
- Examine the API at `/compliance/api` endpoints
