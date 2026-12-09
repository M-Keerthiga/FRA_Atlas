from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import get_optional_user
from app.db import get_db
from app.models import (
    AiAssessment,
    District,
    DistrictFactSheet,
    FraClaim,
    MprStateReport,
    SchemeRecommendation,
    State,
    User,
    Village,
)
from app.schemas import AiInsightRequest, TranslateRequest
from app.services.ai_service import ollama_service

router = APIRouter(tags=["ai"])


def _build_insight_payload(
    db: Session,
    state_id: int | None = None,
    district_id: int | None = None,
    village_id: int | None = None,
    claim_id: int | None = None,
    question: str | None = None,
) -> dict[str, Any]:
    bullets: list[dict[str, str]] = []
    context_lines: list[str] = []

    if state_id:
        st = db.query(State).filter(State.id == state_id).first()
        mpr = (
            db.query(MprStateReport)
            .filter(MprStateReport.state_id == state_id, MprStateReport.is_total_row.is_(False))
            .first()
        )
        if st:
            context_lines.append(f"State: {st.name} (Code: {st.code})")
        if mpr:
            rec = mpr.total_claims_received
            titles = mpr.total_titles_distributed
            rej = mpr.total_rejected
            pct_disp = float(mpr.pct_disposed) if mpr.pct_disposed is not None else None
            pct_tit = float(mpr.pct_titles_distributed) if mpr.pct_titles_distributed is not None else None
            context_lines.append(
                f"MoTA MPR (31.07.2025): received={rec}, titles_distributed={titles}, rejected={rej}, "
                f"pct_disposed={pct_disp}%, pct_titles_distributed={pct_tit}%."
            )
            if rec and titles is not None:
                gap = max(rec - titles - (rej or 0), 0)
                bullets.append({
                    "category": "Disposal & Backlog",
                    "severity": "high" if (pct_tit is not None and pct_tit < 45) else "medium",
                    "text": (
                        f"Official MoTA MPR reports {titles:,} titles distributed out of {rec:,} received claims "
                        f"in {st.name if st else mpr.state_name_reported} ({pct_tit:.2f}% title rate; approx. {gap:,} pending/in-process)."
                        if pct_tit is not None
                        else f"Official MoTA MPR records {rec:,} claims received and {titles:,} titles distributed."
                    ),
                })

    if district_id:
        dist = db.query(District).filter(District.id == district_id).first()
        fs = db.query(DistrictFactSheet).filter(DistrictFactSheet.district_id == district_id).first()
        if dist:
            context_lines.append(f"District: {dist.name}, LWE={dist.is_lwe}")
        if fs:
            context_lines.append(
                f"Odisha FRA Atlas Fact Sheet: blocks={fs.blocks_count}, gps={fs.gps_count}, "
                f"total_villages={fs.total_villages}, fra_potential_villages={fs.fra_potential_villages}, "
                f"total_forest_area_sqkm={fs.total_forest_area_sqkm}, potential_fra_area_sqkm={fs.potential_fra_area_sqkm}, "
                f"potential_ifr_sqkm={fs.potential_ifr_sqkm}, potential_cfr_sqkm={fs.potential_cfr_sqkm}."
            )
            bullets.append({
                "category": "District Spatial Potential",
                "severity": "medium",
                "text": (
                    f"{dist.name if dist else 'District'} has {fs.fra_potential_villages or 'NA'} FRA potential villages "
                    f"out of {fs.total_villages or 'NA'} total villages, with {fs.potential_fra_area_sqkm or 'NA'} sq.km "
                    f"potential FRA area (IFR: {fs.potential_ifr_sqkm or 'NA'} sq.km, CFR: {fs.potential_cfr_sqkm or 'NA'} sq.km)."
                ),
            })

    if village_id:
        v = db.query(Village).filter(Village.id == village_id).first()
        if v:
            context_lines.append(
                f"Village: {v.name}, population={v.population}, st_population={v.st_population}, "
                f"forest_area_ha={v.forest_area_ha}, agricultural_land_ha={v.agricultural_land_ha}."
            )
            bullets.append({
                "category": "Village Profile",
                "severity": "info",
                "text": (
                    f"Village {v.name}: population={v.population or 'Unavailable'}, ST population={v.st_population or 'Unavailable'}, "
                    f"forest area={v.forest_area_ha or 'Unavailable'} ha."
                ),
            })

    if claim_id:
        c = db.query(FraClaim).filter(FraClaim.id == claim_id).first()
        if c:
            latest_ai = (
                db.query(AiAssessment)
                .filter(AiAssessment.claim_id == claim_id)
                .order_by(AiAssessment.created_at.desc())
                .all()
            )
            schemes = (
                db.query(SchemeRecommendation)
                .filter(SchemeRecommendation.claim_id == claim_id)
                .all()
            )
            context_lines.append(
                f"Claim {c.claim_number} ({c.claim_type}): stage={c.processing_stage}, status={c.claim_status}, "
                f"category={c.claimant_category}, priority={c.priority_category} ({c.priority_score}), "
                f"missing_documents={c.missing_documents or []}."
            )
            bullets.append({
                "category": "Claim Workflow Advisory",
                "severity": "high" if (c.priority_category == "High") else "medium",
                "text": (
                    f"Claim {c.claim_number} is at stage '{c.processing_stage}' with priority "
                    f"'{c.priority_category or 'Unscored'}' (score {c.priority_score if c.priority_score is not None else 'NA'}). "
                    f"Matched schemes: {len(schemes)}; assessments logged: {len(latest_ai)}."
                ),
            })

    # Live claims count in current geographic filter
    cq = db.query(FraClaim)
    if state_id:
        cq = cq.filter(FraClaim.state_id == state_id)
    if district_id:
        cq = cq.filter(FraClaim.district_id == district_id)
    if village_id:
        cq = cq.filter(FraClaim.village_id == village_id)
    live_count = cq.count()
    pending_count = cq.filter(~FraClaim.claim_status.in_(["approved", "rejected"])).count()
    context_lines.append(f"Digitized/officer claims in DB for selected scope: total={live_count}, active_pending={pending_count}.")

    if not bullets:
        total_mpr = db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(True)).first()
        if total_mpr:
            context_lines.append(
                f"All-India MoTA MPR (31.07.2025): received={total_mpr.total_claims_received}, "
                f"titles={total_mpr.total_titles_distributed}, pct_titles={total_mpr.pct_titles_distributed}%."
            )
            bullets.append({
                "category": "National Overview",
                "severity": "info",
                "text": (
                    f"MoTA MPR (31.07.2025) reports {total_mpr.total_claims_received:,} total claims received and "
                    f"{total_mpr.total_titles_distributed:,} titles distributed nationwide "
                    f"({float(total_mpr.pct_titles_distributed):.2f}% title rate). Digitized claims in system: {live_count}."
                ),
            })

    if live_count == 0:
        bullets.append({
            "category": "Data Coverage Notice",
            "severity": "info",
            "text": (
                "No individual village-level claim records have been entered or digitized for this filter yet. "
                "Use Claims Registration or Multilingual OCR Digitization to add verified records."
            ),
        })

    context_summary = "\n".join(context_lines)
    ai_narrative = None
    model_used = "deterministic-advisory-v1"
    fallback_used = True

    if context_summary and (question or ollama_service.is_available(timeout=1.0)):
        llm_res = ollama_service.explain_insight(context_summary, question=question)
        if llm_res.get("ok") and llm_res.get("response"):
            ai_narrative = llm_res["response"]
            model_used = llm_res.get("model", settings.ollama_model)
            fallback_used = False

    return {
        "advisory_only": True,
        "human_verification_required": True,
        "statutory_safeguard": "Rule 12A/13: Missing documents require verification/assistance and are never grounds for automatic claim rejection.",
        "model": model_used,
        "fallback_used": fallback_used,
        "context_summary": context_summary,
        "narrative": ai_narrative,
        "insights": bullets,
    }


@router.get("/api/ai/status")
def ai_status() -> dict[str, Any]:
    available = ollama_service.is_available()
    return {
        "ollama_connected": available,
        "ollama_model": settings.ollama_model,
        "ollama_base_url": settings.ollama_base_url,
        "advisory_only": True,
        "human_verification_required": True,
    }


@router.post("/api/ai/insights")
def generate_ai_insights(
    payload: AiInsightRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    return _build_insight_payload(
        db,
        state_id=payload.state_id,
        district_id=payload.district_id,
        village_id=payload.village_id,
        claim_id=payload.claim_id,
        question=payload.question,
    )


@router.get("/api/insights")
def get_insights_alias(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    claim_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _build_insight_payload(db, state_id=state_id, district_id=district_id, village_id=village_id, claim_id=claim_id)


@router.post("/api/ai/translate")
def translate_text_endpoint(payload: TranslateRequest) -> dict[str, Any]:
    res = ollama_service.translate_text(payload.text, source_lang=payload.source_lang, target_lang=payload.target_lang)
    return {
        "source_lang": payload.source_lang,
        "target_lang": payload.target_lang,
        **res,
    }
