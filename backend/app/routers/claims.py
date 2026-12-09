from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from geoalchemy2.elements import WKTElement
from sqlalchemy.orm import Session

from app.core.security import (
    DECISION_ROLES,
    WRITE_ROLES,
    apply_claim_geo_filter,
    can_view_sensitive_pii,
    enforce_claim_geo_scope,
    get_optional_user,
    get_user_assigned_block_ids,
    mask_name,
    record_audit_log,
    require_roles,
)
from app.db import get_db
from app.models import (
    AiAssessment,
    Block,
    ClaimStageHistory,
    District,
    FraClaim,
    FraRuleDefinition,
    Notification,
    State,
    User,
    Village,
)
from app.schemas import (
    ClaimCreateRequest,
    ClaimStageTransitionRequest,
    ClaimUpdateRequest,
    FieldVerificationRequest,
    FraRuleCreateRequest,
    PriorityOverrideRequest,
)
from app.services.fra_rules_engine import evaluate_claim_against_rules
from app.services.prioritization_engine import compute_claim_priority
from app.services.realtime import realtime_hub
from app.services.scheme_engine import match_schemes_for_claim

router = APIRouter(tags=["claims"])


def _serialize_claim(claim: FraClaim, show_pii: bool) -> dict[str, Any]:
    return {
        "id": claim.id,
        "claim_number": claim.claim_number,
        "claim_type": claim.claim_type,
        "applicant_name": claim.applicant_name if show_pii else mask_name(claim.applicant_name),
        "spouse_name": (claim.spouse_name if show_pii else mask_name(claim.spouse_name)),
        "father_or_mother_name": (
            claim.father_or_mother_name if show_pii else mask_name(claim.father_or_mother_name)
        ),
        "contact_number": claim.contact_number if show_pii else None,
        "residential_address": claim.residential_address if show_pii else None,
        "gram_sabha_name": claim.gram_sabha_name,
        "household_id": claim.household_id if show_pii else None,
        "claimant_category": claim.claimant_category,
        "tribe_or_community": claim.tribe_or_community,
        "state_id": claim.state_id,
        "state_name": claim.state.name if claim.state else None,
        "district_id": claim.district_id,
        "district_name": claim.district.name if claim.district else None,
        "block_id": claim.block_id,
        "block_name": claim.block.name if claim.block else None,
        "gram_panchayat_id": claim.gram_panchayat_id,
        "village_id": claim.village_id,
        "village_name": claim.village.name if claim.village else None,
        "application_date": claim.application_date.isoformat() if claim.application_date else None,
        "occupied_before_cutoff": claim.occupied_before_cutoff,
        "otfd_three_generations_verified": claim.otfd_three_generations_verified,
        "claim_status": claim.claim_status,
        "processing_stage": claim.processing_stage,
        "land_area_claimed_ha": float(claim.land_area_claimed_ha) if claim.land_area_claimed_ha is not None else None,
        "area_unit": claim.area_unit or "ha",
        "area_habitation_ha": float(claim.area_habitation_ha) if claim.area_habitation_ha is not None else None,
        "area_cultivation_ha": float(claim.area_cultivation_ha) if claim.area_cultivation_ha is not None else None,
        "survey_number": claim.survey_number,
        "compartment_number": claim.compartment_number,
        "claim_description": claim.claim_description,
        "location_description": claim.location_description,
        "latitude": claim.latitude,
        "longitude": claim.longitude,
        "boundary_verified": claim.boundary_verified,
        "verification_status": claim.verification_status,
        "gram_sabha_recommendation": claim.gram_sabha_recommendation,
        "sdlc_recommendation": claim.sdlc_recommendation,
        "dlc_decision": claim.dlc_decision,
        "approval_date": claim.approval_date.isoformat() if claim.approval_date else None,
        "rejection_reason": claim.rejection_reason,
        "returned_reason": claim.returned_reason,
        "missing_documents": claim.missing_documents or [],
        "requested_documents": claim.requested_documents or [],
        "evidence_submitted": claim.evidence_submitted or [],
        "field_verification_notes": claim.field_verification_notes,
        "field_verified_at": claim.field_verified_at.isoformat() if claim.field_verified_at else None,
        "priority_score": claim.priority_score,
        "priority_category": claim.priority_category,
        "priority_factors": claim.priority_factors_json,
        "priority_override_score": claim.priority_override_score,
        "priority_override_reason": claim.priority_override_reason,
        "officer_remarks": claim.officer_remarks,
        "data_origin": claim.data_origin,
        "created_by_user_id": claim.created_by_user_id,
        "pii_masked": not show_pii,
        "created_at": claim.created_at.isoformat() if claim.created_at else None,
        "updated_at": claim.updated_at.isoformat() if claim.updated_at else None,
    }


@router.get("/api/claims")
def list_claims(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    block_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    claim_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    if current_user and current_user.role == "block_officer" and block_id is not None:
        allowed_blocks = get_user_assigned_block_ids(db, current_user)
        if block_id not in allowed_blocks:
            raise HTTPException(status_code=403, detail="Access denied: requested block is not assigned to this officer.")

    q = db.query(FraClaim)
    q = apply_claim_geo_filter(q, FraClaim, current_user, db=db)
    if state_id:
        q = q.filter(FraClaim.state_id == state_id)
    if district_id:
        q = q.filter(FraClaim.district_id == district_id)
    if block_id:
        q = q.filter(FraClaim.block_id == block_id)
    if village_id:
        q = q.filter(FraClaim.village_id == village_id)
    if claim_type:
        q = q.filter(FraClaim.claim_type == claim_type)
    if status:
        q = q.filter(FraClaim.claim_status == status)
    if priority:
        q = q.filter(FraClaim.priority_category == priority)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((FraClaim.claim_number.ilike(like)) | (FraClaim.applicant_name.ilike(like)))

    claims = q.order_by(FraClaim.priority_score.desc().nullslast(), FraClaim.id.desc()).all()
    show_pii = can_view_sensitive_pii(current_user)
    return {
        "items": [_serialize_claim(c, show_pii) for c in claims],
        "count": len(claims),
        "total": len(claims),
        "pii_masked": not show_pii,
    }


@router.post("/api/claims", status_code=201)
def create_claim(
    payload: ClaimCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    state = db.query(State).filter(State.id == payload.state_id).first()
    district = db.query(District).filter(District.id == payload.district_id).first()
    if not state or not district:
        raise HTTPException(status_code=404, detail="Invalid state_id or district_id.")

    if current_user.assigned_state_id and payload.state_id != current_user.assigned_state_id:
        raise HTTPException(status_code=403, detail="Cannot create claim outside assigned state.")
    if current_user.assigned_district_id and payload.district_id != current_user.assigned_district_id:
        raise HTTPException(status_code=403, detail="Cannot create claim outside assigned district.")
    if current_user.role == "block_officer":
        allowed_blocks = get_user_assigned_block_ids(db, current_user)
        if not payload.block_id or payload.block_id not in allowed_blocks:
            raise HTTPException(status_code=403, detail="Cannot create claim outside assigned block(s).")

    lat = payload.latitude
    lon = payload.longitude
    if (lat is None or lon is None) and payload.village_id:
        v = db.query(Village).filter(Village.id == payload.village_id).first()
        if v:
            lat = lat or v.centroid_lat
            lon = lon or v.centroid_lon
    if (lat is None or lon is None) and payload.block_id:
        b = db.query(Block).filter(Block.id == payload.block_id).first()
        if b:
            lat = lat or b.centroid_lat
            lon = lon or b.centroid_lon
    if lat is None or lon is None:
        lat = district.centroid_lat
        lon = district.centroid_lon

    claim_num = payload.claim_number or f"FRA-{state.code or 'IN'}-{payload.claim_type}-{uuid.uuid4().hex[:8].upper()}"
    loc_geom = WKTElement(f"POINT({lon} {lat})", srid=4326) if (lat is not None and lon is not None) else None

    claim = FraClaim(
        claim_number=claim_num,
        claim_type=payload.claim_type,
        applicant_name=payload.applicant_name.strip(),
        spouse_name=payload.spouse_name,
        father_or_mother_name=payload.father_or_mother_name,
        household_id=payload.household_id,
        claimant_category=payload.claimant_category,
        tribe_or_community=payload.tribe_or_community,
        state_id=payload.state_id,
        district_id=payload.district_id,
        block_id=payload.block_id,
        gram_panchayat_id=payload.gram_panchayat_id,
        village_id=payload.village_id,
        application_date=payload.application_date or date.today(),
        occupied_before_cutoff=payload.occupied_before_cutoff,
        otfd_three_generations_verified=payload.otfd_three_generations_verified,
        claim_status="submitted",
        processing_stage="frc_filed",
        land_area_claimed_ha=payload.land_area_claimed_ha,
        area_habitation_ha=payload.area_habitation_ha,
        area_cultivation_ha=payload.area_cultivation_ha,
        survey_number=payload.survey_number,
        compartment_number=payload.compartment_number,
        latitude=lat,
        longitude=lon,
        location=loc_geom,
        evidence_submitted=payload.evidence_submitted or [],
        missing_documents=payload.missing_documents or [],
        officer_remarks=payload.officer_remarks,
        data_origin=payload.data_origin,
        created_by_user_id=current_user.id,
    )
    db.add(claim)
    db.flush()

    db.add(
        ClaimStageHistory(
            claim_id=claim.id,
            from_status=None,
            to_status="submitted",
            from_stage=None,
            to_stage="frc_filed",
            remarks="Initial FRA claim filed.",
            changed_by_user_id=current_user.id,
        )
    )

    rules_eval = evaluate_claim_against_rules(db, claim, persist=True)
    priority_res = compute_claim_priority(db, claim, persist=True)
    scheme_res = match_schemes_for_claim(db, claim, persist=True)

    db.add(
        Notification(
            user_id=None,
            title=f"New {claim.claim_type} Claim Filed: {claim.claim_number}",
            message=f"Filed in {district.name} ({state.name}). Priority: {priority_res['priority_category']} ({priority_res['effective_score']}).",
            category="claim_assigned",
            entity_type="claim",
            entity_id=str(claim.id),
        )
    )
    record_audit_log(
        db, user=current_user, action="create_claim", entity_type="claim", entity_id=claim.id,
        details={"claim_number": claim.claim_number, "type": claim.claim_type}, request=request,
    )
    db.commit()
    db.refresh(claim)

    realtime_hub.publish_from_sync({
        "event": "claim_created",
        "entity_id": claim.id,
        "claim_number": claim.claim_number,
        "state_id": claim.state_id,
        "district_id": claim.district_id,
        "block_id": claim.block_id,
        "target_user_id": claim.created_by_user_id,
        "message": f"New {claim.claim_type} claim {claim.claim_number} submitted.",
    })

    return {
        "claim": _serialize_claim(claim, show_pii=True),
        "rules_evaluation": rules_eval,
        "prioritization": priority_res,
        "schemes": scheme_res,
    }


@router.get("/api/claims/prioritization/queue")
def prioritization_queue(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    priority: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    q = apply_claim_geo_filter(db.query(FraClaim), FraClaim, current_user, db=db)
    if state_id:
        q = q.filter(FraClaim.state_id == state_id)
    if district_id:
        q = q.filter(FraClaim.district_id == district_id)
    if priority:
        q = q.filter(FraClaim.priority_category == priority)

    claims = q.order_by(FraClaim.priority_score.desc().nullslast(), FraClaim.id.asc()).all()
    show_pii = can_view_sensitive_pii(current_user)
    items = []
    for c in claims:
        row = _serialize_claim(c, show_pii)
        row["prioritization"] = compute_claim_priority(db, c, persist=False)
        items.append(row)
    return {"items": items, "count": len(items)}


@router.get("/api/claims/{claim_id}")
def get_claim_detail(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    if current_user:
        enforce_claim_geo_scope(claim, current_user, db=db)

    show_pii = can_view_sensitive_pii(current_user)
    history = [
        {
            "id": h.id,
            "from_status": h.from_status,
            "to_status": h.to_status,
            "from_stage": h.from_stage,
            "to_stage": h.to_stage,
            "remarks": h.remarks,
            "changed_at": h.changed_at.isoformat() if h.changed_at else None,
        }
        for h in claim.history
    ]
    assessments = [
        {
            "id": a.id,
            "assessment_type": a.assessment_type,
            "result_status": a.result_status,
            "score": a.score,
            "confidence": a.confidence,
            "explanation": a.explanation,
            "evidence_json": a.evidence_json,
            "missing_info_json": a.missing_info_json,
            "human_verification_required": a.human_verification_required,
            "model_version": a.model_version,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in sorted(claim.assessments, key=lambda x: x.id, reverse=True)[:10]
    ]
    schemes = match_schemes_for_claim(db, claim, persist=False)
    rules_eval = evaluate_claim_against_rules(db, claim, persist=False)
    priority_res = compute_claim_priority(db, claim, persist=False)
    docs = [
        {
            "id": d.id,
            "original_filename": d.original_filename,
            "file_type": d.file_type,
            "detected_language": d.detected_language,
            "ocr_status": d.ocr_status,
            "extraction_confidence": d.extraction_confidence,
            "verification_status": d.verification_status,
        }
        for d in claim.documents
    ]
    return {
        "claim": _serialize_claim(claim, show_pii),
        "history": history,
        "assessments": assessments,
        "rules_evaluation": rules_eval,
        "prioritization": priority_res,
        "schemes": schemes,
        "documents": docs,
    }


@router.put("/api/claims/{claim_id}")
def update_claim(
    claim_id: int,
    payload: ClaimUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    enforce_claim_geo_scope(claim, current_user, db=db)

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(claim, field, val)
    if payload.latitude is not None and payload.longitude is not None:
        claim.location = WKTElement(f"POINT({payload.longitude} {payload.latitude})", srid=4326)

    evaluate_claim_against_rules(db, claim, persist=True)
    compute_claim_priority(db, claim, persist=True)
    match_schemes_for_claim(db, claim, persist=True)
    record_audit_log(
        db, user=current_user, action="update_claim", entity_type="claim", entity_id=claim.id, request=request,
    )
    db.commit()
    db.refresh(claim)
    realtime_hub.publish_from_sync({
        "event": "claim_updated",
        "entity_id": claim.id,
        "claim_number": claim.claim_number,
        "block_id": claim.block_id,
        "target_user_id": claim.created_by_user_id,
    })
    return {"claim": _serialize_claim(claim, show_pii=True)}


@router.post("/api/claims/{claim_id}/stage")
def transition_claim_stage(
    claim_id: int,
    payload: ClaimStageTransitionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    enforce_claim_geo_scope(claim, current_user, db=db)

    if payload.to_status in ("approved", "rejected") and current_user.role not in DECISION_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Only District Officer (DLC), State Admin, or Super Admin can issue final approved/rejected orders.",
        )

    if payload.to_status == "rejected":
        reason = (payload.rejection_reason or payload.remarks or "").strip()
        if not reason:
            raise HTTPException(
                status_code=400,
                detail="Rule 12A Statutory Safeguard: Reasoned order (rejection_reason) is mandatory and cannot rely on missing documents alone.",
            )
        claim.rejection_reason = reason

    if payload.to_status == "returned_for_correction":
        claim.returned_reason = payload.returned_reason or payload.remarks or "Remanded to Gram Sabha / FRC for clarification."

    old_status = claim.claim_status
    old_stage = claim.processing_stage

    default_stage_map = {
        "submitted": "frc_filed",
        "under_verification": "frc_filed",
        "pending_gram_sabha": "gram_sabha",
        "pending_sdlc": "sdlc",
        "pending_dlc": "dlc",
        "approved": "title_issued",
        "rejected": old_stage,
        "returned_for_correction": "gram_sabha",
        "appealed": "appeal_dlc" if old_stage in ("sdlc", "dlc") else "appeal_sdlc",
    }

    claim.claim_status = payload.to_status
    claim.processing_stage = payload.to_stage or default_stage_map.get(payload.to_status, old_stage)

    if payload.to_status == "approved":
        claim.dlc_decision = "approved"
        claim.approval_date = date.today()
        claim.verification_status = "verified"

    db.add(
        ClaimStageHistory(
            claim_id=claim.id,
            from_status=old_status,
            to_status=claim.claim_status,
            from_stage=old_stage,
            to_stage=claim.processing_stage,
            remarks=payload.remarks or payload.rejection_reason or payload.returned_reason,
            changed_by_user_id=current_user.id,
        )
    )

    if claim.created_by_user_id:
        db.add(
            Notification(
                user_id=claim.created_by_user_id,
                title=f"Claim {claim.claim_number} Status Updated",
                message=f"Moved from {old_status} to {claim.claim_status} ({claim.processing_stage}).",
                category="verification_due",
                entity_type="claim",
                entity_id=str(claim.id),
            )
        )

    compute_claim_priority(db, claim, persist=True)
    match_schemes_for_claim(db, claim, persist=True)
    record_audit_log(
        db, user=current_user, action="transition_claim_stage", entity_type="claim", entity_id=claim.id,
        details={"from": old_status, "to": claim.claim_status, "stage": claim.processing_stage}, request=request,
    )
    db.commit()
    db.refresh(claim)
    realtime_hub.publish_from_sync({
        "event": "claim_updated",
        "entity_id": claim.id,
        "claim_number": claim.claim_number,
        "claim_status": claim.claim_status,
        "block_id": claim.block_id,
        "target_user_id": claim.created_by_user_id,
        "message": f"Claim {claim.claim_number} transitioned to {claim.claim_status}.",
    })
    return {"claim": _serialize_claim(claim, show_pii=True)}


@router.post("/api/claims/{claim_id}/field-verification")
def record_field_verification(
    claim_id: int,
    payload: FieldVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    from datetime import datetime, timezone

    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    enforce_claim_geo_scope(claim, current_user, db=db)

    if payload.to_status in ("approved", "rejected") and current_user.role not in DECISION_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Block Officers cannot unilaterally issue final DLC approve/reject orders; forward to SDLC/DLC instead.",
        )

    claim.field_verification_notes = payload.field_verification_notes.strip()
    claim.field_verified_at = datetime.now(timezone.utc)
    claim.field_verified_by_user_id = current_user.id
    if payload.officer_remarks is not None:
        claim.officer_remarks = payload.officer_remarks.strip()
    if payload.boundary_verified is not None:
        claim.boundary_verified = payload.boundary_verified
    if payload.requested_documents is not None:
        claim.requested_documents = payload.requested_documents
        existing_missing = list(claim.missing_documents or [])
        for doc_req in payload.requested_documents:
            if doc_req not in existing_missing:
                existing_missing.append(doc_req)
        claim.missing_documents = existing_missing

    old_status = claim.claim_status
    old_stage = claim.processing_stage
    if payload.to_status:
        default_stage_map = {
            "under_verification": "frc_filed",
            "pending_gram_sabha": "gram_sabha",
            "pending_sdlc": "sdlc",
            "pending_dlc": "dlc",
            "returned_for_correction": "gram_sabha",
        }
        claim.claim_status = payload.to_status
        claim.processing_stage = payload.to_stage or default_stage_map.get(payload.to_status, old_stage)
        if payload.to_status == "pending_sdlc":
            claim.verification_status = "verified"
            claim.gram_sabha_recommendation = claim.gram_sabha_recommendation or "Verified & forwarded by Block Officer"
        elif payload.to_status == "returned_for_correction":
            claim.returned_reason = payload.officer_remarks or payload.field_verification_notes
    else:
        if claim.claim_status == "submitted":
            claim.claim_status = "under_verification"
        claim.verification_status = "verified" if not payload.requested_documents else "pending_documents"

    db.add(
        ClaimStageHistory(
            claim_id=claim.id,
            from_status=old_status,
            to_status=claim.claim_status,
            from_stage=old_stage,
            to_stage=claim.processing_stage,
            remarks=f"Field Verification: {claim.field_verification_notes}" + (
                f" | Requested docs: {', '.join(payload.requested_documents)}" if payload.requested_documents else ""
            ),
            changed_by_user_id=current_user.id,
        )
    )

    if claim.created_by_user_id:
        msg = f"Field verification recorded on {claim.claim_number}."
        if payload.requested_documents:
            msg += f" Additional documents requested: {', '.join(payload.requested_documents)}"
        db.add(
            Notification(
                user_id=claim.created_by_user_id,
                title=f"Update on Claim {claim.claim_number}",
                message=msg,
                category="missing_docs" if payload.requested_documents else "verification_due",
                entity_type="claim",
                entity_id=str(claim.id),
            )
        )

    compute_claim_priority(db, claim, persist=True)
    record_audit_log(
        db,
        user=current_user,
        action="field_verification",
        entity_type="claim",
        entity_id=claim.id,
        details={
            "to_status": claim.claim_status,
            "requested_documents": payload.requested_documents or [],
            "boundary_verified": claim.boundary_verified,
        },
        request=request,
    )
    db.commit()
    db.refresh(claim)
    realtime_hub.publish_from_sync({
        "event": "claim_updated",
        "entity_id": claim.id,
        "claim_number": claim.claim_number,
        "claim_status": claim.claim_status,
        "block_id": claim.block_id,
        "target_user_id": claim.created_by_user_id,
        "message": f"Field verification updated for {claim.claim_number}.",
    })
    return {"claim": _serialize_claim(claim, show_pii=True)}


@router.post("/api/claims/{claim_id}/evaluate")
def run_claim_evaluation(
    claim_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    enforce_claim_geo_scope(claim, current_user, db=db)
    rules_eval = evaluate_claim_against_rules(db, claim, persist=True)
    priority_res = compute_claim_priority(db, claim, persist=True)
    scheme_res = match_schemes_for_claim(db, claim, persist=True)
    record_audit_log(db, user=current_user, action="evaluate_claim_rules", entity_type="claim", entity_id=claim.id, request=request)
    db.commit()
    return {"rules_evaluation": rules_eval, "prioritization": priority_res, "schemes": scheme_res}


@router.post("/api/claims/{claim_id}/override-priority")
def override_claim_priority(
    claim_id: int,
    payload: PriorityOverrideRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*DECISION_ROLES, "block_officer")),
) -> dict[str, Any]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    enforce_claim_geo_scope(claim, current_user, db=db)

    claim.priority_override_score = payload.override_score
    claim.priority_override_reason = payload.reason.strip()
    priority_res = compute_claim_priority(db, claim, persist=True)
    record_audit_log(
        db, user=current_user, action="override_priority", entity_type="claim", entity_id=claim.id,
        details={"override_score": payload.override_score, "reason": payload.reason}, request=request,
    )
    db.commit()
    return {"prioritization": priority_res, "claim": _serialize_claim(claim, show_pii=True)}


@router.delete("/api/claims/{claim_id}")
def delete_claim(
    claim_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer")),
) -> dict[str, str]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    enforce_claim_geo_scope(claim, current_user, db=db)
    db.delete(claim)
    record_audit_log(db, user=current_user, action="delete_claim", entity_type="claim", entity_id=claim_id, request=request)
    db.commit()
    return {"status": "deleted"}


@router.get("/api/fra-rules")
def list_fra_rules(db: Session = Depends(get_db)) -> dict[str, Any]:
    rules = db.query(FraRuleDefinition).order_by(FraRuleDefinition.id.asc()).all()
    return {
        "items": [
            {
                "id": r.id,
                "rule_code": r.rule_code,
                "section_reference": r.section_reference,
                "claim_type": r.claim_type,
                "title": r.title,
                "description": r.description,
                "is_legal_requirement": r.is_legal_requirement,
                "criteria_json": r.criteria_json,
                "is_active": r.is_active,
            }
            for r in rules
        ],
        "count": len(rules),
    }


@router.post("/api/fra-rules", status_code=201)
def create_fra_rule(
    payload: FraRuleCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer")),
) -> dict[str, Any]:
    if db.query(FraRuleDefinition).filter(FraRuleDefinition.rule_code == payload.rule_code).first():
        raise HTTPException(status_code=409, detail="rule_code already exists.")
    rule = FraRuleDefinition(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"id": rule.id, "rule_code": rule.rule_code}
