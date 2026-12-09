from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import AiAssessment, FraClaim


def compute_claim_priority(db: Session, claim: FraClaim, persist: bool = True) -> dict[str, Any]:
    """
    Explainable, auditable prioritization engine for FRA workflow facilitation.
    Strictly excludes protected identity attributes (no negative scoring on tribe/caste/religion).
    """
    today = date.today()
    app_date = claim.application_date or (claim.created_at.date() if claim.created_at else today)
    waiting_days = max(0, (today - app_date).days)

    factors: list[dict[str, Any]] = []
    total_score = 0.0

    # 1. Pending duration (0-30 pts)
    if claim.claim_status != "approved":
        wait_pts = min(30.0, round(waiting_days / 6.0, 1))
        total_score += wait_pts
        factors.append({
            "factor": "Processing Wait Time",
            "points": wait_pts,
            "max_points": 30,
            "reason": f"Claim open for {waiting_days} days since filing/entry.",
        })

    # 2. Returned for correction / Remand follow-up (0-20 pts)
    if claim.claim_status == "returned_for_correction":
        total_score += 20.0
        factors.append({
            "factor": "Remanded / Returned for Correction",
            "points": 20.0,
            "max_points": 20,
            "reason": "Requires immediate Gram Sabha / FRC field rectification per Rule 12A.",
        })
    elif claim.claim_status == "appealed":
        total_score += 25.0
        factors.append({
            "factor": "Statutory Appeal Pending (Sec 6(2)/6(4))",
            "points": 25.0,
            "max_points": 25,
            "reason": "Subject to 60-day appellate hearing & disposal timeline.",
        })

    # 3. Stage backlog facilitation (0-18 pts)
    stage_weights = {
        "frc_filed": (15.0, "Awaiting initial FRC verification & Gram Sabha site inspection."),
        "gram_sabha": (14.0, "Pending Gram Sabha resolution."),
        "sdlc": (16.0, "Pending Sub-Divisional Level Committee scrutiny."),
        "dlc": (18.0, "At final District Level Committee approval/title stage."),
        "appeal_sdlc": (18.0, "In SDLC appellate queue."),
        "appeal_dlc": (18.0, "In DLC final appellate queue."),
        "title_issued": (4.0, "Title issued; eligible for post-recognition convergence."),
    }
    st_pts, st_reason = stage_weights.get(claim.processing_stage, (10.0, "In active verification workflow."))
    total_score += st_pts
    factors.append({
        "factor": "Committee Stage Bottleneck",
        "points": st_pts,
        "max_points": 18,
        "reason": st_reason,
    })

    # 4. Missing info / Field verification support need (0-15 pts)
    missing_cnt = len(claim.missing_documents or [])
    evidence_cnt = len(claim.evidence_submitted or [])
    if missing_cnt > 0 or evidence_cnt < 2:
        info_pts = min(15.0, 6.0 + missing_cnt * 3.0)
        total_score += info_pts
        factors.append({
            "factor": "Documentation & Field Verification Facilitation",
            "points": info_pts,
            "max_points": 15,
            "reason": f"{missing_cnt} missing items & {evidence_cnt} Rule 13 evidence attached; FRC assistance recommended.",
        })
    else:
        factors.append({
            "factor": "Evidence Readiness",
            "points": 10.0,
            "max_points": 15,
            "reason": f"{evidence_cnt} Rule 13 corroborating evidence items ready for fast disposal.",
        })
        total_score += 10.0

    # 5. Community / CFR / PVTG statutory facilitation boost (positive only, max 12 pts)
    if claim.claim_type in ("CFR", "CR"):
        total_score += 10.0
        factors.append({
            "factor": "Community Rights / CFR Collective Impact",
            "points": 10.0,
            "max_points": 12,
            "reason": "Community/CFR recognition unlocks village-wide Sec 3(1)(i) & DA-JGUA CFRMP benefits.",
        })
    elif claim.claimant_category == "PVTG":
        total_score += 12.0
        factors.append({
            "factor": "PVTG Habitat Statutory Priority",
            "points": 12.0,
            "max_points": 12,
            "reason": "Section 3(1)(e) / PM-JANMAN priority facilitation for Particularly Vulnerable Tribal Group.",
        })

    computed_score = round(min(100.0, total_score), 1)
    effective_score = float(claim.priority_override_score) if claim.priority_override_score is not None else computed_score

    if effective_score >= 65.0:
        tier = "High"
    elif effective_score >= 40.0:
        tier = "Medium"
    else:
        tier = "Low"

    next_action_map = {
        "submitted": "Assign FRC member & issue field verification notice to claimant and Forest/Revenue officials.",
        "under_verification": "Complete site inspection, GPS boundary capture, and place before Gram Sabha.",
        "pending_gram_sabha": "Convene Gram Sabha quorum and pass reasoned resolution (Rule 11/12).",
        "pending_sdlc": "Place verified record before SDLC; do not reject without remand opportunity.",
        "pending_dlc": "Schedule DLC final examination and issue Patta / Record of Rights upon approval.",
        "returned_for_correction": "Remand to Gram Sabha / FRC with specific missing query list (Rule 12A(6)).",
        "appealed": "Schedule appellate hearing with opportunity of being heard (Sec 6(2)/6(4)).",
        "rejected": "Verify claimant received reasoned order & notice of 60-day appeal rights.",
        "approved": "Ensure RoR/Patta mutation in revenue records & link post-recognition schemes (MGNREGA/DA-JGUA/PM-KISAN).",
    }
    recommended_action = next_action_map.get(claim.claim_status, "Review claim file and update workflow stage.")

    if persist:
        claim.priority_score = effective_score
        claim.priority_category = tier
        claim.priority_factors_json = {
            "computed_score": computed_score,
            "override_score": claim.priority_override_score,
            "override_reason": claim.priority_override_reason,
            "factors": factors,
            "recommended_next_action": recommended_action,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
        db.add(
            AiAssessment(
                claim_id=claim.id,
                village_id=claim.village_id,
                district_id=claim.district_id,
                assessment_type="prioritization",
                result_status=tier,
                score=effective_score,
                confidence=0.92,
                explanation=recommended_action,
                evidence_json={"factors": factors},
                missing_info_json=list(claim.missing_documents or []),
                human_verification_required=True,
                model_version="explainable-weighted-priority-v1",
            )
        )
        db.flush()

    return {
        "claim_id": claim.id,
        "claim_number": claim.claim_number,
        "computed_score": computed_score,
        "effective_score": effective_score,
        "priority_category": tier,
        "is_overridden": claim.priority_override_score is not None,
        "override_reason": claim.priority_override_reason,
        "waiting_days": waiting_days,
        "factors": factors,
        "recommended_next_action": recommended_action,
    }
