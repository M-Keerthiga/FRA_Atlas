from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import FraClaim, GovernmentScheme, SchemeRecommendation, Village


def match_schemes_for_claim(db: Session, claim: FraClaim, persist: bool = True) -> list[dict[str, Any]]:
    """
    Deterministic scheme convergence engine evaluating an FRA claim against Central & DA-JGUA schemes.
    Returns status (Eligible | Potentially Eligible | Needs Info | Not Applicable), reasons, missing info & next steps.
    """
    schemes = db.query(GovernmentScheme).filter(GovernmentScheme.is_active.is_(True)).order_by(GovernmentScheme.id.asc()).all()
    results: list[dict[str, Any]] = []

    if persist:
        db.query(SchemeRecommendation).filter(SchemeRecommendation.claim_id == claim.id).delete()

    is_approved = claim.claim_status == "approved" or claim.processing_stage == "title_issued"
    is_active_or_pending = claim.claim_status in (
        "submitted", "under_verification", "pending_gram_sabha", "pending_sdlc", "pending_dlc", "returned_for_correction", "approved"
    )
    has_land_or_cultivation = bool(
        (claim.area_cultivation_ha and float(claim.area_cultivation_ha) > 0)
        or (claim.land_area_claimed_ha and float(claim.land_area_claimed_ha) > 0)
    )

    for s in schemes:
        crit = s.eligibility_criteria_json or {}
        allowed_types = crit.get("claim_types", ["IFR", "CR", "CFR"])

        status = "Not Applicable"
        score = 20.0
        reason = f"Not tailored to {claim.claim_type} claims."
        missing_info: list[str] = []
        priority = "Low"
        next_step = s.application_procedure or "Verify with District Nodal Officer."

        if claim.claim_type in allowed_types:
            if s.scheme_code == "MGNREGA-FRA-LAND":
                if is_approved and has_land_or_cultivation:
                    status = "Eligible"
                    score = 94.0
                    reason = "Approved IFR patta with land/cultivation area recorded qualifies for individual MGNREGA land development works."
                    priority = "High"
                elif is_active_or_pending:
                    status = "Potentially Eligible"
                    score = 68.0
                    reason = "Eligible upon title/patta issuance under FRA; prepare MGNREGA Labour Budget demand post-approval."
                    missing_info.append("Approved FRA Patta / RoR copy")
                    priority = "Medium"
            elif s.scheme_code == "PM-KISAN-FRA":
                if is_approved and has_land_or_cultivation:
                    status = "Eligible"
                    score = 92.0
                    reason = "Cultivable land recorded under approved IFR patta qualifies for PM-KISAN DBT."
                    priority = "High"
                elif is_active_or_pending:
                    status = "Needs Info"
                    score = 55.0
                    reason = "Requires approved IFR Title Deed & survey/RoR entry before PM-KISAN registration."
                    missing_info.extend(["Approved IFR Patta", "Revenue RoR / Survey No."])
                    priority = "Medium"
            elif s.scheme_code == "DAJGUA-FRA-CELL":
                status = "Eligible"
                score = 96.0 if claim.claim_type == "CFR" or claim.claim_status != "approved" else 85.0
                reason = (
                    "Active District/State FRA Cell support applies to claim processing, GPS demarcation, and CFRMP convergence under DA-JGUA."
                )
                priority = "High"
            elif s.scheme_code == "TRIFED-VDVK-MSP":
                if claim.claim_type in ("CR", "CFR") and is_approved:
                    status = "Eligible"
                    score = 90.0
                    reason = "Approved CR/CFR claim supports MFP ownership and VDVK value-addition cluster grants."
                    priority = "High"
                elif claim.claim_type in ("CR", "CFR"):
                    status = "Potentially Eligible"
                    score = 72.0
                    reason = "Qualifies for VDVK / MFP MSP support once CR/CFR claim is approved by DLC."
                    missing_info.append("DLC Community Rights Approval")
                    priority = "Medium"
            elif s.scheme_code in ("JJM-HAR-GHAR-JAL", "PMGSY-JANMAN-ROADS"):
                status = "Potentially Eligible"
                score = 78.0
                reason = "Village/habitation infrastructure scheme applicable to FRA habitations & fringe villages (check village water/road status)."
                missing_info.append("Village Habitation Infrastructure Gap Verification")
                priority = "Medium"
            elif s.scheme_code == "EMRS-TRIBAL-EDUCATION":
                if claim.claimant_category in ("FDST", "PVTG"):
                    status = "Eligible"
                    score = 86.0
                    reason = "FDST/PVTG household children qualify for EMRS / MoTA residential scholarships."
                    priority = "Medium"
                else:
                    status = "Not Applicable"
                    score = 15.0
                    reason = "ST/PVTG category required for EMRS & MoTA ST scholarship schemes."
            elif s.scheme_code == "NRLM-SHG-LIVELIHOOD":
                status = "Eligible" if is_approved else "Potentially Eligible"
                score = 82.0 if is_approved else 65.0
                reason = "Forest-dependent claimant households can enroll in SRLM women SHGs for livelihood credit."
                priority = "Medium"
            elif s.scheme_code == "PMMSY-FISHERIES":
                if claim.claim_type in ("CR", "CFR"):
                    status = "Potentially Eligible"
                    score = 70.0
                    reason = "Community water-body access under Sec 3(1)(b)-(d) unlocks PMMSY aquaculture subsidies."
                    missing_info.append("Water Body Inventory / Cooperative Resolution")
                    priority = "Medium"
            elif s.scheme_code == "NLM-LIVESTOCK":
                status = "Potentially Eligible"
                score = 67.0
                reason = "Eligible for DA-JGUA small ruminant/poultry convergence via Block Veterinary Officer."
                missing_info.append("Household Livestock Unit Proposal")
                priority = "Low"

        if persist and status != "Not Applicable":
            db.add(
                SchemeRecommendation(
                    claim_id=claim.id,
                    village_id=claim.village_id,
                    scheme_id=s.id,
                    eligibility_status=status,
                    match_score=score,
                    reason=reason,
                    missing_info_json=missing_info,
                    required_documents_json=s.required_documents_json,
                    priority=priority,
                    next_step=next_step,
                )
            )

        results.append({
            "scheme_id": s.id,
            "scheme_code": s.scheme_code,
            "scheme_name": s.name,
            "ministry": s.ministry,
            "department": s.department,
            "beneficiary_category": s.beneficiary_category,
            "eligibility_status": status,
            "match_score": score,
            "reason": reason,
            "missing_info": missing_info,
            "required_documents": s.required_documents_json or [],
            "benefits": s.benefits,
            "priority": priority,
            "next_step": next_step,
        })

    if persist:
        db.flush()
    return sorted(results, key=lambda x: x["match_score"], reverse=True)


def match_schemes_for_village(db: Session, village: Village | None, district_name: str | None = None) -> list[dict[str, Any]]:
    """Aggregate scheme applicability for a village or district context."""
    schemes = db.query(GovernmentScheme).filter(GovernmentScheme.is_active.is_(True)).order_by(GovernmentScheme.id.asc()).all()
    out: list[dict[str, Any]] = []
    for s in schemes:
        status = "Potentially Eligible"
        reason = f"Available for convergence in {village.name if village else (district_name or 'FRA districts')}."
        score = 75.0
        if s.scheme_code == "DAJGUA-FRA-CELL":
            status = "Eligible"
            score = 92.0
            reason = "District FRA Cell & CFRMP interventions apply to all FRA-potential villages."
        elif s.scheme_code == "JJM-HAR-GHAR-JAL":
            status = "Eligible"
            score = 88.0
            reason = "Rural habitation drinking water saturation prioritized under JJM."
        elif village and village.water_body_area_ha and float(village.water_body_area_ha) > 0 and s.scheme_code == "PMMSY-FISHERIES":
            status = "Eligible"
            score = 89.0
            reason = f"Village water body area ({float(village.water_body_area_ha):.2f} ha) supports PMMSY convergence."
        elif village and village.agricultural_land_ha and float(village.agricultural_land_ha) > 0 and s.scheme_code in ("MGNREGA-FRA-LAND", "PM-KISAN-FRA"):
            status = "Eligible"
            score = 90.0
            reason = f"Recorded agricultural area ({float(village.agricultural_land_ha):.2f} ha) supports farmer & patta land works."

        out.append({
            "scheme_id": s.id,
            "scheme_code": s.scheme_code,
            "scheme_name": s.name,
            "ministry": s.ministry,
            "department": s.department,
            "beneficiary_category": s.beneficiary_category,
            "eligibility_status": status,
            "match_score": score,
            "reason": reason,
            "required_documents": s.required_documents_json or [],
            "benefits": s.benefits,
            "next_step": s.application_procedure,
        })
    return sorted(out, key=lambda x: x["match_score"], reverse=True)
