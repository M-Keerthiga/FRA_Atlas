from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from geoalchemy2.elements import WKTElement
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import (
    ADMIN_ROLES,
    WRITE_ROLES,
    get_current_user,
    get_user_assigned_block_ids,
    hash_password,
    record_audit_log,
    require_roles,
)
from app.db import get_db
from app.models import (
    AuditLog,
    Block,
    ClaimStageHistory,
    Complaint,
    ComplaintHistory,
    District,
    DocumentRecord,
    FraClaim,
    MprStateReport,
    Notification,
    OfficerBlockAssignment,
    State,
    TaskItem,
    User,
    Village,
)
from app.routers.auth import serialize_user
from app.routers.claims import _serialize_claim
from app.schemas import (
    ApplicantClaimCreateRequest,
    ApplicantCorrectionRequest,
    ComplaintCreateRequest,
    ComplaintUpdateRequest,
    OfficerBlockAssignRequest,
    OfficerCreateRequest,
    UserStatusRequest,
)
from app.services.fra_rules_engine import evaluate_claim_against_rules
from app.services.ocr_service import save_uploaded_file
from app.services.prioritization_engine import compute_claim_priority
from app.services.realtime import realtime_hub
from app.services.scheme_engine import match_schemes_for_claim

router = APIRouter(tags=["portals", "complaints", "admin"])

AREA_FACTORS_TO_HA = {
    "ha": 1.0,
    "acres": 0.404686,
    "sq_m": 0.0001,
}


def _serialize_complaint(c: Complaint, include_private: bool = True) -> dict[str, Any]:
    return {
        "id": c.id,
        "complaint_number": c.complaint_number,
        "user_id": c.user_id,
        "claim_id": c.claim_id,
        "claim_number_ref": c.claim_number_ref,
        "applicant_name": c.applicant_name if include_private else "Protected",
        "contact_number": c.contact_number if include_private else None,
        "residential_address": c.residential_address if include_private else None,
        "state_id": c.state_id,
        "state_name": c.state.name if c.state else None,
        "district_id": c.district_id,
        "district_name": c.district.name if c.district else None,
        "block_id": c.block_id,
        "block_name": c.block.name if c.block else None,
        "village_id": c.village_id,
        "village_name": c.village.name if c.village else None,
        "category": c.category,
        "description": c.description,
        "status": c.status,
        "priority": c.priority,
        "assigned_officer_id": c.assigned_officer_id,
        "assigned_officer_name": c.assigned_officer.full_name if c.assigned_officer else None,
        "officer_remarks": c.officer_remarks,
        "resolution_notes": c.resolution_notes,
        "supporting_document_ids": c.supporting_document_ids or [],
        "submission_date": c.submission_date.isoformat() if c.submission_date else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        "history": [
            {
                "id": h.id,
                "from_status": h.from_status,
                "to_status": h.to_status,
                "remarks": h.remarks,
                "changed_at": h.changed_at.isoformat() if h.changed_at else None,
            }
            for h in (c.history or [])
        ],
    }


def _find_block_officers(db: Session, block_id: int | None) -> list[User]:
    if not block_id:
        return []
    assigned_ids = {
        uid
        for (uid,) in db.query(OfficerBlockAssignment.user_id)
        .filter(OfficerBlockAssignment.block_id == block_id)
        .all()
    }
    direct_users = (
        db.query(User)
        .filter(User.role == "block_officer", User.is_active.is_(True), User.assigned_block_id == block_id)
        .all()
    )
    for u in direct_users:
        assigned_ids.add(u.id)
    if not assigned_ids:
        return []
    return (
        db.query(User)
        .filter(User.id.in_(list(assigned_ids)), User.role == "block_officer", User.is_active.is_(True))
        .all()
    )


# ---------------------------------------------------------------------------
# 1. VIEWER / APPLICANT PORTAL ENDPOINTS
# ---------------------------------------------------------------------------


@router.post("/api/applicant/documents/upload", status_code=201)
async def applicant_upload_document(
    request: Request,
    file: UploadFile = File(...),
    document_label: str = Form("Supporting Proof"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Allow an authenticated citizen/applicant (or officer) to securely upload supporting proofs."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")
    content = await file.read()
    try:
        stored_name, dest, ext = save_uploaded_file(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc = DocumentRecord(
        original_filename=file.filename,
        stored_filename=stored_name,
        file_type=ext,
        file_size_bytes=len(content),
        storage_path=str(dest),
        page_count=1,
        detected_language="en",
        ocr_engine="Citizen Portal Attachment",
        ocr_status="uploaded",
        extracted_fields_json={"document_label": document_label},
        verification_status="pending_review",
        uploaded_by_user_id=current_user.id,
    )
    db.add(doc)
    db.flush()
    record_audit_log(
        db,
        user=current_user,
        action="applicant_upload_document",
        entity_type="document",
        entity_id=doc.id,
        details={"filename": file.filename, "label": document_label},
        request=request,
    )
    db.commit()
    db.refresh(doc)
    return {
        "id": doc.id,
        "original_filename": doc.original_filename,
        "file_type": doc.file_type,
        "file_size_bytes": doc.file_size_bytes,
        "document_label": document_label,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
    }


@router.post("/api/applicant/claims", status_code=201)
def submit_applicant_claim(
    payload: ApplicantClaimCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    state = db.query(State).filter(State.id == payload.state_id).first()
    district = db.query(District).filter(District.id == payload.district_id, District.state_id == payload.state_id).first()
    block = db.query(Block).filter(Block.id == payload.block_id, Block.district_id == payload.district_id).first()
    if not state or not district or not block:
        raise HTTPException(status_code=404, detail="Invalid State, District, or Block selection.")

    village = None
    if payload.village_id:
        village = db.query(Village).filter(Village.id == payload.village_id, Village.block_id == payload.block_id).first()
        if not village:
            raise HTTPException(status_code=404, detail="Selected Village does not belong to selected Block.")

    area_ha = round(float(payload.area_claimed) * AREA_FACTORS_TO_HA.get(payload.area_unit, 1.0), 4)
    lat = payload.latitude if payload.latitude is not None else (village.centroid_lat if village else block.centroid_lat or district.centroid_lat)
    lon = payload.longitude if payload.longitude is not None else (village.centroid_lon if village else block.centroid_lon or district.centroid_lon)

    claim_num = f"FRA-{state.code or 'IN'}-{payload.claim_type}-{uuid.uuid4().hex[:8].upper()}"
    loc_geom = WKTElement(f"POINT({lon} {lat})", srid=4326) if (lat is not None and lon is not None) else None

    claim = FraClaim(
        claim_number=claim_num,
        claim_type=payload.claim_type,
        applicant_name=payload.applicant_name.strip(),
        father_or_mother_name=payload.father_or_mother_name,
        spouse_name=payload.spouse_name,
        contact_number=payload.contact_number.strip(),
        residential_address=payload.residential_address.strip(),
        gram_sabha_name=payload.gram_sabha_name,
        claimant_category=payload.claimant_category,
        tribe_or_community=payload.tribe_or_community,
        state_id=state.id,
        district_id=district.id,
        block_id=block.id,
        village_id=village.id if village else None,
        application_date=date.today(),
        occupied_before_cutoff=payload.occupied_before_cutoff,
        claim_status="submitted",
        processing_stage="frc_filed",
        land_area_claimed_ha=area_ha,
        area_unit=payload.area_unit,
        survey_number=payload.survey_number,
        compartment_number=payload.compartment_number,
        claim_description=payload.claim_description.strip(),
        location_description=payload.location_description,
        latitude=lat,
        longitude=lon,
        location=loc_geom,
        evidence_submitted=payload.evidence_submitted,
        missing_documents=[],
        requested_documents=[],
        data_origin="applicant_portal",
        created_by_user_id=current_user.id,
    )
    db.add(claim)
    db.flush()

    if payload.document_ids:
        docs = (
            db.query(DocumentRecord)
            .filter(DocumentRecord.id.in_(payload.document_ids), DocumentRecord.uploaded_by_user_id == current_user.id)
            .all()
        )
        for doc in docs:
            doc.claim_id = claim.id

    db.add(
        ClaimStageHistory(
            claim_id=claim.id,
            from_status=None,
            to_status="submitted",
            from_stage=None,
            to_stage="frc_filed",
            remarks=f"Citizen application submitted via Viewer/Applicant Portal ({block.name} Block).",
            changed_by_user_id=current_user.id,
        )
    )

    rules_eval = evaluate_claim_against_rules(db, claim, persist=True)
    priority_res = compute_claim_priority(db, claim, persist=True)
    scheme_res = match_schemes_for_claim(db, claim, persist=True)

    # Notify assigned block officers + super admins
    officers = _find_block_officers(db, block.id)
    for off in officers:
        db.add(
            Notification(
                user_id=off.id,
                title=f"New Citizen FRA Application: {claim.claim_number}",
                message=f"{claim.claim_type} claim submitted for {block.name} Block ({district.name}).",
                category="claim_assigned",
                entity_type="claim",
                entity_id=str(claim.id),
            )
        )
    db.add(
        Notification(
            user_id=current_user.id,
            title=f"Application Submitted: {claim.claim_number}",
            message=f"Your {claim.claim_type} claim for {block.name} Block has been registered for FRC/Block verification.",
            category="claim_assigned",
            entity_type="claim",
            entity_id=str(claim.id),
        )
    )

    record_audit_log(
        db,
        user=current_user,
        action="applicant_submit_claim",
        entity_type="claim",
        entity_id=claim.id,
        details={"claim_number": claim.claim_number, "block_id": block.id, "claim_type": claim.claim_type},
        request=request,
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
        "target_user_id": current_user.id,
        "message": f"New {claim.claim_type} application {claim.claim_number} submitted in {block.name} Block.",
    })

    return {
        "claim": _serialize_claim(claim, show_pii=True),
        "rules_evaluation": rules_eval,
        "prioritization": priority_res,
        "schemes": scheme_res,
    }


@router.get("/api/applicant/claims")
def list_my_applicant_claims(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Return ONLY the logged-in applicant's own submitted claims, timeline, and uploaded documents."""
    claims = (
        db.query(FraClaim)
        .filter(FraClaim.created_by_user_id == current_user.id)
        .order_by(FraClaim.created_at.desc(), FraClaim.id.desc())
        .all()
    )
    items = []
    for c in claims:
        data = _serialize_claim(c, show_pii=True)
        data["history"] = [
            {
                "id": h.id,
                "from_status": h.from_status,
                "to_status": h.to_status,
                "from_stage": h.from_stage,
                "to_stage": h.to_stage,
                "remarks": h.remarks,
                "changed_at": h.changed_at.isoformat() if h.changed_at else None,
            }
            for h in c.history
        ]
        data["documents"] = [
            {
                "id": d.id,
                "original_filename": d.original_filename,
                "file_type": d.file_type,
                "verification_status": d.verification_status,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in c.documents
        ]
        items.append(data)
    return {"items": items, "count": len(items)}


@router.post("/api/applicant/claims/{claim_id}/correction")
def submit_applicant_correction(
    claim_id: int,
    payload: ApplicantCorrectionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    claim = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    if claim.created_by_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only update your own application.")

    if claim.claim_status not in {"returned_for_correction", "submitted", "under_verification"} and not claim.requested_documents:
        raise HTTPException(
            status_code=400,
            detail="Corrections are only allowed while under verification or when documents/clarifications are requested.",
        )

    if payload.document_ids:
        docs = (
            db.query(DocumentRecord)
            .filter(DocumentRecord.id.in_(payload.document_ids), DocumentRecord.uploaded_by_user_id == current_user.id)
            .all()
        )
        for d in docs:
            d.claim_id = claim.id

    if payload.evidence_submitted:
        ev = list(claim.evidence_submitted or [])
        for item in payload.evidence_submitted:
            if item not in ev:
                ev.append(item)
        claim.evidence_submitted = ev
    if payload.claim_description:
        claim.claim_description = payload.claim_description.strip()
    if payload.survey_number:
        claim.survey_number = payload.survey_number.strip()

    old_status = claim.claim_status
    claim.claim_status = "under_verification"
    claim.requested_documents = []

    db.add(
        ClaimStageHistory(
            claim_id=claim.id,
            from_status=old_status,
            to_status="under_verification",
            from_stage=claim.processing_stage,
            to_stage=claim.processing_stage,
            remarks=f"Applicant submitted requested clarifications/documents: {payload.remarks or 'Documents attached.'}",
            changed_by_user_id=current_user.id,
        )
    )

    for off in _find_block_officers(db, claim.block_id):
        db.add(
            Notification(
                user_id=off.id,
                title=f"Applicant Resubmitted Documents: {claim.claim_number}",
                message="Additional evidence/clarification uploaded by applicant for verification.",
                category="verification_due",
                entity_type="claim",
                entity_id=str(claim.id),
            )
        )

    record_audit_log(
        db, user=current_user, action="applicant_submit_correction", entity_type="claim", entity_id=claim.id, request=request
    )
    db.commit()
    db.refresh(claim)
    realtime_hub.publish_from_sync({
        "event": "claim_updated",
        "entity_id": claim.id,
        "claim_number": claim.claim_number,
        "block_id": claim.block_id,
        "target_user_id": current_user.id,
        "message": f"Applicant updated documents for {claim.claim_number}.",
    })
    return {"claim": _serialize_claim(claim, show_pii=True)}


# ---------------------------------------------------------------------------
# 2. COMPLAINTS & GRIEVANCES (SYNCHRONIZED ACROSS ALL 3 PORTALS)
# ---------------------------------------------------------------------------


@router.post("/api/complaints", status_code=201)
def submit_complaint(
    payload: ComplaintCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    claim_obj = None
    state_id = payload.state_id
    district_id = payload.district_id
    block_id = payload.block_id
    village_id = payload.village_id

    if payload.claim_number_ref:
        claim_obj = db.query(FraClaim).filter(FraClaim.claim_number == payload.claim_number_ref.strip()).first()
        if claim_obj:
            state_id = state_id or claim_obj.state_id
            district_id = district_id or claim_obj.district_id
            block_id = block_id or claim_obj.block_id
            village_id = village_id or claim_obj.village_id

    officers = _find_block_officers(db, block_id)
    assigned_officer_id = officers[0].id if officers else None

    comp_num = f"CMP-{date.today().year}-{uuid.uuid4().hex[:6].upper()}"
    comp = Complaint(
        complaint_number=comp_num,
        user_id=current_user.id,
        claim_id=claim_obj.id if claim_obj else None,
        claim_number_ref=payload.claim_number_ref.strip() if payload.claim_number_ref else None,
        applicant_name=payload.applicant_name.strip(),
        contact_number=payload.contact_number.strip(),
        residential_address=payload.residential_address.strip(),
        state_id=state_id,
        district_id=district_id,
        block_id=block_id,
        village_id=village_id,
        category=payload.category,
        description=payload.description.strip(),
        status="submitted",
        priority=payload.priority if payload.priority in {"High", "Medium", "Low"} else "Medium",
        assigned_officer_id=assigned_officer_id,
        supporting_document_ids=payload.supporting_document_ids,
        submission_date=date.today(),
    )
    db.add(comp)
    db.flush()

    db.add(
        ComplaintHistory(
            complaint_id=comp.id,
            from_status=None,
            to_status="submitted",
            remarks="Grievance registered by applicant.",
            changed_by_user_id=current_user.id,
        )
    )

    for off in officers:
        db.add(
            Notification(
                user_id=off.id,
                title=f"New Grievance Filed: {comp.complaint_number}",
                message=f"Category: {comp.category}. Assigned to your block queue.",
                category="verification_due",
                entity_type="complaint",
                entity_id=str(comp.id),
            )
        )

    record_audit_log(
        db,
        user=current_user,
        action="submit_complaint",
        entity_type="complaint",
        entity_id=comp.id,
        details={"complaint_number": comp.complaint_number, "block_id": block_id, "category": comp.category},
        request=request,
    )
    db.commit()
    db.refresh(comp)

    realtime_hub.publish_from_sync({
        "event": "complaint_created",
        "entity_id": comp.id,
        "complaint_number": comp.complaint_number,
        "block_id": comp.block_id,
        "target_user_id": current_user.id,
        "message": f"New grievance {comp.complaint_number} submitted.",
    })
    return {"complaint": _serialize_complaint(comp, include_private=True)}


@router.get("/api/complaints")
def list_complaints(
    status: str | None = Query(default=None),
    block_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    q = db.query(Complaint)
    if current_user.role in {"super_admin", "system_admin", "state_admin", "state_officer"}:
        if current_user.assigned_state_id and current_user.role in {"state_admin", "state_officer"}:
            q = q.filter(Complaint.state_id == current_user.assigned_state_id)
    elif current_user.role == "district_officer":
        if current_user.assigned_district_id:
            q = q.filter(Complaint.district_id == current_user.assigned_district_id)
    elif current_user.role == "block_officer":
        allowed = get_user_assigned_block_ids(db, current_user)
        if block_id is not None and block_id not in allowed:
            raise HTTPException(status_code=403, detail="Access denied outside assigned block(s).")
        if not allowed:
            return {"items": [], "count": 0}
        q = q.filter(Complaint.block_id.in_(allowed))
    else:
        # Viewer / Applicant / Gram Sabha strict own-record filter
        q = q.filter(Complaint.user_id == current_user.id)

    if status:
        q = q.filter(Complaint.status == status)
    if block_id is not None:
        q = q.filter(Complaint.block_id == block_id)

    rows = q.order_by(Complaint.created_at.desc(), Complaint.id.desc()).all()
    return {"items": [_serialize_complaint(c, include_private=True) for c in rows], "count": len(rows)}


@router.patch("/api/complaints/{complaint_id}")
def update_complaint(
    complaint_id: int,
    payload: ComplaintUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer", "block_officer")),
) -> dict[str, Any]:
    comp = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    if current_user.role == "block_officer":
        allowed = get_user_assigned_block_ids(db, current_user)
        if comp.block_id not in allowed:
            raise HTTPException(status_code=403, detail="Access denied: complaint belongs to another block.")
    elif current_user.role == "district_officer" and current_user.assigned_district_id:
        if comp.district_id != current_user.assigned_district_id:
            raise HTTPException(status_code=403, detail="Access denied outside assigned district.")

    old_status = comp.status
    if payload.status:
        comp.status = payload.status
    if payload.priority:
        comp.priority = payload.priority
    if payload.officer_remarks is not None:
        comp.officer_remarks = payload.officer_remarks
    if payload.resolution_notes is not None:
        comp.resolution_notes = payload.resolution_notes
    if payload.assigned_officer_id is not None and current_user.role in ADMIN_ROLES:
        comp.assigned_officer_id = payload.assigned_officer_id

    db.add(
        ComplaintHistory(
            complaint_id=comp.id,
            from_status=old_status,
            to_status=comp.status,
            remarks=payload.resolution_notes or payload.officer_remarks or f"Status updated to {comp.status}.",
            changed_by_user_id=current_user.id,
        )
    )
    db.add(
        Notification(
            user_id=comp.user_id,
            title=f"Grievance {comp.complaint_number} Updated",
            message=f"Status is now '{comp.status}'. {comp.resolution_notes or comp.officer_remarks or ''}".strip(),
            category="verification_due",
            entity_type="complaint",
            entity_id=str(comp.id),
        )
    )
    record_audit_log(
        db,
        user=current_user,
        action="update_complaint",
        entity_type="complaint",
        entity_id=comp.id,
        details={"from": old_status, "to": comp.status},
        request=request,
    )
    db.commit()
    db.refresh(comp)

    realtime_hub.publish_from_sync({
        "event": "complaint_updated",
        "entity_id": comp.id,
        "complaint_number": comp.complaint_number,
        "status": comp.status,
        "block_id": comp.block_id,
        "target_user_id": comp.user_id,
        "message": f"Grievance {comp.complaint_number} updated to {comp.status}.",
    })
    return {"complaint": _serialize_complaint(comp, include_private=True)}


# ---------------------------------------------------------------------------
# 3. BLOCK OFFICER DASHBOARD ENDPOINT (STRICTLY BLOCK-SCOPED)
# ---------------------------------------------------------------------------


@router.get("/api/block-officer/overview")
def block_officer_overview(
    block_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("block_officer", "gram_sabha_user", "super_admin", "system_admin", "state_admin", "district_officer")),
) -> dict[str, Any]:
    assigned_block_ids = get_user_assigned_block_ids(db, current_user)
    if current_user.role in {"block_officer", "gram_sabha_user"}:
        if not assigned_block_ids:
            raise HTTPException(status_code=403, detail="No block assigned to this officer account. Contact Super Admin.")
        if block_id is not None and block_id not in assigned_block_ids:
            raise HTTPException(status_code=403, detail="Access denied: requested block is not assigned to you.")
        active_block_id = block_id or assigned_block_ids[0]
        allowed_blocks = (
            db.query(Block, District, State)
            .join(District, District.id == Block.district_id)
            .join(State, State.id == District.state_id)
            .filter(Block.id.in_(assigned_block_ids))
            .order_by(Block.name.asc())
            .all()
        )
    else:
        # Admin previewing a specific block or first available
        q = (
            db.query(Block, District, State)
            .join(District, District.id == Block.district_id)
            .join(State, State.id == District.state_id)
        )
        allowed_blocks = q.order_by(Block.name.asc()).limit(25).all()
        active_block_id = block_id or (assigned_block_ids[0] if assigned_block_ids else (allowed_blocks[0][0].id if allowed_blocks else None))

    if not active_block_id:
        raise HTTPException(status_code=404, detail="No block found.")

    active_row = (
        db.query(Block, District, State)
        .join(District, District.id == Block.district_id)
        .join(State, State.id == District.state_id)
        .filter(Block.id == active_block_id)
        .first()
    )
    if not active_row:
        raise HTTPException(status_code=404, detail="Block not found.")
    blk, dist, st = active_row

    villages = db.query(Village).filter(Village.block_id == blk.id).order_by(Village.name.asc()).all()
    claims = (
        db.query(FraClaim)
        .filter(FraClaim.block_id == blk.id)
        .order_by(FraClaim.priority_score.desc().nullslast(), FraClaim.id.desc())
        .all()
    )
    complaints = (
        db.query(Complaint)
        .filter(Complaint.block_id == blk.id)
        .order_by(Complaint.created_at.desc())
        .all()
    )
    claim_ids = [c.id for c in claims]
    tasks_q = db.query(TaskItem).filter(
        (TaskItem.assigned_to_user_id == current_user.id) | (TaskItem.claim_id.in_(claim_ids) if claim_ids else False)
    )
    tasks = tasks_q.order_by(TaskItem.id.desc()).limit(50).all()

    village_stats = []
    for v in villages:
        vc = [c for c in claims if c.village_id == v.id]
        approved_cnt = sum(1 for c in vc if c.claim_status == "approved")
        pending_cnt = sum(1 for c in vc if c.claim_status not in ("approved", "rejected"))
        village_stats.append({
            "village_id": v.id,
            "name": v.name,
            "population": v.population,
            "st_population": v.st_population,
            "households": v.households,
            "forest_area_ha": float(v.forest_area_ha) if v.forest_area_ha is not None else None,
            "agricultural_land_ha": float(v.agricultural_land_ha) if v.agricultural_land_ha is not None else None,
            "total_claims": len(vc),
            "ifr_claims": sum(1 for c in vc if c.claim_type == "IFR"),
            "cr_claims": sum(1 for c in vc if c.claim_type == "CR"),
            "cfr_claims": sum(1 for c in vc if c.claim_type == "CFR"),
            "approved_claims": approved_cnt,
            "pending_claims": pending_cnt,
            "progress_pct": round((approved_cnt / len(vc)) * 100, 1) if vc else 0.0,
        })

    return {
        "assigned_blocks": [
            {
                "id": b.id,
                "name": b.name,
                "district_id": d.id,
                "district_name": d.name,
                "state_id": s.id,
                "state_name": s.name,
                "centroid_lat": b.centroid_lat,
                "centroid_lon": b.centroid_lon,
            }
            for b, d, s in allowed_blocks
        ],
        "active_block": {
            "id": blk.id,
            "name": blk.name,
            "district_id": dist.id,
            "district_name": dist.name,
            "state_id": st.id,
            "state_name": st.name,
            "centroid_lat": blk.centroid_lat,
            "centroid_lon": blk.centroid_lon,
        },
        "kpis": {
            "total_villages": len(villages),
            "total_claims": len(claims),
            "submitted_claims": sum(1 for c in claims if c.claim_status == "submitted"),
            "under_verification": sum(1 for c in claims if c.claim_status in ("under_verification", "pending_gram_sabha")),
            "pending_higher_authority": sum(1 for c in claims if c.claim_status in ("pending_sdlc", "pending_dlc")),
            "approved_claims": sum(1 for c in claims if c.claim_status == "approved"),
            "rejected_claims": sum(1 for c in claims if c.claim_status == "rejected"),
            "returned_claims": sum(1 for c in claims if c.claim_status == "returned_for_correction"),
            "ifr_claims": sum(1 for c in claims if c.claim_type == "IFR"),
            "cr_claims": sum(1 for c in claims if c.claim_type == "CR"),
            "cfr_claims": sum(1 for c in claims if c.claim_type == "CFR"),
            "field_verified_count": sum(1 for c in claims if c.field_verified_at is not None),
            "pending_tasks": sum(1 for t in tasks if t.status in ("pending", "in_progress")),
            "open_complaints": sum(1 for cp in complaints if cp.status not in ("resolved", "closed")),
            "total_complaints": len(complaints),
        },
        "villages": village_stats,
        "claims": [_serialize_claim(c, show_pii=True) for c in claims],
        "recent_applicant_submissions": [
            _serialize_claim(c, show_pii=True) for c in claims if c.data_origin == "applicant_portal"
        ][:15],
        "complaints": [_serialize_complaint(cp, include_private=True) for cp in complaints],
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "task_type": t.task_type,
                "claim_id": t.claim_id,
                "status": t.status,
                "priority": t.priority,
                "due_date": t.due_date.isoformat() if t.due_date else None,
            }
            for t in tasks
        ],
    }


# ---------------------------------------------------------------------------
# 4. SUPER ADMIN GOVERNANCE, MONITORING & OFFICER ASSIGNMENT ENDPOINTS
# ---------------------------------------------------------------------------


@router.get("/api/admin/overview")
def admin_system_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    all_claims = db.query(FraClaim).order_by(FraClaim.created_at.desc()).all()
    all_complaints = db.query(Complaint).order_by(Complaint.created_at.desc()).all()
    open_tasks = db.query(TaskItem).filter(TaskItem.status.in_(["pending", "in_progress", "overdue"])).order_by(TaskItem.id.desc()).all()
    cutoff_30d = datetime.now(timezone.utc) - timedelta(days=30)

    delayed_claims = [
        c for c in all_claims
        if c.claim_status not in ("approved", "rejected")
        and (
            (c.application_date and (date.today() - c.application_date).days > 30)
            or (c.created_at and c.created_at < cutoff_30d)
        )
    ]

    # District & Block summary
    dist_rows = (
        db.query(District.id, District.name, State.name, func.count(FraClaim.id))
        .join(State, State.id == District.state_id)
        .outerjoin(FraClaim, FraClaim.district_id == District.id)
        .group_by(District.id, District.name, State.name)
        .order_by(func.count(FraClaim.id).desc(), District.name.asc())
        .limit(20)
        .all()
    )
    blk_rows = (
        db.query(Block.id, Block.name, District.name, func.count(FraClaim.id))
        .join(District, District.id == Block.district_id)
        .outerjoin(FraClaim, FraClaim.block_id == Block.id)
        .group_by(Block.id, Block.name, District.name)
        .order_by(func.count(FraClaim.id).desc(), Block.name.asc())
        .limit(20)
        .all()
    )

    block_officer_logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_role == "block_officer")
        .order_by(AuditLog.created_at.desc())
        .limit(25)
        .all()
    )
    recent_audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(30).all()

    total_mpr = db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(True)).first()

    return {
        "mpr_baseline": {
            "total_claims_received": total_mpr.total_claims_received if total_mpr else 0,
            "total_titles_distributed": total_mpr.total_titles_distributed if total_mpr else 0,
            "pct_titles_distributed": float(total_mpr.pct_titles_distributed) if total_mpr and total_mpr.pct_titles_distributed else 0.0,
        },
        "kpis": {
            "total_claims": len(all_claims),
            "ifr_claims": sum(1 for c in all_claims if c.claim_type == "IFR"),
            "cr_claims": sum(1 for c in all_claims if c.claim_type == "CR"),
            "cfr_claims": sum(1 for c in all_claims if c.claim_type == "CFR"),
            "submitted": sum(1 for c in all_claims if c.claim_status == "submitted"),
            "pending_verification": sum(1 for c in all_claims if c.claim_status in ("submitted", "under_verification", "pending_gram_sabha", "pending_sdlc", "pending_dlc", "returned_for_correction")),
            "approved": sum(1 for c in all_claims if c.claim_status == "approved"),
            "rejected": sum(1 for c in all_claims if c.claim_status == "rejected"),
            "delayed_applications": len(delayed_claims),
            "applicant_submissions": sum(1 for c in all_claims if c.data_origin == "applicant_portal"),
            "complaints_total": len(all_complaints),
            "complaints_open": sum(1 for cp in all_complaints if cp.status not in ("resolved", "closed")),
            "pending_tasks": len(open_tasks),
        },
        "district_stats": [
            {"district_id": did, "district_name": dname, "state_name": sname, "live_claims": int(cnt)}
            for did, dname, sname, cnt in dist_rows
        ],
        "block_stats": [
            {"block_id": bid, "block_name": bname, "district_name": dname, "live_claims": int(cnt)}
            for bid, bname, dname, cnt in blk_rows
        ],
        "recent_applicant_submissions": [
            _serialize_claim(c, show_pii=True)
            for c in all_claims
            if c.data_origin == "applicant_portal"
        ][:20],
        "delayed_claims": [_serialize_claim(c, show_pii=True) for c in delayed_claims[:20]],
        "complaints": [_serialize_complaint(cp, include_private=True) for cp in all_complaints[:30]],
        "block_officer_activities": [
            {
                "id": a.id,
                "username": a.username,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "details": a.details_json,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in block_officer_logs
        ],
        "recent_activities": [
            {
                "id": a.id,
                "username": a.username,
                "user_role": a.user_role,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in recent_audits
        ],
    }


@router.get("/api/admin/users")
def admin_list_users(
    role: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(User.id.asc()).all()
    return {"items": [serialize_user(db, u).model_dump() for u in users], "count": len(users)}


@router.post("/api/admin/officers", status_code=201)
def admin_create_officer(
    payload: OfficerCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer")),
) -> dict[str, Any]:
    uname = payload.username.strip()
    email = payload.email.strip()
    if db.query(User).filter((User.username == uname) | (User.email == email)).first():
        raise HTTPException(status_code=409, detail="Username or email already exists.")

    allowed_create_roles = {"block_officer", "gram_sabha_user", "district_officer", "applicant", "readonly_user"}
    if payload.role not in allowed_create_roles:
        raise HTTPException(status_code=400, detail=f"Role must be one of {sorted(allowed_create_roles)}.")

    primary_block_id = payload.block_ids[0] if payload.block_ids else None
    state_id = payload.assigned_state_id
    district_id = payload.assigned_district_id

    if primary_block_id:
        blk = db.query(Block).filter(Block.id == primary_block_id).first()
        if not blk:
            raise HTTPException(status_code=404, detail="Assigned block not found.")
        district_id = district_id or blk.district_id
        if blk.district:
            state_id = state_id or blk.district.state_id

    user = User(
        username=uname,
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        designation=payload.designation or ("Block FRA Officer" if payload.role == "block_officer" else "Portal User"),
        department=payload.department or "FRA Administration",
        contact_number=payload.contact_number,
        assigned_state_id=state_id,
        assigned_district_id=district_id,
        assigned_block_id=primary_block_id,
    )
    db.add(user)
    db.flush()

    for bid in payload.block_ids:
        if db.query(Block).filter(Block.id == bid).first():
            db.add(OfficerBlockAssignment(user_id=user.id, block_id=bid, assigned_by_user_id=current_user.id))

    record_audit_log(
        db,
        user=current_user,
        action="admin_create_user",
        entity_type="user",
        entity_id=user.id,
        details={"username": user.username, "role": user.role, "block_ids": payload.block_ids},
        request=request,
    )
    db.commit()
    db.refresh(user)
    return {"user": serialize_user(db, user).model_dump()}


@router.put("/api/admin/users/{user_id}/blocks")
def admin_assign_officer_blocks(
    user_id: int,
    payload: OfficerBlockAssignRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ADMIN_ROLES)),
) -> dict[str, Any]:
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    valid_blocks = db.query(Block).filter(Block.id.in_(payload.block_ids)).all() if payload.block_ids else []
    valid_ids = [b.id for b in valid_blocks]

    db.query(OfficerBlockAssignment).filter(OfficerBlockAssignment.user_id == target.id).delete()
    for blk in valid_blocks:
        db.add(OfficerBlockAssignment(user_id=target.id, block_id=blk.id, assigned_by_user_id=current_user.id))

    target.assigned_block_id = valid_ids[0] if valid_ids else None
    if valid_blocks:
        target.assigned_district_id = valid_blocks[0].district_id
        if valid_blocks[0].district:
            target.assigned_state_id = valid_blocks[0].district.state_id

    db.add(
        Notification(
            user_id=target.id,
            title="Block Jurisdiction Assignment Updated",
            message=f"You are now assigned to {len(valid_blocks)} block(s): {', '.join(b.name for b in valid_blocks) or 'None'}.",
            category="system",
            entity_type="user",
            entity_id=str(target.id),
        )
    )
    record_audit_log(
        db,
        user=current_user,
        action="assign_officer_blocks",
        entity_type="user",
        entity_id=target.id,
        details={"block_ids": valid_ids},
        request=request,
    )
    db.commit()
    db.refresh(target)

    realtime_hub.publish_from_sync({
        "event": "officer_assigned",
        "target_user_id": target.id,
        "block_ids": valid_ids,
        "message": "Your assigned block(s) were updated by Super Admin.",
    })
    return {"user": serialize_user(db, target).model_dump()}


@router.patch("/api/admin/users/{user_id}/status")
def admin_toggle_user_status(
    user_id: int,
    payload: UserStatusRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin")),
) -> dict[str, Any]:
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == current_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own Super Admin account.")
    target.is_active = payload.is_active
    record_audit_log(
        db,
        user=current_user,
        action="toggle_user_status",
        entity_type="user",
        entity_id=target.id,
        details={"is_active": payload.is_active},
        request=request,
    )
    db.commit()
    db.refresh(target)
    return {"user": serialize_user(db, target).model_dump()}
