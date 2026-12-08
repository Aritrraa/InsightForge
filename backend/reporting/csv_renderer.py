import io
import csv
from .schemas import ReportDocument

def _sanitize_cell(val) -> str:
    if val is None:
        return ""
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s

class CSVRenderer:
    @staticmethod
    def render(doc: ReportDocument) -> bytes:
        buf = io.StringIO()
        writer = csv.writer(buf)
        
        has_data = False
        for ev in doc.all_evidence:
            if ev.evidence_type in ['SQL_RESULT', 'FORECAST_RESULT', 'ANOMALY_RESULT', 'SENTIMENT_RESULT'] and ev.location_json:
                data = ev.location_json
                if not isinstance(data, list):
                    data = data.get('data', [])
                if data and isinstance(data, list):
                    writer.writerow([f"--- Evidence {ev.id} ({ev.evidence_type}) ---"])
                    headers = list(data[0].keys())
                    writer.writerow([_sanitize_cell(h) for h in headers])
                    for row in data:
                        writer.writerow([_sanitize_cell(row.get(h, '')) for h in headers])
                    writer.writerow([])
                    has_data = True
                    
        if not has_data:
            writer.writerow(["No tabular data available for export."])
            
        buf.seek(0)
        return buf.read().encode('utf-8')
