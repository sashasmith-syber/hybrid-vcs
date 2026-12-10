"""
Web dashboard for the Hybrid VCS compliance platform.

Serves a read-oriented dashboard and JSON API over the compliance database
using only the standard library. Default: http://localhost:8082/compliance
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Tuple
from urllib.parse import parse_qs, urlparse

from .compliance_database import ComplianceDatabaseManager
from .tia_importer import TIAImporter
from .compliance_reports import TIAReportGenerator, ComplianceDashboardGenerator

_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compliance Dashboard</title>
<style>
body { font-family: system-ui, sans-serif; margin: 2rem; color: #1a1a1a; background: #fff; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #666; padding: 0.4rem 0.6rem; text-align: left; }
th { background: #eee; }
.status-ok { color: #0a6b2d; }
.status-warn { color: #b00020; }
</style>
</head>
<body>
<main>
<h1>Compliance Dashboard</h1>
<p>Status: <strong class="{status_class}">{status}</strong> &middot; Generated: {generated_at}</p>
<h2>Key metrics</h2>
<table>
<caption>Compliance key metrics</caption>
<thead><tr><th scope="col">Metric</th><th scope="col">Value</th></tr></thead>
<tbody>{metrics}</tbody>
</table>
<h2>Subprocessors</h2>
<table>
<thead><tr><th scope="col">Name</th><th scope="col">Jurisdiction</th>
<th scope="col">DPF</th><th scope="col">TIA</th></tr></thead>
<tbody>{subprocessors}</tbody>
</table>
</main>
</body>
</html>
"""


def _render_dashboard(db: ComplianceDatabaseManager) -> str:
    dashboard = ComplianceDashboardGenerator(db).generate_dashboard_summary()
    exec_sum = dashboard["executive_summary"]
    status = exec_sum["compliance_status"]
    metrics = "".join(
        f"<tr><th scope=\"row\">{k.replace('_', ' ').title()}</th><td>{v}</td></tr>"
        for k, v in exec_sum.items() if k != "compliance_status"
    )
    subs = "".join(
        f"<tr><td>{s['name']}</td><td>{s.get('jurisdiction', '')}</td>"
        f"<td>{'Yes' if s.get('dpf_certified') else 'No'}</td>"
        f"<td>{'Done' if s.get('tia_completed') else 'Pending'}</td></tr>"
        for s in db.list_subprocessors()
    )
    return _PAGE.format(
        status=status,
        status_class="status-ok" if status == "compliant" else "status-warn",
        generated_at=dashboard["generated_at"],
        metrics=metrics,
        subprocessors=subs,
    )


def _json_response(handler: BaseHTTPRequestHandler, payload: Any, status: int = 200) -> None:
    body = json.dumps(payload, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _make_handler(db_path: str) -> type:
    class ComplianceHandler(BaseHTTPRequestHandler):
        def _db(self) -> ComplianceDatabaseManager:
            return ComplianceDatabaseManager(db_path)

        def do_GET(self) -> None:  # noqa: N802 (http.server API)
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            db = self._db()
            try:
                if path in ("", "/compliance"):
                    body = _render_dashboard(db).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif path == "/compliance/api/summary":
                    _json_response(self, db.get_compliance_summary())
                elif path == "/compliance/api/subprocessors":
                    _json_response(self, db.list_subprocessors())
                elif path == "/compliance/api/transfers":
                    _json_response(self, db.list_data_transfers())
                elif path == "/compliance/api/assessments":
                    _json_response(self, db.list_risk_assessments())
                elif path == "/compliance/api/dashboard":
                    _json_response(self, ComplianceDashboardGenerator(db).generate_dashboard_summary())
                elif path == "/compliance/api/gap-analysis":
                    _json_response(self, ComplianceDashboardGenerator(db).generate_gap_analysis())
                elif path.startswith("/compliance/tia/"):
                    self._handle_tia(db, path, parse_qs(parsed.query))
                else:
                    _json_response(self, {"error": "not found"}, status=404)
            finally:
                db.close()

        def do_POST(self) -> None:  # noqa: N802 (http.server API)
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            length = int(self.headers.get("Content-Length") or 0)
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                _json_response(self, {"error": "invalid JSON body"}, status=400)
                return
            db = self._db()
            try:
                if path == "/compliance/api/import":
                    if payload.get("type") == "supabase_template":
                        _json_response(self, TIAImporter(db).import_supabase_tia_template())
                    else:
                        _json_response(self, {"error": "unsupported import type"}, status=400)
                elif path == "/compliance/api/generate-tia":
                    try:
                        result = TIAReportGenerator(db).generate_tia(
                            payload["exporter_name"], payload["importer_name"],
                            output_format=payload.get("format", "json"),
                        )
                    except (KeyError, ValueError) as exc:
                        _json_response(self, {"error": str(exc)}, status=400)
                        return
                    _json_response(self, {"report_id": result["report_id"],
                                          "format": result["format"],
                                          "data": result["data"],
                                          "content": result["content"]})
                else:
                    _json_response(self, {"error": "not found"}, status=404)
            finally:
                db.close()

        def _handle_tia(self, db: ComplianceDatabaseManager, path: str,
                        query: dict) -> None:
            try:
                sub_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                _json_response(self, {"error": "invalid subprocessor id"}, status=400)
                return
            sub = next((s for s in db.list_subprocessors() if s["id"] == sub_id), None)
            if sub is None:
                _json_response(self, {"error": "subprocessor not found"}, status=404)
                return
            fmt = (query.get("format") or ["json"])[0]
            try:
                result = TIAReportGenerator(db).generate_tia(
                    "Data Exporter", sub["name"], output_format=fmt)
            except ValueError as exc:
                _json_response(self, {"error": str(exc)}, status=400)
                return
            _json_response(self, {"report_id": result["report_id"], "data": result["data"],
                                  "content": result["content"]})

        def log_message(self, format: str, *args: Any) -> None:
            pass  # keep console clean; use dashboard for status

    return ComplianceHandler


def serve(db_path: str = "compliance.db", host: str = "localhost", port: int = 8082) -> None:
    server = HTTPServer((host, port), _make_handler(db_path))
    print(f"Compliance dashboard: http://{host}:{port}/compliance")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def create_server(db_path: str = "compliance.db", host: str = "localhost",
                  port: int = 8082) -> Tuple[HTTPServer, str]:
    """Create (without starting) the compliance HTTP server. Useful for tests."""
    server = HTTPServer((host, port), _make_handler(db_path))
    return server, f"http://{host}:{port}/compliance"
