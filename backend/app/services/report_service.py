from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models import (
    District,
    DistrictFactSheet,
    DocumentRecord,
    FraClaim,
    MprStateReport,
    SchemeRecommendation,
    State,
    Village,
)


def build_report_dataset(
    db: Session,
    report_type: str,
    state_id: int | None = None,
    district_id: int | None = None,
    village_id: int | None = None,
) -> tuple[str, list[str], list[list[Any]], dict[str, Any]]:
    """Collect verified database records for official downloadable PDF, Excel, and CSV reports."""
    meta: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "report_type": report_type,
        "source_note": "Generated directly from FRA Atlas PostgreSQL/PostGIS verified tables.",
    }

    if report_type in ("state_mpr", "mpr"):
        title = "FRA Implementation State Progress Report (MoTA MPR as on 31.07.2025)"
        headers = [
            "S.No", "State/UT", "IFR Received", "CR Received", "Total Received",
            "Titles IFR", "Titles CR", "Total Titles", "Forest Land (Ha)",
            "Rejected", "Disposed %", "Titles %", "LWE"
        ]
        rows_q = db.query(MprStateReport).order_by(MprStateReport.is_total_row.asc(), MprStateReport.serial_no.asc()).all()
        rows = []
        for r in rows_q:
            if state_id and r.state_id != state_id and not r.is_total_row:
                continue
            rows.append([
                r.serial_no or "",
                r.state_name_reported,
                r.ifr_claims_received if r.ifr_claims_received is not None else "NA",
                r.cr_claims_received if r.cr_claims_received is not None else "NA",
                r.total_claims_received if r.total_claims_received is not None else "NA",
                r.ifr_titles_distributed if r.ifr_titles_distributed is not None else "NA",
                r.cr_titles_distributed if r.cr_titles_distributed is not None else "NA",
                r.total_titles_distributed if r.total_titles_distributed is not None else "NA",
                float(r.total_land_ha) if r.total_land_ha is not None else "NA",
                r.total_rejected if r.total_rejected is not None else "NA",
                f"{float(r.pct_disposed):.2f}%" if r.pct_disposed is not None else "NA",
                f"{float(r.pct_titles_distributed):.2f}%" if r.pct_titles_distributed is not None else "NA",
                "Yes" if r.is_lwe_state else "No",
            ])
        return title, headers, rows, meta

    if report_type == "district":
        title = "District FRA Fact Sheet & Spatial Summary Report"
        headers = [
            "State", "District", "Blocks", "GPs", "Total Villages", "Inhabited",
            "FRA Potential Villages", "Forest Area (sq.km)", "Potential FRA (sq.km)",
            "Potential IFR (sq.km)", "Potential CFR (sq.km)"
        ]
        q = (
            db.query(DistrictFactSheet, District, State)
            .join(District, District.id == DistrictFactSheet.district_id)
            .join(State, State.id == DistrictFactSheet.state_id)
        )
        if state_id:
            q = q.filter(District.state_id == state_id)
        if district_id:
            q = q.filter(District.id == district_id)
        rows = [
            [
                st.name, dist.name, fs.blocks_count, fs.gps_count, fs.total_villages,
                fs.inhabited_villages, fs.fra_potential_villages,
                float(fs.total_forest_area_sqkm or 0), float(fs.potential_fra_area_sqkm or 0),
                float(fs.potential_ifr_sqkm or 0), float(fs.potential_cfr_sqkm or 0),
            ]
            for fs, dist, st in q.all()
        ]
        return title, headers, rows, meta

    if report_type in ("claims", "prioritization"):
        title = "FRA Individual & Community Claims Prioritization Report" if report_type == "prioritization" else "FRA Digitized & Officer Claims Register"
        headers = [
            "Claim No", "Type", "Applicant", "Category", "State", "District",
            "Status", "Stage", "Area (Ha)", "Priority Score", "Tier", "Origin"
        ]
        q = db.query(FraClaim, State, District).join(State, State.id == FraClaim.state_id).join(District, District.id == FraClaim.district_id)
        if state_id:
            q = q.filter(FraClaim.state_id == state_id)
        if district_id:
            q = q.filter(FraClaim.district_id == district_id)
        if village_id:
            q = q.filter(FraClaim.village_id == village_id)
        if report_type == "prioritization":
            q = q.order_by(FraClaim.priority_score.desc().nullslast(), FraClaim.id.desc())
        else:
            q = q.order_by(FraClaim.id.desc())
        rows = [
            [
                c.claim_number, c.claim_type, c.applicant_name, c.claimant_category or "NA",
                st.name, dist.name, c.claim_status, c.processing_stage,
                float(c.land_area_claimed_ha) if c.land_area_claimed_ha is not None else "NA",
                c.priority_score if c.priority_score is not None else "NA",
                c.priority_category or "NA", c.data_origin,
            ]
            for c, st, dist in q.all()
        ]
        return title, headers, rows, meta

    if report_type == "schemes":
        title = "Government Scheme Convergence & Eligibility Recommendations"
        headers = ["Claim ID", "Scheme Code", "Status", "Match Score", "Priority", "Reason", "Next Step"]
        rows = []
        recs = db.query(SchemeRecommendation).order_by(SchemeRecommendation.id.desc()).limit(500).all()
        for r in recs:
            rows.append([
                r.claim_id or f"Village #{r.village_id}",
                r.scheme.scheme_code if r.scheme else r.scheme_id,
                r.eligibility_status,
                r.match_score or "NA",
                r.priority,
                r.reason,
                r.next_step or "",
            ])
        return title, headers, rows, meta

    if report_type == "digitization":
        title = "Multilingual OCR & Digitization Audit Summary"
        headers = ["Doc ID", "Filename", "Type", "Language", "OCR Status", "Confidence %", "Verification", "Claim ID"]
        docs = db.query(DocumentRecord).order_by(DocumentRecord.id.desc()).limit(500).all()
        rows = [
            [
                d.id, d.original_filename, d.file_type, d.detected_language or "NA",
                d.ocr_status, d.extraction_confidence if d.extraction_confidence is not None else "NA",
                d.verification_status, d.claim_id or "Unlinked",
            ]
            for d in docs
        ]
        return title, headers, rows, meta

    # Village / GIS fallback
    title = "Village FRA & Land Resource Summary Report"
    headers = ["Village ID", "Village", "Population", "ST Population", "Households", "Forest (Ha)", "Agri (Ha)", "Water (Ha)"]
    q = db.query(Village)
    if village_id:
        q = q.filter(Village.id == village_id)
    rows = [
        [
            v.id, v.name, v.population or "NA", v.st_population or "NA", v.households or "NA",
            float(v.forest_area_ha) if v.forest_area_ha is not None else "NA",
            float(v.agricultural_land_ha) if v.agricultural_land_ha is not None else "NA",
            float(v.water_body_area_ha) if v.water_body_area_ha is not None else "NA",
        ]
        for v in q.limit(500).all()
    ]
    return title, headers, rows, meta


def export_csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def export_excel_bytes(title: str, headers: list[str], rows: list[list[Any]], meta: dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "FRA Atlas Report"
    ws.append([title])
    ws.append([f"Generated: {meta.get('generated_at')} | {meta.get('source_note')}"])
    ws.append([])
    ws.append(headers)
    header_fill = PatternFill(start_color="003845", end_color="003845", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[4]:
        cell.fill = header_fill
        cell.font = header_font
    for row in rows:
        ws.append(row)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_pdf_bytes(title: str, headers: list[str], rows: list[list[Any]], meta: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=28, bottomMargin=24)
    styles = getSampleStyleSheet()
    elements: list[Any] = [
        Paragraph(f"<b>{title}</b>", styles["Heading2"]),
        Paragraph(f"Generated: {meta.get('generated_at')} &nbsp;|&nbsp; {meta.get('source_note')}", styles["Normal"]),
        Spacer(1, 12),
    ]

    table_data = [headers] + [[str(c)[:38] if c is not None else "" for c in r] for r in rows]
    if len(table_data) == 1:
        table_data.append(["No records matched the selected filter." if i == 0 else "" for i in range(len(headers))])

    tbl = Table(table_data, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#003845")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#94A3B8")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(tbl)
    doc.build(elements)
    return buf.getvalue()
