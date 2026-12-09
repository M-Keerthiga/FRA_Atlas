from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.security import get_optional_user, record_audit_log
from app.db import get_db
from app.models import User
from app.services.report_service import (
    build_report_dataset,
    export_csv_bytes,
    export_excel_bytes,
    export_pdf_bytes,
)

router = APIRouter(tags=["reports"])

REPORT_CATALOG = [
    {"id": "state_mpr", "title": "National & State MPR Progress Report (MoTA 31.07.2025)", "formats": ["pdf", "xlsx", "csv"]},
    {"id": "district", "title": "District FRA Fact Sheet & Spatial Potential Report", "formats": ["pdf", "xlsx", "csv"]},
    {"id": "claims", "title": "Digitized & Officer Claims Register", "formats": ["pdf", "xlsx", "csv"]},
    {"id": "prioritization", "title": "Explainable Claims Prioritization Queue", "formats": ["pdf", "xlsx", "csv"]},
    {"id": "schemes", "title": "Welfare Scheme Convergence & Eligibility Report", "formats": ["pdf", "xlsx", "csv"]},
    {"id": "digitization", "title": "Multilingual OCR & Document Verification Audit", "formats": ["pdf", "xlsx", "csv"]},
    {"id": "village", "title": "Village Demographics & Forest Resource Summary", "formats": ["pdf", "xlsx", "csv"]},
]


def _render_report(
    db: Session,
    report_type: str,
    fmt: str,
    state_id: int | None,
    district_id: int | None,
    village_id: int | None,
    user: User | None,
    request: Request,
) -> Response:
    fmt_clean = fmt.lower().strip()
    if fmt_clean not in ("pdf", "xlsx", "csv"):
        raise HTTPException(status_code=400, detail="Unsupported format. Choose pdf, xlsx, or csv.")

    title, headers, rows, meta = build_report_dataset(
        db,
        report_type=report_type,
        state_id=state_id,
        district_id=district_id,
        village_id=village_id,
    )

    if fmt_clean == "csv":
        content = export_csv_bytes(headers, rows)
        media_type = "text/csv; charset=utf-8"
        ext = "csv"
    elif fmt_clean == "xlsx":
        content = export_excel_bytes(title, headers, rows, meta)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ext = "xlsx"
    else:
        content = export_pdf_bytes(title, headers, rows, meta)
        media_type = "application/pdf"
        ext = "pdf"

    if user:
        record_audit_log(
            db,
            user=user,
            action="export_report",
            entity_type="report",
            entity_id=report_type,
            details={"format": ext, "rows": len(rows), "state_id": state_id, "district_id": district_id},
            request=request,
        )
        db.commit()

    filename = f"fra_atlas_{report_type}.{ext}"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/reports/types")
def list_report_types() -> dict[str, Any]:
    return {"items": REPORT_CATALOG}


@router.get("/api/reports/download")
def download_report(
    request: Request,
    report_type: str = Query(default="state_mpr"),
    format: str = Query(default="pdf"),
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> Response:
    return _render_report(db, report_type, format, state_id, district_id, village_id, current_user, request)


@router.post("/api/reports/generate")
def generate_report_post(
    request: Request,
    report_type: str = Query(default="state_mpr"),
    format: str = Query(default="pdf"),
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> Response:
    return _render_report(db, report_type, format, state_id, district_id, village_id, current_user, request)
