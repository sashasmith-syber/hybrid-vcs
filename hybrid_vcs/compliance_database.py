"""
Compliance database layer for the Hybrid VCS compliance platform.

SQLite-backed store for subprocessors, data processing activities, legal
frameworks, data transfers, risk assessments and generated compliance
reports. JSON-encoded columns are transparently serialized/deserialized.
"""

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, cast

SCHEMA = """
CREATE TABLE IF NOT EXISTS subprocessors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    legal_name TEXT,
    address TEXT,
    jurisdiction TEXT,
    entity_type TEXT,
    services_provided TEXT,
    data_categories_processed TEXT,
    dpf_certified INTEGER DEFAULT 0,
    dpf_certification_url TEXT,
    tia_completed INTEGER DEFAULT 0,
    tia_date TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS data_processing_activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    purpose TEXT,
    legal_basis TEXT,
    data_categories TEXT,
    data_subjects TEXT,
    retention_period TEXT,
    security_measures TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS legal_frameworks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jurisdiction TEXT NOT NULL,
    framework_name TEXT NOT NULL,
    framework_type TEXT,
    description TEXT,
    applicability TEXT,
    safeguards TEXT,
    redress_mechanisms TEXT,
    risk_level TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS data_transfers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_jurisdiction TEXT,
    destination_jurisdiction TEXT,
    transfer_mechanism TEXT,
    mechanism_details TEXT,
    data_categories TEXT,
    subprocessors_involved TEXT,
    risk_assessment TEXT,
    mitigating_measures TEXT,
    tia_reference TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS risk_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_type TEXT,
    entity_id INTEGER,
    entity_type TEXT,
    risk_factors TEXT,
    risk_score INTEGER,
    risk_level TEXT,
    mitigating_measures TEXT,
    residual_risk_score INTEGER,
    assessment_date TIMESTAMP,
    reviewed_by TEXT,
    next_review_date TEXT
);
CREATE TABLE IF NOT EXISTS compliance_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_type TEXT,
    title TEXT,
    content TEXT,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    generated_by TEXT,
    status TEXT DEFAULT 'draft'
);
CREATE TABLE IF NOT EXISTS data_categories_master (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_code TEXT UNIQUE NOT NULL,
    category_name TEXT,
    description TEXT,
    sensitivity_level TEXT,
    examples TEXT,
    retention_guidance TEXT
);
CREATE TABLE IF NOT EXISTS jurisdictions_master (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jurisdiction_code TEXT UNIQUE NOT NULL,
    jurisdiction_name TEXT,
    adequacy_status TEXT,
    key_legislation TEXT,
    supervisory_authority TEXT,
    redress_mechanisms TEXT
);
"""

DATA_CATEGORIES_MASTER = [
    ("authentication", "Authentication Data", "User credentials, passwords, tokens",
     "high", ["passwords", "api_keys", "session_tokens"], "Delete after account closure"),
    ("contact", "Contact Information", "Names, emails, phone numbers",
     "medium", ["email", "phone", "address"], "Delete after 7 years of inactivity"),
    ("usage", "Usage Data", "IP addresses, access logs, activity data",
     "low", ["ip_address", "user_agent", "access_logs"], "Delete after 1 year"),
    ("payment", "Payment Information", "Credit cards, billing addresses, transaction history",
     "high", ["credit_card", "billing_address", "transaction_id"], "Delete after 7 years per tax law"),
    ("location", "Location Data", "Geographic coordinates, approximate location",
     "medium", ["gps_coordinates", "ip_geolocation", "postal_code"], "Delete after 1 year"),
    ("content", "User Content", "Text, images, files uploaded by users",
     "medium", ["documents", "images", "messages"], "Delete after account closure"),
]

JURISDICTIONS_MASTER = [
    ("USA", "United States", "partial",
     ["FISA 702", "EO 12333", "CCPA", "State privacy laws"],
     "Federal Trade Commission (FTC)",
     ["Data Protection Review Court", "Civil actions", "Injunctions"]),
    ("EU", "European Union", "adequate",
     ["GDPR", "ePrivacy Directive", "NIS2"],
     "European Data Protection Board (EDPB)",
     ["Supervisory authorities", "CJEU", "National courts"]),
    ("UK", "United Kingdom", "adequate",
     ["UK GDPR", "Data Protection Act 2018"],
     "Information Commissioner's Office (ICO)",
     ["ICO complaints", "Tribunals", "Courts"]),
    ("Singapore", "Singapore", "none",
     ["PDPA", "CPC", "OSA", "Cybersecurity Act"],
     "Personal Data Protection Commission (PDPC)",
     ["PDPC complaints", "Judicial review", "Appeals"]),
]

# Columns stored as JSON text in each table
_JSON_COLUMNS = {
    "subprocessors": {"services_provided", "data_categories_processed"},
    "data_processing_activities": {"data_categories", "data_subjects", "security_measures"},
    "legal_frameworks": {"safeguards", "redress_mechanisms"},
    "data_transfers": {"data_categories", "subprocessors_involved", "mitigating_measures"},
    "risk_assessments": {"risk_factors", "mitigating_measures"},
    "data_categories_master": {"examples"},
    "jurisdictions_master": {"key_legislation", "redress_mechanisms"},
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ComplianceDatabaseManager:
    """SQLite-backed manager for all compliance platform data."""

    def __init__(self, db_path: str = "compliance.db"):
        self.db_path = db_path
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    # ------------------------------------------------------------------
    # Master data
    # ------------------------------------------------------------------
    def initialize_master_data(self) -> None:
        """Idempotently seed data category and jurisdiction master tables."""
        cur = self._conn.cursor()
        for code, name, desc, level, examples, retention in DATA_CATEGORIES_MASTER:
            cur.execute(
                "INSERT OR IGNORE INTO data_categories_master "
                "(category_code, category_name, description, sensitivity_level, examples, retention_guidance) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (code, name, desc, level, json.dumps(examples), retention),
            )
        for code, name, adequacy, legislation, authority, redress in JURISDICTIONS_MASTER:
            cur.execute(
                "INSERT OR IGNORE INTO jurisdictions_master "
                "(jurisdiction_code, jurisdiction_name, adequacy_status, key_legislation, "
                "supervisory_authority, redress_mechanisms) VALUES (?, ?, ?, ?, ?, ?)",
                (code, name, adequacy, json.dumps(legislation), authority, json.dumps(redress)),
            )
        self._conn.commit()

    # ------------------------------------------------------------------
    # Insert helpers
    # ------------------------------------------------------------------
    def add_subprocessor(self, name: str, legal_name: str = "", address: str = "",
                         jurisdiction: str = "", entity_type: str = "subprocessor",
                         services_provided: Optional[List[str]] = None,
                         data_categories_processed: Optional[List[str]] = None,
                         dpf_certified: bool = False, dpf_certification_url: str = "",
                         tia_completed: bool = False, tia_date: str = "") -> int:
        cur = self._conn.execute(
            "INSERT INTO subprocessors (name, legal_name, address, jurisdiction, entity_type, "
            "services_provided, data_categories_processed, dpf_certified, dpf_certification_url, "
            "tia_completed, tia_date, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (name, legal_name, address, jurisdiction, entity_type,
             json.dumps(services_provided or []), json.dumps(data_categories_processed or []),
             int(dpf_certified), dpf_certification_url, int(tia_completed), tia_date,
             _now(), _now()),
        )
        self._conn.commit()
        return cast(int, cur.lastrowid)

    def add_processing_activity(self, name: str, description: str = "", purpose: str = "",
                                legal_basis: str = "", data_categories: Optional[List[str]] = None,
                                data_subjects: Optional[List[str]] = None,
                                retention_period: str = "",
                                security_measures: Optional[List[str]] = None) -> int:
        cur = self._conn.execute(
            "INSERT INTO data_processing_activities (name, description, purpose, legal_basis, "
            "data_categories, data_subjects, retention_period, security_measures, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (name, description, purpose, legal_basis, json.dumps(data_categories or []),
             json.dumps(data_subjects or []), retention_period,
             json.dumps(security_measures or []), _now(), _now()),
        )
        self._conn.commit()
        return cast(int, cur.lastrowid)

    def add_legal_framework(self, jurisdiction: str, framework_name: str,
                            framework_type: str = "", description: str = "",
                            applicability: str = "", safeguards: Optional[List[str]] = None,
                            redress_mechanisms: Optional[List[str]] = None,
                            risk_level: str = "") -> int:
        cur = self._conn.execute(
            "INSERT INTO legal_frameworks (jurisdiction, framework_name, framework_type, description, "
            "applicability, safeguards, redress_mechanisms, risk_level, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (jurisdiction, framework_name, framework_type, description, applicability,
             json.dumps(safeguards or []), json.dumps(redress_mechanisms or []),
             risk_level, _now()),
        )
        self._conn.commit()
        return cast(int, cur.lastrowid)

    def add_data_transfer(self, source_jurisdiction: str = "", destination_jurisdiction: str = "",
                          transfer_mechanism: str = "", mechanism_details: str = "",
                          data_categories: Optional[List[str]] = None,
                          subprocessors_involved: Optional[List[int]] = None,
                          risk_assessment: str = "",
                          mitigating_measures: Optional[List[str]] = None,
                          tia_reference: str = "") -> int:
        cur = self._conn.execute(
            "INSERT INTO data_transfers (source_jurisdiction, destination_jurisdiction, "
            "transfer_mechanism, mechanism_details, data_categories, subprocessors_involved, "
            "risk_assessment, mitigating_measures, tia_reference, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (source_jurisdiction, destination_jurisdiction, transfer_mechanism, mechanism_details,
             json.dumps(data_categories or []), json.dumps(subprocessors_involved or []),
             risk_assessment, json.dumps(mitigating_measures or []), tia_reference, _now()),
        )
        self._conn.commit()
        return cast(int, cur.lastrowid)

    def add_risk_assessment(self, assessment_type: str = "", entity_id: Optional[int] = None,
                            entity_type: str = "", risk_factors: Optional[List[Dict[str, Any]]] = None,
                            risk_score: int = 0, risk_level: str = "",
                            mitigating_measures: Optional[List[str]] = None,
                            residual_risk_score: Optional[int] = None,
                            reviewed_by: str = "", next_review_date: str = "") -> int:
        cur = self._conn.execute(
            "INSERT INTO risk_assessments (assessment_type, entity_id, entity_type, risk_factors, "
            "risk_score, risk_level, mitigating_measures, residual_risk_score, assessment_date, "
            "reviewed_by, next_review_date) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (assessment_type, entity_id, entity_type, json.dumps(risk_factors or []),
             risk_score, risk_level, json.dumps(mitigating_measures or []),
             residual_risk_score, _now(), reviewed_by, next_review_date),
        )
        self._conn.commit()
        return cast(int, cur.lastrowid)

    def save_report(self, report_type: str, title: str, content: Any,
                    generated_by: str = "system", status: str = "draft") -> int:
        cur = self._conn.execute(
            "INSERT INTO compliance_reports (report_type, title, content, generated_at, generated_by, status) "
            "VALUES (?,?,?,?,?,?)",
            (report_type, title,
             content if isinstance(content, str) else json.dumps(content),
             _now(), generated_by, status),
        )
        self._conn.commit()
        return cast(int, cur.lastrowid)

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------
    def _rows(self, table: str, where: str = "", params: tuple = ()) -> List[Dict[str, Any]]:
        sql = f"SELECT * FROM {table}" + (f" WHERE {where}" if where else "")
        out = []
        for row in self._conn.execute(sql, params):
            record = dict(row)
            for col in _JSON_COLUMNS.get(table, ()):
                if col in record and isinstance(record[col], str) and record[col]:
                    try:
                        record[col] = json.loads(record[col])
                    except json.JSONDecodeError:
                        pass
            out.append(record)
        return out

    def list_subprocessors(self, jurisdiction: Optional[str] = None) -> List[Dict[str, Any]]:
        if jurisdiction:
            return self._rows("subprocessors", "jurisdiction = ?", (jurisdiction,))
        return self._rows("subprocessors")

    def get_subprocessor_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        rows = self._rows("subprocessors", "name = ? OR legal_name = ?", (name, name))
        return rows[0] if rows else None

    def list_processing_activities(self) -> List[Dict[str, Any]]:
        return self._rows("data_processing_activities")

    def list_legal_frameworks(self, jurisdiction: Optional[str] = None) -> List[Dict[str, Any]]:
        if jurisdiction:
            return self._rows("legal_frameworks", "jurisdiction = ?", (jurisdiction,))
        return self._rows("legal_frameworks")

    def list_data_transfers(self) -> List[Dict[str, Any]]:
        return self._rows("data_transfers")

    def list_risk_assessments(self) -> List[Dict[str, Any]]:
        return self._rows("risk_assessments")

    def get_jurisdiction_info(self, jurisdiction_name: str) -> Optional[Dict[str, Any]]:
        rows = self._rows("jurisdictions_master",
                          "jurisdiction_name = ? OR jurisdiction_code = ?",
                          (jurisdiction_name, jurisdiction_name))
        return rows[0] if rows else None

    # ------------------------------------------------------------------
    # Aggregates
    # ------------------------------------------------------------------
    def get_compliance_summary(self) -> Dict[str, Any]:
        subs = self.list_subprocessors()
        transfers = self.list_data_transfers()
        assessments = self.list_risk_assessments()

        by_jurisdiction: Dict[str, int] = {}
        for s in subs:
            by_jurisdiction[s.get("jurisdiction") or "unknown"] = \
                by_jurisdiction.get(s.get("jurisdiction") or "unknown", 0) + 1

        by_level: Dict[str, int] = {}
        scores = []
        for a in assessments:
            level = a.get("risk_level") or "unknown"
            by_level[level] = by_level.get(level, 0) + 1
            if a.get("risk_score") is not None:
                scores.append(a["risk_score"])

        return {
            "generated_at": _now(),
            "subprocessors": {
                "total": len(subs),
                "dpf_certified": sum(1 for s in subs if s.get("dpf_certified")),
                "tia_completed": sum(1 for s in subs if s.get("tia_completed")),
                "by_jurisdiction": by_jurisdiction,
            },
            "data_transfers": len(transfers),
            "processing_activities": len(self.list_processing_activities()),
            "legal_frameworks": len(self.list_legal_frameworks()),
            "risk_assessments": {
                "total": len(assessments),
                "by_level": by_level,
                "average_score": round(sum(scores) / len(scores), 1) if scores else None,
            },
            "reports": self._conn.execute("SELECT COUNT(*) FROM compliance_reports").fetchone()[0],
        }

    # ------------------------------------------------------------------
    # Bulk export / import
    # ------------------------------------------------------------------
    def export_all(self) -> Dict[str, Any]:
        return {
            "subprocessors": self.list_subprocessors(),
            "data_processing_activities": self.list_processing_activities(),
            "legal_frameworks": self.list_legal_frameworks(),
            "data_transfers": self.list_data_transfers(),
            "risk_assessments": self.list_risk_assessments(),
            "generated_at": _now(),
        }

    def import_json(self, data: Dict[str, Any]) -> Dict[str, int]:
        stats = {"subprocessors_added": 0, "activities_added": 0, "frameworks_added": 0,
                 "transfers_added": 0, "assessments_added": 0}
        id_map: Dict[int, int] = {}
        for s in data.get("subprocessors", []):
            new_id = self.add_subprocessor(
                name=s["name"], legal_name=s.get("legal_name", ""), address=s.get("address", ""),
                jurisdiction=s.get("jurisdiction", ""), entity_type=s.get("entity_type", "subprocessor"),
                services_provided=s.get("services_provided"),
                data_categories_processed=s.get("data_categories_processed"),
                dpf_certified=bool(s.get("dpf_certified")),
                dpf_certification_url=s.get("dpf_certification_url", ""),
                tia_completed=bool(s.get("tia_completed")), tia_date=s.get("tia_date", ""),
            )
            if s.get("id") is not None:
                id_map[int(s["id"])] = new_id
            stats["subprocessors_added"] += 1
        for a in data.get("data_processing_activities", []):
            self.add_processing_activity(
                name=a["name"], description=a.get("description", ""), purpose=a.get("purpose", ""),
                legal_basis=a.get("legal_basis", ""), data_categories=a.get("data_categories"),
                data_subjects=a.get("data_subjects"), retention_period=a.get("retention_period", ""),
                security_measures=a.get("security_measures"),
            )
            stats["activities_added"] += 1
        for f in data.get("legal_frameworks", []):
            self.add_legal_framework(
                jurisdiction=f["jurisdiction"], framework_name=f["framework_name"],
                framework_type=f.get("framework_type", ""), description=f.get("description", ""),
                applicability=f.get("applicability", ""), safeguards=f.get("safeguards"),
                redress_mechanisms=f.get("redress_mechanisms"), risk_level=f.get("risk_level", ""),
            )
            stats["frameworks_added"] += 1
        for t in data.get("data_transfers", []):
            involved = [id_map.get(i, i) for i in t.get("subprocessors_involved", [])]
            self.add_data_transfer(
                source_jurisdiction=t.get("source_jurisdiction", ""),
                destination_jurisdiction=t.get("destination_jurisdiction", ""),
                transfer_mechanism=t.get("transfer_mechanism", ""),
                mechanism_details=t.get("mechanism_details", ""),
                data_categories=t.get("data_categories"),
                subprocessors_involved=involved,
                risk_assessment=t.get("risk_assessment", ""),
                mitigating_measures=t.get("mitigating_measures"),
                tia_reference=t.get("tia_reference", ""),
            )
            stats["transfers_added"] += 1
        for r in data.get("risk_assessments", []):
            entity_id = r.get("entity_id")
            if r.get("entity_type") == "subprocessor" and entity_id in id_map:
                entity_id = id_map[entity_id]
            self.add_risk_assessment(
                assessment_type=r.get("assessment_type", ""), entity_id=entity_id,
                entity_type=r.get("entity_type", ""), risk_factors=r.get("risk_factors"),
                risk_score=r.get("risk_score", 0), risk_level=r.get("risk_level", ""),
                mitigating_measures=r.get("mitigating_measures"),
                residual_risk_score=r.get("residual_risk_score"),
                reviewed_by=r.get("reviewed_by", ""), next_review_date=r.get("next_review_date", ""),
            )
            stats["assessments_added"] += 1
        return stats
