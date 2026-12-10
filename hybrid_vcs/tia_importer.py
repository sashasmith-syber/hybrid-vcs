"""
TIA data importer for the Hybrid VCS compliance platform.

Imports subprocessor inventories, legal frameworks, processing activities,
data transfers and risk assessments from the bundled Supabase TIA template,
JSON files or CSV files.
"""

import csv
import json
from typing import TYPE_CHECKING, Any, Dict, List

if TYPE_CHECKING:
    from .compliance_database import ComplianceDatabaseManager

AWS_DPF_URL = ("https://aws.amazon.com/blogs/security/"
               "aws-and-eu-data-transfers-strengthened-commitments-to-protect-customer-data/")
GOOGLE_DPF_URL = ("https://services.google.com/fh/files/misc/"
                  "safeguards_for_international_data_transfers_with_google_cloud.pdf")
NOTION_DPF_URL = ("https://www.notion.so/Transfer-Impact-Assessment-Information-"
                  "77d5463434bb4c9eb80371bb56c0f2c1")
SLACK_DPF_URL = ("https://a.slack-edge.com/df18e75/marketing/downloads/compliance/"
                 "22SLA0237-Transfer-Impact-Assessment-White-Paper-MC-FIN.pdf")
STRIPE_DPF_URL = "https://stripe.com/gb/legal/privacy-center#international-data-transfers"

SUPABASE_TIA_TEMPLATE: Dict[str, List[Dict[str, Any]]] = {
    "subprocessors": [
        {"name": "Amazon Web Services", "legal_name": "Amazon Web Services, Inc.",
         "address": "410 Terry Avenue North, Seattle, WA 98109-5210",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["Cloud hosting", "Database hosting", "Storage"],
         "data_categories_processed": ["content", "metadata", "usage", "technical"],
         "dpf_certified": True,
         "dpf_certification_url": AWS_DPF_URL},
        {"name": "Google Cloud", "legal_name": "Google, LLC",
         "address": "1600 Amphitheatre Parkway Mountain View, CA 94043",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["Analytics", "BigQuery", "Cloud services"],
         "data_categories_processed": ["usage", "metadata", "technical"],
         "dpf_certified": True,
         "dpf_certification_url": GOOGLE_DPF_URL},
        {"name": "Fly.io", "legal_name": "Fly.io, Inc",
         "address": "321 N Clark St, Chicago, Illinois",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["Real-time processing", "Edge computing"],
         "data_categories_processed": ["content", "technical"],
         "dpf_certified": False,
         "dpf_certification_url": "https://fly.io/docs/reference/secrets/"},
        {"name": "HubSpot", "legal_name": "Hubspot, Inc",
         "address": "25 First Street, 2nd Floor, Cambridge, MA 02141",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["CRM", "Marketing automation", "Customer support"],
         "data_categories_processed": ["contact", "communications", "usage"],
         "dpf_certified": True,
         "dpf_certification_url": "https://legal.hubspot.com/security"},
        {"name": "Notion", "legal_name": "Notion Labs, Inc",
         "address": "548 Market St Suite 74567 San Francisco, CA 94104",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["Documentation", "Knowledge management"],
         "data_categories_processed": ["content", "metadata"],
         "dpf_certified": False,
         "dpf_certification_url": NOTION_DPF_URL},
        {"name": "Slack", "legal_name": "Slack Technologies, LLC",
         "address": "500 Howard Street San Francisco, CA 94105",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["Team communication", "Collaboration"],
         "data_categories_processed": ["communications", "contact", "usage"],
         "dpf_certified": True,
         "dpf_certification_url": SLACK_DPF_URL},
        {"name": "Sentry", "legal_name": "Functional Software, Inc d/b/a Sentry",
         "address": "45 Fremont Street, 8th Floor, San Francisco, CA 94105",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["Error tracking", "Performance monitoring"],
         "data_categories_processed": ["technical", "usage", "metadata"],
         "dpf_certified": True,
         "dpf_certification_url": "https://sentry.io/legal/dpa/"},
        {"name": "Stripe", "legal_name": "Stripe, Inc.",
         "address": "354 Oyster Point Blvd South San Francisco, CA 94080",
         "jurisdiction": "United States", "entity_type": "processor",
         "services_provided": ["Payment processing", "Billing"],
         "data_categories_processed": ["payment", "contact", "billing"],
         "dpf_certified": True,
         "dpf_certification_url": STRIPE_DPF_URL},
        {"name": "Cloudflare", "legal_name": "Cloudflare, Inc.",
         "address": "101 Townsend St, San Francisco, CA 94107",
         "jurisdiction": "United States", "entity_type": "subprocessor",
         "services_provided": ["CDN", "DDoS protection", "Edge computing", "Application hosting"],
         "data_categories_processed": ["technical", "usage", "metadata"],
         "dpf_certified": True,
         "dpf_certification_url": "https://www.cloudflare.com/trust-hub/gdpr/"},
        {"name": "Supabase Singapore", "legal_name": "Supabase Pte. Ltd",
         "address": "65 CHULIA STREET, #38-02/03, OCBC CENTRE, Singapore 049513",
         "jurisdiction": "Singapore", "entity_type": "controller",
         "services_provided": ["Regional operations", "Customer support"],
         "data_categories_processed": ["contact", "usage", "metadata"],
         "dpf_certified": False, "dpf_certification_url": ""},
    ],
    "data_processing_activities": [
        {"name": "Database Hosting Services",
         "description": "Provision of hosting services for applications and software services",
         "purpose": "service_provision", "legal_basis": "contract",
         "data_categories": ["content", "metadata", "technical", "authentication"],
         "data_subjects": ["end_users", "authorized_users"],
         "retention_period": "Duration of service agreement plus 30 days",
         "security_measures": ["AES-256 encryption at rest", "TLS 1.2 in transit",
                               "FIPS 140-2 HSM key storage"]},
        {"name": "User Authentication",
         "description": "Authentication and access management for authorized users",
         "purpose": "user_access", "legal_basis": "contract",
         "data_categories": ["authentication", "contact", "usage"],
         "data_subjects": ["authorized_users", "employees", "contractors"],
         "retention_period": "Duration of employment/contract plus 1 year",
         "security_measures": ["Password hashing", "MFA", "Session management", "Access logging"]},
        {"name": "IT and Customer Support",
         "description": "Technical support and customer service",
         "purpose": "it_support", "legal_basis": "legitimate_interests",
         "data_categories": ["contact", "communications", "usage", "technical"],
         "data_subjects": ["customers", "end_users"],
         "retention_period": "7 years for support tickets",
         "security_measures": ["Access controls", "Audit logging", "Data minimization"]},
        {"name": "Service Analytics",
         "description": "Analytics and improvement of services",
         "purpose": "analytics", "legal_basis": "legitimate_interests",
         "data_categories": ["usage", "technical", "metadata"],
         "data_subjects": ["end_users"],
         "retention_period": "1 year for analytics data",
         "security_measures": ["Anonymization", "Aggregation", "Access controls"]},
    ],
    "legal_frameworks": [
        {"jurisdiction": "United States", "framework_name": "FISA Section 702",
         "framework_type": "surveillance",
         "description": "Foreign Intelligence Surveillance Act Section 702 allows U.S. intelligence "
                        "agencies to conduct targeted surveillance of non-U.S. persons located outside "
                        "the United States.",
         "applicability": "Applies to electronic communications service providers",
         "safeguards": ["Judicial oversight by Foreign Intelligence Surveillance Court",
                        "Certification requirements for targeting", "Minimization procedures",
                        "EO 14086 redress mechanism"],
         "redress_mechanisms": ["Data Protection Review Court (DPRC)",
                                "Civil cause of action for compensatory damages",
                                "Injunction against unlawful orders",
                                "Challenge to legality of surveillance"],
         "risk_level": "medium"},
        {"jurisdiction": "United States", "framework_name": "Executive Order 12333",
         "framework_type": "surveillance",
         "description": "Authorizes U.S. intelligence agencies to conduct surveillance outside the "
                        "United States. Does not authorize compelled disclosure by companies.",
         "applicability": "Applies to intelligence activities conducted outside the U.S.",
         "safeguards": ["PPD-28 restrictions on bulk collection",
                        "Minimization of personal information",
                        "Least intrusive collection techniques",
                        "Attorney General approved procedures"],
         "redress_mechanisms": ["Limited direct redress", "Dependent on voluntary cooperation"],
         "risk_level": "low"},
        {"jurisdiction": "United States", "framework_name": "Executive Order 14086",
         "framework_type": "data_protection",
         "description": "Enhancing Safeguards for United States Signals Intelligence Activities. "
                        "Addresses Schrems II concerns.",
         "applicability": "Applies to signals intelligence activities affecting qualifying states "
                          "(EU, UK, etc.)",
         "safeguards": ["Binding safeguards limiting access to necessary and proportionate",
                        "Enhanced oversight of intelligence activities",
                        "Independent redress mechanism via DPRC"],
         "redress_mechanisms": ["Two-layer redress mechanism",
                                "Independent Data Protection Review Court",
                                "Binding authority on resolution"],
         "risk_level": "low"},
        {"jurisdiction": "Singapore", "framework_name": "Personal Data Protection Act (PDPA)",
         "framework_type": "data_protection",
         "description": "Singapore's primary data protection legislation setting baseline standards "
                        "for personal data protection.",
         "applicability": "Applies to all organizations processing personal data in Singapore",
         "safeguards": ["Consent requirements", "Purpose limitation", "Data minimization",
                        "Security obligations"],
         "redress_mechanisms": ["Complaints to Personal Data Protection Commission (PDPC)",
                                "PDPC enforcement actions",
                                "Private right of action for damages"],
         "risk_level": "low"},
        {"jurisdiction": "Singapore", "framework_name": "Criminal Procedure Code (CPC)",
         "framework_type": "law_enforcement",
         "description": "Grants authorities broad powers to seize, access and decrypt data in "
                        "connection with criminal investigations.",
         "applicability": "Applies to criminal investigations",
         "safeguards": ["Court order requirements", "Judicial oversight", "Appeal mechanisms"],
         "redress_mechanisms": ["Judicial review", "Appeals to Minister or designated panel"],
         "risk_level": "medium"},
    ],
    "data_transfers": [
        {"source_jurisdiction": "European Union", "destination_jurisdiction": "United States",
         "transfer_mechanism": "scc_module_two",
         "mechanism_details": "Standard Contractual Clauses Module Two (Controller to Processor)",
         "data_categories": ["content", "metadata", "authentication", "usage"],
         "subprocessor_names": ["Amazon Web Services", "Google Cloud", "Fly.io", "HubSpot",
                                "Notion", "Slack", "Sentry", "Stripe", "Cloudflare"],
         "risk_assessment": "TIA completed 2025-03-14",
         "mitigating_measures": ["Encryption in transit (TLS 1.2)", "Encryption at rest (AES-256)",
                                 "DPF certification verification", "Subprocessor due diligence",
                                 "Contractual safeguards"],
         "tia_reference": "SUPABASE-TIA-2025-001"},
        {"source_jurisdiction": "European Union", "destination_jurisdiction": "Singapore",
         "transfer_mechanism": "scc_module_two",
         "mechanism_details": "Standard Contractual Clauses Module Two (Controller to Processor)",
         "data_categories": ["contact", "usage", "metadata"],
         "subprocessor_names": ["Supabase Singapore"],
         "risk_assessment": "TIA completed 2025-03-14",
         "mitigating_measures": ["PDPA compliance verification", "Contractual safeguards",
                                 "Regional data residency where applicable"],
         "tia_reference": "SUPABASE-TIA-2025-001"},
    ],
    "risk_assessments": [
        {"assessment_type": "transfer", "subprocessor_name": "Amazon Web Services",
         "entity_type": "subprocessor",
         "risk_factors": [
             {"name": "Jurisdiction", "risk": "medium", "description": "US jurisdiction with FISA 702"},
             {"name": "Data sensitivity", "risk": "high", "description": "Hosts customer databases"},
             {"name": "DPF certification", "risk": "low", "description": "Certified to EU-US DPF"},
             {"name": "Encryption", "risk": "low", "description": "Strong encryption at rest and in transit"}],
         "risk_score": 35, "risk_level": "medium",
         "mitigating_measures": ["Verify DPF certification status quarterly",
                                 "Monitor for transparency reports",
                                 "Review encryption key management", "Maintain updated SCCs"],
         "residual_risk_score": 20, "reviewed_by": "Data Protection Officer",
         "next_review_date": "2025-09-14"},
        {"assessment_type": "transfer", "subprocessor_name": "Supabase Singapore",
         "entity_type": "subprocessor",
         "risk_factors": [
             {"name": "Jurisdiction", "risk": "medium",
              "description": "Singapore PDPA with some surveillance laws"},
             {"name": "Data sensitivity", "risk": "medium",
              "description": "Operational and support data"},
             {"name": "Legal framework", "risk": "low",
              "description": "Comprehensive PDPA with enforcement"},
             {"name": "Volume", "risk": "low", "description": "Limited data volume"}],
         "risk_score": 30, "risk_level": "medium",
         "mitigating_measures": ["Monitor PDPA amendments", "Review subprocessor agreements",
                                 "Assess data residency options"],
         "residual_risk_score": 15, "reviewed_by": "Data Protection Officer",
         "next_review_date": "2025-09-14"},
    ],
}


class TIAImporter:
    """Imports TIA-structured data into a ComplianceDatabaseManager."""

    def __init__(self, db: "ComplianceDatabaseManager") -> None:
        self.db = db

    def import_supabase_tia_template(self) -> Dict[str, int]:
        """Seed the database with the bundled Supabase TIA template data."""
        stats = {"subprocessors_added": 0, "activities_added": 0, "frameworks_added": 0,
                 "transfers_added": 0, "assessments_added": 0}

        name_to_id: Dict[str, int] = {}
        for s in SUPABASE_TIA_TEMPLATE["subprocessors"]:
            name_to_id[s["name"]] = self.db.add_subprocessor(**s)
            stats["subprocessors_added"] += 1

        for a in SUPABASE_TIA_TEMPLATE["data_processing_activities"]:
            self.db.add_processing_activity(**a)
            stats["activities_added"] += 1

        for f in SUPABASE_TIA_TEMPLATE["legal_frameworks"]:
            self.db.add_legal_framework(**f)
            stats["frameworks_added"] += 1

        for t in SUPABASE_TIA_TEMPLATE["data_transfers"]:
            transfer = {k: v for k, v in t.items() if k != "subprocessor_names"}
            transfer["subprocessors_involved"] = [
                name_to_id[n] for n in t.get("subprocessor_names", []) if n in name_to_id
            ]
            self.db.add_data_transfer(**transfer)
            stats["transfers_added"] += 1

        for r in SUPABASE_TIA_TEMPLATE["risk_assessments"]:
            assessment = {k: v for k, v in r.items() if k != "subprocessor_name"}
            name = r.get("subprocessor_name")
            if name in name_to_id:
                assessment["entity_id"] = name_to_id[name]
            self.db.add_risk_assessment(**assessment)
            stats["assessments_added"] += 1

        return stats

    def import_json_file(self, file_path: str) -> Dict[str, int]:
        """Import compliance data from a JSON file (see README for format)."""
        with open(file_path, "r", encoding="utf-8") as f:
            return self.db.import_json(json.load(f))

    def import_csv_file(self, file_path: str, data_type: str = "subprocessors") -> Dict[str, int]:
        """Import subprocessors from a CSV file."""
        if data_type != "subprocessors":
            raise ValueError(f"CSV import only supports subprocessors, got: {data_type}")
        added = 0
        with open(file_path, "r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                self.db.add_subprocessor(
                    name=row["name"],
                    legal_name=row.get("legal_name", ""),
                    address=row.get("address", ""),
                    jurisdiction=row.get("jurisdiction", ""),
                    entity_type=row.get("entity_type", "subprocessor"),
                    services_provided=[s.strip() for s in row.get("services", "").split(";")
                                       if s.strip()],
                    data_categories_processed=[c.strip() for c in row.get("data_categories", "").split(";")
                                               if c.strip()],
                    dpf_certified=row.get("dpf_certified", "").lower() in ("true", "1", "yes"),
                    dpf_certification_url=row.get("dpf_url", ""),
                )
                added += 1
        return {"subprocessors_added": added}
