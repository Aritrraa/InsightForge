import io
import openpyxl
from .schemas import ReportDocument

def _sanitize_cell(val):
    if val is None:
        return ""
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s

class ExcelRenderer:
    @staticmethod
    def render(doc: ReportDocument) -> bytes:
        wb = openpyxl.Workbook()
        
        # Summary Sheet
        ws_summary = wb.active
        ws_summary.title = "Summary"
        ws_summary.append(["Investigation Name", _sanitize_cell(doc.title)])
        ws_summary.append(["Generated At", doc.created_at.strftime('%Y-%m-%d %H:%M')])
        ws_summary.append(["Status", "COMPLETED"])
        ws_summary.append([])
        ws_summary.append(["Questions Analyzed"])
        for ex in doc.executions:
            ws_summary.append(["", _sanitize_cell(ex.query), _sanitize_cell(ex.status)])
            if ex.failed_tools:
                ws_summary.append(["", "FAILED TOOLS", ", ".join([_sanitize_cell(t) for t in ex.failed_tools])])
            
        # Sources Sheet
        ws_sources = wb.create_sheet("Sources")
        ws_sources.append(["Source ID", "Name", "Type"])
        for src in doc.sources:
            ws_sources.append([_sanitize_cell(src.get("id")), _sanitize_cell(src.get("name")), _sanitize_cell(src.get("type"))])
            
        # Findings Sheet
        ws_findings = wb.create_sheet("Findings")
        ws_findings.append(["Execution ID", "Query", "Finding Title", "Finding Body", "Evidence IDs"])
        for ex in doc.executions:
            if ex.finding:
                e_ids = ", ".join([str(e.id) for e in ex.finding.evidence_links])
                ws_findings.append([str(ex.id), _sanitize_cell(ex.query), _sanitize_cell(ex.finding.title or ""), _sanitize_cell(ex.finding.body), e_ids])
                
        # Evidence Index Sheet
        ws_evidence = wb.create_sheet("Evidence Index")
        ws_evidence.append(["Evidence ID", "Type", "Source", "Excerpt/Summary"])
        for ev in doc.all_evidence:
            ws_evidence.append([str(ev.id), _sanitize_cell(ev.evidence_type), _sanitize_cell(ev.source_name or ""), _sanitize_cell(ev.content_excerpt or "")])
            
        # Data Sheets
        sql_sheet_idx = 1
        for ev in doc.all_evidence:
            if ev.evidence_type == 'SQL_RESULT' and ev.location_json:
                data = ev.location_json
                if isinstance(data, list) and len(data) > 0:
                    ws_sql = wb.create_sheet(f"SQL_{sql_sheet_idx}")
                    headers = list(data[0].keys())
                    ws_sql.append([_sanitize_cell(h) for h in headers])
                    for row in data:
                        ws_sql.append([_sanitize_cell(row.get(h, '')) for h in headers])
                    sql_sheet_idx += 1
                    
            elif ev.evidence_type == 'FORECAST_RESULT':
                ws_f = wb.create_sheet("Forecast")
                data = ev.location_json if isinstance(ev.location_json, list) else ev.location_json.get('data', [])
                if data:
                    headers = list(data[0].keys())
                    ws_f.append([_sanitize_cell(h) for h in headers])
                    for row in data:
                        ws_f.append([_sanitize_cell(row.get(h, '')) for h in headers])
                        
            elif ev.evidence_type == 'ANOMALY_RESULT':
                ws_a = wb.create_sheet("Anomalies")
                data = ev.location_json if isinstance(ev.location_json, list) else ev.location_json.get('data', [])
                if data:
                    headers = list(data[0].keys())
                    ws_a.append([_sanitize_cell(h) for h in headers])
                    for row in data:
                        ws_a.append([_sanitize_cell(row.get(h, '')) for h in headers])

            elif ev.evidence_type == 'SENTIMENT_RESULT':
                ws_s = wb.create_sheet("Sentiment")
                data = ev.location_json if isinstance(ev.location_json, list) else ev.location_json.get('data', [])
                if data:
                    headers = list(data[0].keys())
                    ws_s.append([_sanitize_cell(h) for h in headers])
                    for row in data:
                        ws_s.append([_sanitize_cell(row.get(h, '')) for h in headers])
        
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.read()
