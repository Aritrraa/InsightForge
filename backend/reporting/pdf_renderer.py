import io
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

from .schemas import ReportDocument
from .chart_renderer import ChartRenderer

class PDFRenderer:
    @staticmethod
    def render(doc: ReportDocument) -> bytes:
        buf = io.BytesIO()
        pdf = SimpleDocTemplate(buf, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#0B3D2E'),
            spaceAfter=30
        )
        h2_style = ParagraphStyle(
            'H2Style',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#0B3D2E'),
            spaceBefore=20,
            spaceAfter=10
        )
        normal_style = styles['Normal']
        
        story = []
        
        # Cover / Header
        story.append(Paragraph(doc.title, title_style))
        story.append(Paragraph(f"Generated: {doc.created_at.strftime('%Y-%m-%d %H:%M')}", normal_style))
        story.append(Paragraph(f"Investigation ID: {str(doc.investigation_id)}", normal_style))
        story.append(Spacer(1, 0.5 * inch))
        
        if doc.summary:
            story.append(Paragraph("Executive Summary", h2_style))
            story.append(Paragraph(doc.summary, normal_style))
            story.append(Spacer(1, 0.2 * inch))
            
        # Context
        story.append(Paragraph("Investigation Context", h2_style))
        story.append(Paragraph(f"Questions Asked: {len(doc.executions)}", normal_style))
        story.append(Paragraph(f"Sources Analyzed: {len(doc.sources)}", normal_style))
        story.append(Spacer(1, 0.2 * inch))
        
        # Key Findings
        story.append(Paragraph("Key Findings", h2_style))
        for ex in doc.executions:
            story.append(Paragraph(f"<b>Q:</b> {ex.query}", normal_style))
            if ex.finding:
                story.append(Paragraph(ex.finding.body.replace('\n', '<br />'), normal_style))
                # Citations
                if ex.finding.evidence_links:
                    refs = [f"[Ref {str(e.id)[:8]}]" for e in ex.finding.evidence_links]
                    story.append(Paragraph(f"<i>Supporting Evidence: {', '.join(refs)}</i>", normal_style))
            else:
                story.append(Paragraph(f"<i>No finding generated (Status: {ex.status})</i>", normal_style))
                
            if ex.failed_tools:
                story.append(Paragraph("<b>Failed Analysis:</b>", normal_style))
                for ft in ex.failed_tools:
                    story.append(Paragraph(f"<font color='red'>• {ft}</font>", normal_style))

            story.append(Spacer(1, 0.2 * inch))
            
        # Analytical Results (Charts/Tables)
        story.append(Paragraph("Analytical Results", h2_style))
        for ev in doc.all_evidence:
            ref_label = f"[Ref {str(ev.id)[:8]}] - {ev.evidence_type}"
            story.append(Paragraph(f"<b>{ref_label}</b>", styles['Heading3']))
            if ev.source_name:
                story.append(Paragraph(f"Source: {ev.source_name}", normal_style))
                
            if ev.evidence_type == 'SQL_RESULT' and ev.location_json:
                data = ev.location_json
                if isinstance(data, list) and len(data) > 0:
                    headers = list(data[0].keys())
                    table_data = [headers]
                    for row in data[:10]: # bound rows
                        table_data.append([str(row.get(h, '')) for h in headers])
                    
                    t = Table(table_data)
                    t.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B3D2E')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f7f4ed')),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    story.append(t)
                    if len(data) > 10:
                        story.append(Paragraph(f"<i>Showing 10 of {len(data)} rows.</i>", normal_style))
                        
            elif ev.evidence_type == 'FORECAST_RESULT':
                img_data = ChartRenderer.render_forecast(ev.location_json if isinstance(ev.location_json, list) else ev.location_json.get('data', []))
                story.append(Image(io.BytesIO(img_data), width=6*inch, height=3*inch))
                
            elif ev.evidence_type == 'ANOMALY_RESULT':
                img_data = ChartRenderer.render_anomaly(ev.location_json if isinstance(ev.location_json, list) else ev.location_json.get('data', []))
                story.append(Image(io.BytesIO(img_data), width=6*inch, height=3*inch))
                
            elif ev.evidence_type == 'SENTIMENT_RESULT':
                img_data = ChartRenderer.render_sentiment(ev.location_json)
                story.append(Image(io.BytesIO(img_data), width=4*inch, height=3*inch))
                
            elif ev.evidence_type == 'DOCUMENT_EXCERPT':
                story.append(Paragraph(f'"{ev.content_excerpt}"', normal_style))
                
            story.append(Spacer(1, 0.2 * inch))

        # Limitations
        story.append(Paragraph("Limitations", h2_style))
        story.append(Paragraph("This report was generated algorithmically. Content limits may apply.", normal_style))
        
        # Evidence Appendix
        story.append(Paragraph("Evidence Appendix", h2_style))
        for ev in doc.all_evidence:
            story.append(Paragraph(f"[Ref {str(ev.id)[:8]}] - Full ID: {ev.id}", normal_style))
            
        # Source Appendix
        story.append(Paragraph("Source Appendix", h2_style))
        for s in doc.sources:
            story.append(Paragraph(f"- {s['name']} ({s['type']})", normal_style))
            
        pdf.build(story)
        buf.seek(0)
        return buf.read()
