"""
Compliance report generation for the Hybrid VCS compliance platform.

Generates audit-ready Transfer Impact Assessments (JSON / Markdown / HTML),
dashboard summaries and gap analyses from the compliance database.
"""

import html
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from .compliance_database import ComplianceDatabaseManager

RISK_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
HIGH_SENSITIVITY_CATEGORIES = {"authentication", "payment"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


class TIAReportGenerator:
    """Builds Transfer Impact Assessment documents from database content."""

    def __init__(self, db: "ComplianceDatabaseManager") -> None:
        self.db = db

    def generate_tia(self, data_exporter_name: str, data_importer_name: str,
                     output_format: str = "json") -> Dict[str, Any]:
        importer = self.db.get_subprocessor_by_name(data_importer_name)
        if importer is None:
            raise ValueError(f"Subprocessor not found: {data_importer_name}")

        jurisdiction = importer.get("jurisdiction") or ""
        frameworks = self.db.list_legal_frameworks(jurisdiction) if jurisdiction else []
        activities = self.db.list_processing_activities()
        transfers = [
            t for t in self.db.list_data_transfers()
            if importer.get("id") in (t.get("subprocessors_involved") or [])
        ]
        assessments = [
            a for a in self.db.list_risk_assessments()
            if a.get("entity_type") == "subprocessor" and a.get("entity_id") == importer.get("id")
        ]
        jurisdiction_info = self.db.get_jurisdiction_info(jurisdiction) if jurisdiction else None

        title = f"Transfer Impact Assessment: {data_exporter_name} \u2192 {data_importer_name}"
        tia: Dict[str, Any] = {
            "document_metadata": {
                "title": title,
                "document_id": f"TIA-{_now()[:10]}-{importer.get('id')}",
                "generated_at": _now(),
                "version": "1.0",
                "status": "draft",
            },
            "parties": {
                "data_exporter": {"name": data_exporter_name, "role": "controller"},
                "data_importer": {
                    "name": importer.get("name"),
                    "legal_name": importer.get("legal_name"),
                    "address": importer.get("address"),
                    "jurisdiction": jurisdiction,
                    "role": importer.get("entity_type") or "processor",
                    "dpf_certified": bool(importer.get("dpf_certified")),
                    "dpf_certification_url": importer.get("dpf_certification_url"),
                },
            },
            "transfer_overview": {
                "transfers": transfers,
                "legal_mechanisms": sorted({t.get("transfer_mechanism") for t in transfers
                                            if t.get("transfer_mechanism")}),
                "jurisdictions": sorted({t.get("destination_jurisdiction") for t in transfers
                                         if t.get("destination_jurisdiction")}),
            },
            "systematic_description": {
                "processing_activities": activities,
                "data_categories": importer.get("data_categories_processed") or [],
                "services": importer.get("services_provided") or [],
                "technical_measures": sorted({
                    m for a in activities for m in (a.get("security_measures") or [])
                }),
            },
            "regulatory_framework": {
                "jurisdiction": jurisdiction,
                "adequacy_status": (jurisdiction_info or {}).get("adequacy_status", "unknown"),
                "frameworks": frameworks,
            },
            "requests_for_access": {
                "known_requests": None,
                "transparency_reporting": "Review importer transparency reports during each "
                                          "assessment cycle.",
            },
            "mitigating_measures": sorted({
                m for t in transfers for m in (t.get("mitigating_measures") or [])
            }),
            "risk_assessment": {
                "assessments": assessments,
                "highest_risk_level": max(
                    (a.get("risk_level") for a in assessments if a.get("risk_level")),
                    key=lambda lvl: RISK_ORDER.get(str(lvl), 0), default=None,
                ),
            },
            "conclusion": self._build_conclusion(importer, assessments, jurisdiction_info),
            "appendices": {
                "subprocessor_inventory": self.db.list_subprocessors(),
                "processing_activities": activities,
            },
        }

        content: Optional[str] = None
        if output_format == "markdown":
            content = self._render_markdown(tia)
        elif output_format == "html":
            content = self._render_html(tia)
        elif output_format != "json":
            raise ValueError(f"Unsupported format: {output_format}")

        report_id = self.db.save_report("tia", title, tia, generated_by="TIAReportGenerator")
        return {"format": output_format, "data": tia, "content": content, "report_id": report_id}

    @staticmethod
    def _build_conclusion(importer: Dict[str, Any], assessments: List[Dict[str, Any]],
                          jurisdiction_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        residual = [score for score in
                    (a.get("residual_risk_score") for a in assessments)
                    if score is not None]
        adequacy = (jurisdiction_info or {}).get("adequacy_status", "unknown")
        recommendations: List[str] = []
        if not importer.get("tia_completed"):
            recommendations.append("Complete and sign off the TIA for this subprocessor.")
        if not importer.get("dpf_certified"):
            recommendations.append("Verify alternative transfer safeguards (e.g. SCCs) given the "
                                   "absence of DPF certification.")
        if adequacy in ("none", "partial"):
            recommendations.append(f"Monitor legal developments in {importer.get('jurisdiction')} "
                                   f"(adequacy status: {adequacy}).")
        return {
            "overall_assessment": "Transfer may proceed subject to the listed mitigating measures."
                                  if not recommendations else
                                  "Transfer requires remediation before sign-off.",
            "residual_risk_score": min(residual) if residual else None,
            "recommendations": recommendations,
            "next_review": (assessments[0].get("next_review_date") if assessments else None),
        }

    @staticmethod
    def _render_markdown(tia: Dict[str, Any]) -> str:
        meta = tia["document_metadata"]
        imp = tia["parties"]["data_importer"]
        lines = [
            f"# {meta['title']}", "",
            f"- **Document ID:** {meta['document_id']}",
            f"- **Generated:** {meta['generated_at']}",
            f"- **Version:** {meta['version']}", "",
            "## Parties", "",
            f"- **Data Exporter:** {tia['parties']['data_exporter']['name']} (controller)",
            f"- **Data Importer:** {imp['legal_name'] or imp['name']} ({imp['role']})",
            f"- **Jurisdiction:** {imp['jurisdiction']}",
            f"- **DPF Certified:** {'Yes' if imp['dpf_certified'] else 'No'}", "",
            "## Regulatory Framework", "",
        ]
        for fw in tia["regulatory_framework"]["frameworks"]:
            lines += [f"### {fw['framework_name']} ({fw['framework_type']})", "",
                      fw.get("description") or "", ""]
        lines += ["## Mitigating Measures", ""]
        lines += [f"- {m}" for m in tia["mitigating_measures"]]
        lines += ["", "## Conclusion", "", tia["conclusion"]["overall_assessment"], ""]
        lines += [f"- {r}" for r in tia["conclusion"]["recommendations"]]
        return "\n".join(lines) + "\n"

    @staticmethod
    def _render_html(tia: Dict[str, Any]) -> str:
        meta = tia["document_metadata"]
        imp = tia["parties"]["data_importer"]
        frameworks = "".join(
            f"<li><strong>{_esc(fw['framework_name'])}</strong> ({_esc(fw['framework_type'])}): "
            f"{_esc(fw.get('description', ''))}</li>"
            for fw in tia["regulatory_framework"]["frameworks"]
        )
        measures = "".join(f"<li>{_esc(m)}</li>" for m in tia["mitigating_measures"])
        recommendations = "".join(f"<li>{_esc(r)}</li>"
                                  for r in tia["conclusion"]["recommendations"])
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(meta['title'])}</title>
</head>
<body>
<main>
<h1>{_esc(meta['title'])}</h1>
<p>Document ID: {_esc(meta['document_id'])} &middot; Generated: {_esc(meta['generated_at'])} &middot;
Version {_esc(meta['version'])}</p>
<h2>Parties</h2>
<ul>
<li>Data Exporter: {_esc(tia['parties']['data_exporter']['name'])} (controller)</li>
<li>Data Importer: {_esc(imp['legal_name'] or imp['name'])} ({_esc(imp['role'])}), {_esc(imp['jurisdiction'])}</li>
<li>DPF Certified: {'Yes' if imp['dpf_certified'] else 'No'}</li>
</ul>
<h2>Regulatory Framework</h2>
<ul>{frameworks}</ul>
<h2>Mitigating Measures</h2>
<ul>{measures}</ul>
<h2>Conclusion</h2>
<p>{_esc(tia['conclusion']['overall_assessment'])}</p>
<ul>{recommendations}</ul>
</main>
</body>
</html>
"""


class ComplianceDashboardGenerator:
    """Builds dashboard summaries and gap analyses from compliance data."""

    def __init__(self, db: "ComplianceDatabaseManager") -> None:
        self.db = db

    def generate_dashboard_summary(self) -> Dict[str, Any]:
        summary = self.db.get_compliance_summary()
        gaps = self.generate_gap_analysis()
        assessments = self.db.list_risk_assessments()

        highest = max((a.get("risk_level") for a in assessments if a.get("risk_level")),
                      key=lambda lvl: RISK_ORDER.get(str(lvl), 0), default="unknown")
        status = "compliant" if not gaps["critical_gaps"] and not gaps["high_priority_gaps"] \
            else "attention_required"

        return {
            "generated_at": _now(),
            "executive_summary": {
                "compliance_status": status,
                "overall_risk_level": highest,
                "total_subprocessors": summary["subprocessors"]["total"],
                "dpf_certified": summary["subprocessors"]["dpf_certified"],
                "tia_completed": summary["subprocessors"]["tia_completed"],
                "open_critical_gaps": len(gaps["critical_gaps"]),
                "open_high_priority_gaps": len(gaps["high_priority_gaps"]),
            },
            "subprocessor_overview": summary["subprocessors"],
            "transfer_overview": {
                "total_transfers": summary["data_transfers"],
                "transfers": self.db.list_data_transfers(),
            },
            "risk_overview": summary["risk_assessments"],
        }

    def generate_gap_analysis(self) -> Dict[str, Any]:
        critical: List[Dict[str, Any]] = []
        high: List[Dict[str, Any]] = []
        recommendations: List[str] = []
        today = date.today().isoformat()

        for s in self.db.list_subprocessors():
            categories = set(s.get("data_categories_processed") or [])
            if categories & HIGH_SENSITIVITY_CATEGORIES and not s.get("tia_completed"):
                critical.append({
                    "type": "missing_tia_high_sensitivity",
                    "subprocessor": s.get("name"),
                    "detail": f"Processes high-sensitivity data "
                              f"({', '.join(sorted(categories & HIGH_SENSITIVITY_CATEGORIES))}) "
                              f"without a completed TIA.",
                })
            elif not s.get("tia_completed") and not s.get("dpf_certified"):
                high.append({
                    "type": "missing_tia_and_dpf",
                    "subprocessor": s.get("name"),
                    "detail": "No completed TIA and no DPF certification; verify alternative "
                              "transfer safeguards.",
                })

        for t in self.db.list_data_transfers():
            dest = t.get("destination_jurisdiction") or ""
            info = self.db.get_jurisdiction_info(dest)
            if info and info.get("adequacy_status") == "none":
                high.append({
                    "type": "non_adequate_destination",
                    "transfer_id": t.get("id"),
                    "detail": f"Transfer to {dest} (adequacy status: none) relies on "
                              f"{t.get('transfer_mechanism') or 'unspecified mechanism'}.",
                })

        for a in self.db.list_risk_assessments():
            review = a.get("next_review_date")
            if review and review < today:
                high.append({
                    "type": "overdue_risk_review",
                    "assessment_id": a.get("id"),
                    "detail": f"Risk assessment review was due {review}.",
                })

        if critical:
            recommendations.append("Prioritize TIA completion for subprocessors handling "
                                   "high-sensitivity data.")
        if high:
            recommendations.append("Schedule remediation for high-priority gaps before the "
                                   "next audit cycle.")
        if not critical and not high:
            recommendations.append("No urgent gaps detected; maintain the periodic review schedule.")

        return {"critical_gaps": critical, "high_priority_gaps": high,
                "recommendations": recommendations, "generated_at": _now()}
