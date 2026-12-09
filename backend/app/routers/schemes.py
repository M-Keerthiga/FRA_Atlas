from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import District, FraClaim, GovernmentScheme, Village
from app.services.scheme_engine import match_schemes_for_claim, match_schemes_for_village

router = APIRouter(tags=["schemes"])


@router.get("/api/schemes")
def list_schemes(db: Session = Depends(get_db)) -> dict[str, Any]:
    schemes = db.query(GovernmentScheme).filter(GovernmentScheme.is_active.is_(True)).order_by(GovernmentScheme.id.asc()).all()
    return {
        "items": [
            {
                "id": s.id,
                "scheme_code": s.scheme_code,
                "name": s.name,
                "ministry": s.ministry,
                "department": s.department,
                "description": s.description,
                "beneficiary_category": s.beneficiary_category,
                "applicable_geography": s.applicable_geography,
                "required_documents": s.required_documents_json or [],
                "benefits": s.benefits,
                "application_procedure": s.application_procedure,
                "official_reference": s.official_reference,
            }
            for s in schemes
        ],
        "count": len(schemes),
    }


@router.get("/api/schemes/eligibility")
def schemes_eligibility(
    claim_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if claim_id is not None:
        claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
        if not claim:
            raise HTTPException(status_code=404, detail="Claim not found.")
        recs = match_schemes_for_claim(db, claim, persist=False)
        return {"context": f"Claim {claim.claim_number}", "items": recs, "count": len(recs)}

    if village_id is not None:
        village = db.query(Village).filter(Village.id == village_id).first()
        if not village:
            raise HTTPException(status_code=404, detail="Village not found.")
        recs = match_schemes_for_village(db, village)
        return {"context": f"Village {village.name}", "items": recs, "count": len(recs)}

    dist_name = None
    if district_id is not None:
        d = db.query(District).filter(District.id == district_id).first()
        dist_name = d.name if d else None
    recs = match_schemes_for_village(db, None, district_name=dist_name)
    return {
        "context": dist_name or "National Convergence Schemes",
        "items": recs,
        "count": len(recs),
    }
