from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import uuid, os, logging, re
from datetime import datetime

from database.connection import get_db, SessionLocal
from database.models import User, UploadedFile, Report, ForecastResult, SentimentResult, AnomalyResult
from auth.auth_handler import get_current_user
from reporting.storage import get_report_storage
import asyncio

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import tempfile

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["Reports"])

class PDFRequest(BaseModel):
    title: str
    file_id: Optional[str] = None
    agent_summary: Optional[str] = None
    include_sections: List[str] = ["summary", "analytics", "recommendations"]

class PPTRequest(BaseModel):
    title: str
    file_id: Optional[str] = None
    agent_summary: Optional[str] = None

def _generate_pdf_worker(path, title, user_id, file_id, agent_summary):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        file_record = None
        if file_id:
            file_record = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
        _make_pdf(path, title, user, file_record, agent_summary, db)
    finally:
        db.close()

def _generate_pptx_worker(path, title, user_id, file_id, agent_summary):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        file_record = None
        if file_id:
            file_record = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
        _make_pptx(path, title, user, file_record, agent_summary, db)
    finally:
        db.close()

def _safe_filename(title: str, ext: str) -> str:
    cleaned = re.sub(r'[^A-Za-z0-9._ -]+', '_', title or "report").strip() or "report"
    return f"{cleaned}.{ext}"


def _render_report_bytes(worker_fn, ext: str, title: str, user_id, file_id, agent_summary: Optional[str]) -> bytes:
    tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        worker_fn(tmp_path, title, user_id, file_id, agent_summary)
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@router.post("/pdf")
async def gen_pdf(req: PDFRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    file_uuid = None
    if req.file_id:
        try:
            file_uuid = uuid.UUID(req.file_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid file ID format")
        file_record = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
        if not file_record:
            raise HTTPException(status_code=404, detail="File not found")

    report_id = uuid.uuid4()
    try:
        file_bytes = await asyncio.to_thread(
            _render_report_bytes, _generate_pdf_worker, "pdf", req.title, current_user.id, file_uuid, req.agent_summary
        )
        stored_path = await asyncio.to_thread(
            get_report_storage().save, str(report_id), file_bytes, "pdf", str(current_user.id)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF failed: {e}")

    r = Report(
        id=report_id,
        user_id=current_user.id,
        title=req.title,
        report_type="pdf",
        status="COMPLETED",
        file_path=stored_path,
        file_size=len(file_bytes),
    )
    db.add(r)
    db.commit()
    return Response(
        content=file_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{_safe_filename(req.title, "pdf")}"'},
    )

@router.post("/pptx")
async def gen_pptx(req: PPTRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    file_uuid = None
    if req.file_id:
        try:
            file_uuid = uuid.UUID(req.file_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid file ID format")
        file_record = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
        if not file_record:
            raise HTTPException(status_code=404, detail="File not found")

    report_id = uuid.uuid4()
    media_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    try:
        file_bytes = await asyncio.to_thread(
            _render_report_bytes, _generate_pptx_worker, "pptx", req.title, current_user.id, file_uuid, req.agent_summary
        )
        stored_path = await asyncio.to_thread(
            get_report_storage().save, str(report_id), file_bytes, "pptx", str(current_user.id)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PPTX failed: {e}")

    r = Report(
        id=report_id,
        user_id=current_user.id,
        title=req.title,
        report_type="pptx",
        status="COMPLETED",
        file_path=stored_path,
        file_size=len(file_bytes),
    )
    db.add(r)
    db.commit()
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{_safe_filename(req.title, "pptx")}"'},
    )

@router.get("/history")
def history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(Report).filter(Report.user_id == current_user.id).order_by(Report.created_at.desc()).limit(50).all()
    return [{"id": str(r.id), "title": r.title, "report_type": r.report_type, "created_at": r.created_at.isoformat()} for r in rows]

@router.get("/download/{report_id}")
def download(report_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        report_uuid = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid report ID format")
    r = db.query(Report).filter(Report.id == report_uuid, Report.user_id == current_user.id).first()
    if not r or not r.file_path:
        raise HTTPException(status_code=404, detail="Report not found")
    try:
        file_bytes = get_report_storage().load(r.file_path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report not found")
    mt = "application/pdf" if r.report_type == "pdf" else "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    return Response(
        content=file_bytes,
        media_type=mt,
        headers={"Content-Disposition": f'attachment; filename="{_safe_filename(r.title, r.report_type)}"'},
    )

def _make_pdf(path, title, user, file_record, agent_summary, session):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Image
    from reportlab.lib.enums import TA_CENTER
    import pandas as pd
    import numpy as np

    forecast = None
    sentiment = None
    anomaly = None
    tmp_fore_name = None
    tmp_sent_name = None
    tmp_trend_name = None
    tmp_cat_name = None

    if file_record:
        forecast = session.query(ForecastResult).filter(ForecastResult.file_id == file_record.id).order_by(ForecastResult.created_at.desc()).first()
        sentiment = session.query(SentimentResult).filter(SentimentResult.file_id == file_record.id).order_by(SentimentResult.created_at.desc()).first()
        anomaly = session.query(AnomalyResult).filter(AnomalyResult.file_id == file_record.id).order_by(AnomalyResult.created_at.desc()).first()

    doc = SimpleDocTemplate(path, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("InsightForge AI", ParagraphStyle("B", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#0B3D2E"), alignment=TA_CENTER)))
    story.append(Spacer(1, 6))
    story.append(Paragraph(title, ParagraphStyle("T", parent=styles["Title"], fontSize=22, textColor=colors.HexColor("#1F1F1F"), alignment=TA_CENTER)))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')} | For: {user.name}",
                 ParagraphStyle("L", parent=styles["Normal"], fontSize=9, textColor=colors.grey)))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#0B3D2E"), spaceAfter=12))

    story.append(Paragraph("Executive Summary", ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0B3D2E"))))
    story.append(Spacer(1, 6))
    if agent_summary:
        for line in agent_summary.split("\n"):
            if line.strip():
                story.append(Paragraph(line.strip(), styles["Normal"]))
    else:
        story.append(Paragraph("This report was generated by InsightForge AI multi-agent business intelligence platform.", styles["Normal"]))

    if file_record:
        story.append(Spacer(1, 12))
        story.append(Paragraph("Data Overview", ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0B3D2E"))))
        story.append(Spacer(1, 6))
        meta = file_record.preprocessing_metadata or {}
        overview_data = [["Metric","Value"],
                        ["File", file_record.original_name],
                        ["Records", str(file_record.row_count or "N/A")],
                        ["Columns", str(file_record.column_count or "N/A")],
                        ["Quality Score", f"{file_record.data_quality_score or 0}%"],
                        ["Missing Fixed", str(meta.get("missing_values_fixed", 0))]]
        t = Table(overview_data, colWidths=[2.5*inch, 4*inch])
        t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0B3D2E")),
            ("TEXTCOLOR",(0,0),(-1,0),colors.HexColor("#F7F4ED")),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
            ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#E6D5B8")),
            ("PADDING",(0,0),(-1,-1),8),
        ]))
        story.append(t)

        # Dynamic Descriptive Analytics & KPI Calculation
        df = None
        try:
            from utils.dataframe_loader import load_df
            df = load_df(file_record.file_path, file_record.file_type)
        except Exception as df_err:
            logger.error(f"Failed to load dataframe for report: {df_err}", exc_info=True)

        if df is not None:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            kpis = []
            kpis.append(("Total Records", f"{len(df):,}"))
            for col in numeric_cols[:3]:
                col_sum = df[col].sum()
                col_mean = df[col].mean()
                label = col.replace("_", " ").title()
                kpis.append((f"Total {label}", f"{col_sum:,.2f} (Avg: {col_mean:,.2f})"))
            
            kpi_data = [["Key Metric", "Calculated Value"]]
            for k, v in kpis:
                kpi_data.append([k, v])
            t_kpi = Table(kpi_data, colWidths=[3.25*inch, 3.25*inch])
            t_kpi.setStyle(TableStyle([
                ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0B3D2E")),
                ("TEXTCOLOR",(0,0),(-1,0),colors.HexColor("#F7F4ED")),
                ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#E6D5B8")),
                ("PADDING",(0,0),(-1,-1),6),
            ]))

            story.append(Spacer(1, 15))
            story.append(Paragraph("Descriptive Analytics", ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0B3D2E"))))
            story.append(Spacer(1, 6))
            story.append(Paragraph("Key metrics calculated across the dataset's numerical fields:", styles["Normal"]))
            story.append(Spacer(1, 8))
            story.append(t_kpi)

            # Trend chart over time
            date_cols = []
            for col in df.columns:
                if any(k in col.lower() for k in ["date", "time", "month", "year"]):
                    try:
                        pd.to_datetime(df[col].dropna().head(5))
                        date_cols.append(col)
                    except Exception:
                        pass

            if date_cols and numeric_cols:
                try:
                    dc = date_cols[0]
                    vc = numeric_cols[0]
                    trend_df = df[[dc, vc]].copy()
                    trend_df[dc] = pd.to_datetime(trend_df[dc])
                    trend_df = trend_df.dropna()
                    grouped = trend_df.groupby(trend_df[dc].dt.to_period("M"))[vc].sum().reset_index()
                    grouped[dc] = grouped[dc].dt.to_timestamp()

                    fig, ax = plt.subplots(figsize=(6, 2.75))
                    ax.plot(grouped[dc], grouped[vc], color="#0B3D2E", marker='o', linewidth=2)
                    ax.set_title(f"Trend Analysis: {vc} over time", fontsize=10, fontweight="bold", color="#0B3D2E")
                    import matplotlib.dates as mdates
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
                    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
                    plt.xticks(rotation=20, ha='right', fontsize=7)
                    plt.yticks(fontsize=8)
                    plt.tight_layout()

                    tmp_trend = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                    tmp_trend_name = tmp_trend.name
                    tmp_trend.close()
                    plt.savefig(tmp_trend_name, dpi=150)
                    plt.close(fig)

                    story.append(Spacer(1, 12))
                    story.append(Image(tmp_trend_name, width=5.5*inch, height=2.5*inch))
                except Exception as trend_err:
                    logger.error(f"Failed to generate trend chart: {trend_err}", exc_info=True)

            # Categorical breakdown chart
            cat_cols = df.select_dtypes(include=["object"]).columns.tolist()
            cat_cols = [c for c in cat_cols if df[c].nunique() > 1 and df[c].nunique() < 50]
            if cat_cols:
                try:
                    cc = cat_cols[0]
                    counts = df[cc].value_counts().head(8)

                    fig, ax = plt.subplots(figsize=(6, 2.75))
                    colors_list = ['#0B3D2E', '#C75B12', '#E6D5B8', '#1F1F1F', '#84cc16', '#ef4444', '#3b82f6', '#8b5cf6']
                    ax.bar(counts.index.astype(str).tolist(), counts.values.tolist(), color=colors_list[:len(counts)])
                    ax.set_title(f"Category Breakdown by {cc}", fontsize=10, fontweight="bold", color="#0B3D2E")
                    plt.xticks(rotation=20, ha='right', fontsize=7)
                    plt.yticks(fontsize=8)
                    plt.tight_layout()

                    tmp_cat = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                    tmp_cat_name = tmp_cat.name
                    tmp_cat.close()
                    plt.savefig(tmp_cat_name, dpi=150)
                    plt.close(fig)

                    story.append(Spacer(1, 12))
                    story.append(Image(tmp_cat_name, width=5.5*inch, height=2.5*inch))
                except Exception as cat_err:
                    logger.error(f"Failed to generate category breakdown chart: {cat_err}", exc_info=True)

        # Anomaly Detection results
        if anomaly:
            story.append(Spacer(1, 15))
            story.append(Paragraph("Anomaly Detection Summary", ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0B3D2E"))))
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"Model used: Isolation Forest | Contamination Level: {int(anomaly.contamination*100)}%", styles["Normal"]))
            story.append(Spacer(1, 8))

            anom_data = [["Metric", "Value"],
                         ["Total Records", f"{anomaly.total_records:,}"],
                         ["Anomalous Records", f"{anomaly.anomaly_count:,} ({anomaly.anomaly_pct:.2f}%)"],
                         ["Target Features", ", ".join(anomaly.feature_columns or [])]]
            t_anom = Table(anom_data, colWidths=[2.5*inch, 4*inch])
            t_anom.setStyle(TableStyle([
                ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#C75B12")),
                ("TEXTCOLOR",(0,0),(-1,0),colors.HexColor("#F7F4ED")),
                ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#E6D5B8")),
                ("PADDING",(0,0),(-1,-1),6),
            ]))
            story.append(t_anom)

        # 1. Forecasting Chart
        if forecast and forecast.forecast_data:
            try:
                hist_x = pd.to_datetime([d["ds"] for d in forecast.forecast_data["historical"][-20:]])
                hist_y = [d["y"] for d in forecast.forecast_data["historical"][-20:]]
                fore_x = pd.to_datetime([d["ds"] for d in forecast.forecast_data["forecast"][:15]])
                fore_y = [d["yhat"] for d in forecast.forecast_data["forecast"][:15]]

                fig, ax = plt.subplots(figsize=(6, 2.75))
                ax.plot(hist_x, hist_y, label="Historical", color="#0B3D2E", linewidth=2)
                ax.plot(fore_x, fore_y, label="Forecast", color="#C75B12", linestyle="--", linewidth=2)

                if forecast.forecast_data["forecast"] and "yhat_lower" in forecast.forecast_data["forecast"][0]:
                    fore_y_low = [d["yhat_lower"] for d in forecast.forecast_data["forecast"][:15]]
                    fore_y_upp = [d["yhat_upper"] for d in forecast.forecast_data["forecast"][:15]]
                    ax.fill_between(fore_x, fore_y_low, fore_y_upp, color="#C75B12", alpha=0.15, label="Bounds")

                ax.legend(loc="upper left", fontsize=8)
                ax.set_title(f"Forecast for {forecast.target_column}", fontsize=10, fontweight="bold", color="#0B3D2E")
                import matplotlib.dates as mdates
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
                ax.xaxis.set_major_locator(mdates.AutoDateLocator())
                plt.xticks(rotation=30, ha='right', fontsize=7)
                plt.yticks(fontsize=8)
                plt.tight_layout()

                tmp_fore = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                tmp_fore_name = tmp_fore.name
                tmp_fore.close()
                plt.savefig(tmp_fore_name, dpi=150)
                plt.close(fig)

                story.append(Spacer(1, 15))
                story.append(Paragraph("Revenue Forecasting Results", ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0B3D2E"))))
                story.append(Spacer(1, 6))
                story.append(Paragraph(f"Model: {forecast.model_used.upper()} | Date Column: {forecast.date_column} | Target Column: {forecast.target_column}", styles["Normal"]))
                story.append(Spacer(1, 8))
                story.append(Image(tmp_fore_name, width=5.5*inch, height=2.5*inch))
            except Exception as e:
                logger.error(f"Failed to make forecast chart: {e}", exc_info=True)

        # 2. Sentiment Chart
        if sentiment:
            try:
                fig, ax = plt.subplots(figsize=(5, 2.5))
                labels = ['Positive', 'Neutral', 'Negative']
                sizes = [sentiment.positive_pct or 0, sentiment.neutral_pct or 0, sentiment.negative_pct or 0]
                colors_pie = ['#0B3D2E', '#E6D5B8', '#C75B12']
                ax.pie(sizes, labels=labels, colors=colors_pie, autopct='%1.1f%%', startangle=90, textprops={'fontsize': 8})
                ax.axis('equal')
                ax.set_title(f"Sentiment Analysis on {sentiment.text_column}", fontsize=10, fontweight="bold", color="#0B3D2E")
                plt.tight_layout()

                tmp_sent = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                tmp_sent_name = tmp_sent.name
                tmp_sent.close()
                plt.savefig(tmp_sent_name, dpi=150)
                plt.close(fig)

                story.append(Spacer(1, 15))
                story.append(Paragraph("Sentiment Analysis Results", ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0B3D2E"))))
                story.append(Spacer(1, 6))
                story.append(Paragraph(f"Model used: {sentiment.model_used or 'DistilBERT'} | Text Column: {sentiment.text_column} | Total Reviews: {sentiment.total_reviews}", styles["Normal"]))
                story.append(Spacer(1, 8))
                story.append(Image(tmp_sent_name, width=5.0*inch, height=2.5*inch))
            except Exception as e:
                logger.error(f"Failed to make sentiment chart: {e}", exc_info=True)

    try:
        doc.build(story)
    finally:
        if tmp_fore_name and os.path.exists(tmp_fore_name):
            os.remove(tmp_fore_name)
        if tmp_sent_name and os.path.exists(tmp_sent_name):
            os.remove(tmp_sent_name)
        if tmp_trend_name and os.path.exists(tmp_trend_name):
            os.remove(tmp_trend_name)
        if tmp_cat_name and os.path.exists(tmp_cat_name):
            os.remove(tmp_cat_name)

def _make_pptx(path, title, user, file_record, agent_summary, session):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    import pandas as pd
    import numpy as np

    forecast = None
    sentiment = None
    anomaly = None
    tmp_fore_name = None
    tmp_sent_name = None
    tmp_trend_name = None
    tmp_cat_name = None

    if file_record:
        forecast = session.query(ForecastResult).filter(ForecastResult.file_id == file_record.id).order_by(ForecastResult.created_at.desc()).first()
        sentiment = session.query(SentimentResult).filter(SentimentResult.file_id == file_record.id).order_by(SentimentResult.created_at.desc()).first()
        anomaly = session.query(AnomalyResult).filter(AnomalyResult.file_id == file_record.id).order_by(AnomalyResult.created_at.desc()).first()

    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)
    DARK = RGBColor(11, 61, 46)
    WHITE = RGBColor(255, 255, 255)
    ACCENT = RGBColor(199, 91, 18)

    def add_slide():
        return prs.slides.add_slide(prs.slide_layouts[6])

    def text_box(slide, text, left, top, width, height, size=18, bold=False, color=DARK):
        tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color

    # Slide 1: Cover
    s1 = add_slide()
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = DARK
    text_box(s1, "InsightForge AI", 0.5, 0.5, 12, 0.8, size=12, color=WHITE)
    text_box(s1, title, 0.5, 1.8, 12, 2, size=32, bold=True, color=WHITE)
    text_box(s1, f"{user.name} • {datetime.now().strftime('%B %d, %Y')}", 0.5, 4, 12, 1, size=14, color=RGBColor(230,213,184))

    # Slide 2: AI Insights
    s2 = add_slide()
    s2.background.fill.solid()
    s2.background.fill.fore_color.rgb = RGBColor(247, 244, 237)
    text_box(s2, "AI Insights & Summary", 0.5, 0.3, 12, 0.8, size=26, bold=True, color=DARK)
    content = agent_summary[:800] if agent_summary else "Run Multi-Agent Analysis to populate AI insights."
    text_box(s2, content, 0.5, 1.4, 12, 5.5, size=13, color=RGBColor(31, 31, 31))

    # Load dataframe for pptx charts
    df = None
    if file_record:
        try:
            from utils.dataframe_loader import load_df
            df = load_df(file_record.file_path, file_record.file_type)
        except Exception as e:
            logger.error(f"Failed to load df for PPTX: {e}", exc_info=True)

    if df is not None:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        date_cols = []
        for col in df.columns:
            if any(k in col.lower() for k in ["date", "time", "month", "year"]):
                try:
                    pd.to_datetime(df[col].dropna().head(5))
                    date_cols.append(col)
                except Exception:
                    pass

        # Trend Chart
        if date_cols and numeric_cols:
            try:
                dc = date_cols[0]
                vc = numeric_cols[0]
                trend_df = df[[dc, vc]].copy()
                trend_df[dc] = pd.to_datetime(trend_df[dc])
                trend_df = trend_df.dropna()
                grouped = trend_df.groupby(trend_df[dc].dt.to_period("M"))[vc].sum().reset_index()
                grouped[dc] = grouped[dc].dt.to_timestamp()

                fig, ax = plt.subplots(figsize=(6.5, 4))
                ax.plot(grouped[dc], grouped[vc], color="#0B3D2E", marker='o', linewidth=2.5)
                ax.set_title(f"{vc} Trend Over Time", fontsize=11, fontweight="bold", color="#0B3D2E")
                import matplotlib.dates as mdates
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
                ax.xaxis.set_major_locator(mdates.AutoDateLocator())
                plt.xticks(rotation=20, ha='right', fontsize=8)
                plt.yticks(fontsize=9)
                plt.tight_layout()

                tmp_trend = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                tmp_trend_name = tmp_trend.name
                tmp_trend.close()
                plt.savefig(tmp_trend_name, dpi=150)
                plt.close(fig)
            except Exception as e:
                logger.error(f"Failed to generate PPTX trend: {e}", exc_info=True)

        # Category Chart
        cat_cols = df.select_dtypes(include=["object"]).columns.tolist()
        cat_cols = [c for c in cat_cols if df[c].nunique() > 1 and df[c].nunique() < 50]
        if cat_cols:
            try:
                cc = cat_cols[0]
                counts = df[cc].value_counts().head(8)

                fig, ax = plt.subplots(figsize=(6.5, 4))
                colors_list = ['#0B3D2E', '#C75B12', '#E6D5B8', '#1F1F1F', '#84cc16', '#ef4444', '#3b82f6', '#8b5cf6']
                ax.bar(counts.index.astype(str).tolist(), counts.values.tolist(), color=colors_list[:len(counts)])
                ax.set_title(f"Breakdown by {cc}", fontsize=11, fontweight="bold", color="#0B3D2E")
                plt.xticks(rotation=20, ha='right', fontsize=8)
                plt.yticks(fontsize=9)
                plt.tight_layout()

                tmp_cat = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                tmp_cat_name = tmp_cat.name
                tmp_cat.close()
                plt.savefig(tmp_cat_name, dpi=150)
                plt.close(fig)
            except Exception as e:
                logger.error(f"Failed to generate PPTX cat breakdown: {e}", exc_info=True)

        # Add Slide 2.5: Descriptive Analytics Overview
        s_an = add_slide()
        s_an.background.fill.solid()
        s_an.background.fill.fore_color.rgb = RGBColor(247, 244, 237)
        text_box(s_an, "Descriptive Analytics: KPIs & Trends", 0.5, 0.3, 12, 0.8, size=26, bold=True, color=DARK)

        kpi_lines = [f"Total Records: {len(df):,}"]
        for col in numeric_cols[:3]:
            kpi_lines.append(f"Total {col.replace('_',' ').title()}: {df[col].sum():,.2f}")
            kpi_lines.append(f"Average {col.replace('_',' ').title()}: {df[col].mean():,.2f}")
        kpi_text = "\n".join(kpi_lines)
        text_box(s_an, kpi_text, 0.5, 1.5, 5.0, 5.0, size=13, color=RGBColor(31, 31, 31))

        if tmp_trend_name:
            s_an.shapes.add_picture(tmp_trend_name, Inches(6.0), Inches(1.5), width=Inches(6.8), height=Inches(5.0))

        # Add Slide 2.6: Categorical Distribution
        if tmp_cat_name:
            s_cat = add_slide()
            s_cat.background.fill.solid()
            s_cat.background.fill.fore_color.rgb = RGBColor(247, 244, 237)
            text_box(s_cat, "Data Distributions & Category Breakdown", 0.5, 0.3, 12, 0.8, size=26, bold=True, color=DARK)
            s_cat.shapes.add_picture(tmp_cat_name, Inches(3.0), Inches(1.5), width=Inches(7.33), height=Inches(5.0))

    # Slide: Anomaly Detection
    if anomaly:
        s_am = add_slide()
        s_am.background.fill.solid()
        s_am.background.fill.fore_color.rgb = RGBColor(247, 244, 237)
        text_box(s_am, "Anomaly Detection Summary", 0.5, 0.3, 12, 0.8, size=26, bold=True, color=DARK)

        anom_txt = (
            f"Isolation Forest Anomaly Detection Summary:\n\n"
            f"• Total Records Analyzed: {anomaly.total_records:,}\n"
            f"• Anomalies Detected: {anomaly.anomaly_count:,} ({anomaly.anomaly_pct:.2f}% of data)\n"
            f"• Contamination Level: {int(anomaly.contamination*100)}%\n"
            f"• Target Feature Columns: {', '.join(anomaly.feature_columns or [])}"
        )
        text_box(s_am, anom_txt, 1.0, 2.0, 11, 4.0, size=18, color=RGBColor(31, 31, 31))

    # Slide 3: Forecasting Chart
    if forecast and forecast.forecast_data:
        try:
            hist_x = pd.to_datetime([d["ds"] for d in forecast.forecast_data["historical"][-20:]])
            hist_y = [d["y"] for d in forecast.forecast_data["historical"][-20:]]
            fore_x = pd.to_datetime([d["ds"] for d in forecast.forecast_data["forecast"][:15]])
            fore_y = [d["yhat"] for d in forecast.forecast_data["forecast"][:15]]

            fig, ax = plt.subplots(figsize=(8, 4))
            ax.plot(hist_x, hist_y, label="Historical", color="#0B3D2E", linewidth=2.5)
            ax.plot(fore_x, fore_y, label="Forecast", color="#C75B12", linestyle="--", linewidth=2.5)

            if forecast.forecast_data["forecast"] and "yhat_lower" in forecast.forecast_data["forecast"][0]:
                fore_y_low = [d["yhat_lower"] for d in forecast.forecast_data["forecast"][:15]]
                fore_y_upp = [d["yhat_upper"] for d in forecast.forecast_data["forecast"][:15]]
                ax.fill_between(fore_x, fore_y_low, fore_y_upp, color="#C75B12", alpha=0.15, label="Bounds")

            ax.legend(loc="upper left", fontsize=10)
            ax.set_title(f"Forecast for {forecast.target_column}", fontsize=12, fontweight="bold", color="#0B3D2E")
            import matplotlib.dates as mdates
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
            ax.xaxis.set_major_locator(mdates.AutoDateLocator())
            plt.xticks(rotation=20, ha='right', fontsize=9)
            plt.yticks(fontsize=10)
            plt.tight_layout()

            tmp_fore = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            tmp_fore_name = tmp_fore.name
            tmp_fore.close()
            plt.savefig(tmp_fore_name, dpi=150)
            plt.close(fig)

            s3 = add_slide()
            s3.background.fill.solid()
            s3.background.fill.fore_color.rgb = RGBColor(247, 244, 237)
            text_box(s3, "Revenue Forecasting Results", 0.5, 0.3, 12, 0.8, size=26, bold=True, color=DARK)
            s3.shapes.add_picture(tmp_fore_name, Inches(1.5), Inches(1.5), width=Inches(10.33), height=Inches(5.0))
        except Exception as e:
            logger.error(f"Failed to generate PPTX forecast slide: {e}", exc_info=True)

    # Slide 4: Sentiment Chart
    if sentiment:
        try:
            fig, ax = plt.subplots(figsize=(6, 4))
            labels = ['Positive', 'Neutral', 'Negative']
            sizes = [sentiment.positive_pct or 0, sentiment.neutral_pct or 0, sentiment.negative_pct or 0]
            colors_pie = ['#0B3D2E', '#E6D5B8', '#C75B12']
            ax.pie(sizes, labels=labels, colors=colors_pie, autopct='%1.1f%%', startangle=90, textprops={'fontsize': 10})
            ax.axis('equal')
            ax.set_title(f"Review Sentiment Breakdown", fontsize=12, fontweight="bold", color="#0B3D2E")
            plt.tight_layout()

            tmp_sent = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            tmp_sent_name = tmp_sent.name
            tmp_sent.close()
            plt.savefig(tmp_sent_name, dpi=150)
            plt.close(fig)

            s4 = add_slide()
            s4.background.fill.solid()
            s4.background.fill.fore_color.rgb = RGBColor(247, 244, 237)
            text_box(s4, "Customer Sentiment Analysis", 0.5, 0.3, 12, 0.8, size=26, bold=True, color=DARK)
            s4.shapes.add_picture(tmp_sent_name, Inches(3.0), Inches(1.5), width=Inches(7.33), height=Inches(5.0))
        except Exception as e:
            logger.error(f"Failed to generate PPTX sentiment slide: {e}", exc_info=True)

    try:
        prs.save(path)
    finally:
        if tmp_fore_name and os.path.exists(tmp_fore_name):
            os.remove(tmp_fore_name)
        if tmp_sent_name and os.path.exists(tmp_sent_name):
            os.remove(tmp_sent_name)
        if tmp_trend_name and os.path.exists(tmp_trend_name):
            os.remove(tmp_trend_name)
        if tmp_cat_name and os.path.exists(tmp_cat_name):
            os.remove(tmp_cat_name)
