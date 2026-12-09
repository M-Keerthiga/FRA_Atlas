from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import AiAssessment, FraClaim, FraRuleDefinition


def evaluate_claim_against_rules(db: Session, claim: FraClaim, persist: bool = True) -> dict[str, Any]:
    """
    Evaluate an FRA claim against configurable statutory rules (FRA 2006 & Rules 2008/2012).
    Never auto-approves or auto-rejects; always flags human_verification_required=True.
    Missing documents never mark a claim ineligible; they produce Missing Info + Remand advisory.
    """
    rules = (
        db.query(FraRuleDefinition)
        .filter(
            FraRuleDefinition.is_active.is_(True),
            FraRuleDefinition.claim_type.in_(["ALL", claim.claim_type]),
        )
        .order_by(FraRuleDefinition.id.asc())
        .all()
    )

    evidence = list(claim.evidence_submitted or [])
    missing_docs = list(claim.missing_documents or [])
    rule_results: list[dict[str, Any]] = []
    missing_info: list[str] = []
    procedural_issues: list[str] = []
    passed_checks = 0
    total_checks = 0

    for rule in rules:
        code = rule.rule_code
        status = "passed"
        detail = ""

        if code == "FRA-ELIG-FDST":
            if claim.claimant_category in ("FDST", "PVTG"):
                if claim.occupied_before_cutoff is True:
                    detail = "FDST/PVTG category recorded with pre-13 Dec 2005 occupation indicated."
                elif claim.occupied_before_cutoff is False:
                    status = "procedural_issue"
                    detail = "Occupation marked after 13 Dec 2005 statutory cutoff under Sec 4(3)."
                    procedural_issues.append(detail)
                else:
                    status = "needs_info"
                    detail = "Pre-13 Dec 2005 occupation confirmation needed during FRC verification."
                    missing_info.append("Pre-13 Dec 2005 occupation verification")
            else:
                status = "not_applicable"
                detail = "Claimant category is not FDST/PVTG."

        elif code == "FRA-ELIG-OTFD":
            if claim.claimant_category == "OTFD":
                if claim.occupied_before_cutoff and claim.otfd_three_generations_verified:
                    detail = "OTFD 3-generation (75-year) residence prior to 13 Dec 2005 marked verified."
                elif claim.occupied_before_cutoff is False:
                    status = "procedural_issue"
                    detail = "Sec 2(o) requires OTFD residence prior to 13 Dec 2005."
                    procedural_issues.append(detail)
                else:
                    status = "needs_info"
                    detail = "Requires verification of 3 generations (75 years) residence prior to 13 Dec 2005 under Sec 2(o)."
                    missing_info.append("OTFD 75-year / 3-generation residence proof (Rule 13)")
            else:
                status = "not_applicable"
                detail = "Not an OTFD claim."

        elif code == "FRA-IFR-OCCUPATION":
            if claim.claim_type == "IFR":
                area = float(claim.land_area_claimed_ha) if claim.land_area_claimed_ha is not None else None
                if area is None:
                    status = "needs_info"
                    detail = "Claimed IFR land area (hectares) not yet digitized/verified."
                    missing_info.append("Surveyed/GPS land area in hectares")
                elif area > 4.0:
                    status = "procedural_issue"
                    detail = f"Claimed area ({area:.2f} ha) exceeds 4.0 ha statutory ceiling under Sec 4(6). SDLC/FRC field measurement required."
                    procedural_issues.append(detail)
                else:
                    detail = f"Claimed area ({area:.2f} ha) is within 4.0 ha statutory Sec 4(6) ceiling."
            else:
                status = "not_applicable"
                detail = "Applies to IFR only."

        elif code == "FRA-CR-NISTAR":
            if claim.claim_type == "CR":
                if claim.gram_sabha_recommendation:
                    detail = f"Gram Sabha recommendation recorded ({claim.gram_sabha_recommendation})."
                else:
                    status = "needs_info"
                    detail = "Pending Gram Sabha Form-B resolution under Sec 3(1)(b)-(d)."
                    missing_info.append("Gram Sabha resolution for Community Rights")
            else:
                status = "not_applicable"
                detail = "Applies to CR only."

        elif code == "FRA-CFR-MANAGEMENT":
            if claim.claim_type == "CFR":
                if claim.boundary_verified and claim.gram_sabha_recommendation:
                    detail = "CFR community boundary and Gram Sabha resolution recorded per Sec 3(1)(i) & Sec 5."
                else:
                    status = "needs_info"
                    detail = "Requires CFR boundary map and Rule 4(1)(e) CFRMC conservation committee note."
                    missing_info.append("CFR boundary demarcation & CFRMC committee resolution")
            else:
                status = "not_applicable"
                detail = "Applies to CFR only."

        elif code == "FRA-PVTG-HABITAT":
            if claim.claimant_category == "PVTG" and claim.claim_type in ("CR", "CFR"):
                detail = "Eligible for priority PVTG habitat recognition under Sec 3(1)(e) & MoTA guidelines."
            else:
                status = "not_applicable"
                detail = "Non-PVTG community/individual claim."

        elif code == "FRA-PROC-GRAMSABHA":
            if claim.gram_sabha_recommendation or claim.processing_stage in ("sdlc", "dlc", "title_issued"):
                detail = "Gram Sabha & FRC initiation stage documented."
            else:
                status = "needs_info"
                detail = "Awaiting FRC site verification with notice to forest/revenue officials & Gram Sabha resolution (Rule 11)."
                missing_info.append("FRC Field Verification & Gram Sabha Resolution")

        elif code == "FRA-PROC-NOEVICTION":
            detail = "Statutory safeguard active under Sec 4(5): no eviction permitted while claim recognition is pending."

        elif code == "FRA-PROC-REJECTION-REASONS":
            if claim.claim_status == "rejected" and not (claim.rejection_reason and claim.rejection_reason.strip()):
                status = "procedural_issue"
                detail = "Procedural flag under Rule 12A: rejected claim lacks recorded reasoned order."
                procedural_issues.append(detail)
            elif missing_docs and claim.claim_status == "rejected":
                status = "procedural_issue"
                detail = "Rule 12A(6)/Rule 13 safeguard: missing documents alone must trigger remand to Gram Sabha, not summary rejection."
                procedural_issues.append(detail)
            else:
                detail = "No Rule 12A/13 summary-rejection anomaly detected."

        elif code == "FRA-PROC-APPEAL-60D":
            if claim.claim_status in ("rejected", "appealed"):
                detail = "60-day statutory appeal window under Sec 6(2)/6(4) applicable; ensure claimant notice was served."
            else:
                status = "not_applicable"
                detail = "Appeal provision triggers only upon adverse GS/SDLC order."

        elif code == "FRA-RULE13-EVIDENCE":
            if len(evidence) >= 2:
                detail = f"{len(evidence)} corroborating Rule 13 evidence items attached."
            elif len(evidence) == 1:
                status = "needs_info"
                detail = "Only 1 evidence item recorded; Rule 13 generally looks for at least 2 corroborating pieces (e.g. elder statement + physical/map proof)."
                missing_info.append("Second Rule 13 corroborating evidence item")
            else:
                status = "needs_info"
                detail = "No Rule 13 evidence items attached yet; FRC should assist claimant in recording oral/physical/public evidence (missing documents do NOT justify rejection)."
                missing_info.append("Rule 13 multi-source evidence items (at least 2)")

        else:
            detail = rule.description

        if status != "not_applicable":
            total_checks += 1
            if status == "passed":
                passed_checks += 1

        rule_results.append(
            {
                "rule_code": rule.rule_code,
                "section_reference": rule.section_reference,
                "title": rule.title,
                "status": status,
                "detail": detail,
            }
        )

    if missing_docs:
        for d in missing_docs:
            if d not in missing_info:
                missing_info.append(d)

    # Determine overall advisory outcome (never auto-approves or auto-rejects)
    if procedural_issues:
        overall_status = "Potential procedural issue"
    elif len(missing_info) == 0 and passed_checks >= max(1, total_checks - 1):
        overall_status = "Eligible based on available evidence"
    elif passed_checks >= 2:
        overall_status = "Potentially eligible; further verification required"
    else:
        overall_status = "Insufficient information"

    confidence = round(min(0.95, 0.45 + 0.5 * (passed_checks / max(1, total_checks))), 2)
    explanation = (
        f"Evaluated {total_checks} applicable statutory rules for {claim.claim_type} claim {claim.claim_number}: "
        f"{passed_checks} satisfied, {len(missing_info)} information items pending, "
        f"{len(procedural_issues)} procedural flags. Statutory decision rests solely with Gram Sabha/SDLC/DLC."
    )

    if persist:
        assessment = AiAssessment(
            claim_id=claim.id,
            village_id=claim.village_id,
            district_id=claim.district_id,
            assessment_type="eligibility",
            result_status=overall_status,
            score=round((passed_checks / max(1, total_checks)) * 100.0, 1),
            confidence=confidence,
            explanation=explanation,
            evidence_json={"rules": rule_results, "evidence_submitted": evidence},
            missing_info_json=missing_info,
            human_verification_required=True,
            model_version="fra-rules-engine-v1",
        )
        db.add(assessment)
        db.flush()

    return {
        "claim_id": claim.id,
        "claim_number": claim.claim_number,
        "overall_status": overall_status,
        "score": round((passed_checks / max(1, total_checks)) * 100.0, 1),
        "confidence": confidence,
        "human_verification_required": True,
        "safeguard_notice": (
            "Advisory Only: Missing documents NEVER justify automatic rejection under FRA Rule 12A/13; "
            "final authority rests with Gram Sabha / SDLC / DLC."
        ),
        "explanation": explanation,
        "missing_information": missing_info,
        "procedural_issues": procedural_issues,
        "rule_results": rule_results,
    }
