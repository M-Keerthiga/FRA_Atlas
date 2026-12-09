from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_optional_user
from app.db import get_db
from app.models import (
    AuditLog,
    Community,
    DataSource,
    District,
    DistrictFactSheet,
    DocumentRecord,
    FraClaim,
    FraRuleDefinition,
    FraStatistics,
    GovernmentScheme,
    MprStateReport,
    SchemeRecommendation,
    State,
    TaskItem,
    User,
    Village,
)

router = APIRouter(tags=["analytics", "guidance"])


@router.get("/api/dashboard/summary")
def dashboard_summary(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Return integrated national MoTA MPR July 2025 metrics, Odisha district fact sheets, and live FRA workflow counts."""
    total_mpr = db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(True)).first()
    selected_state = db.query(State).filter(State.id == state_id).first() if state_id else None
    state_mpr = (
        db.query(MprStateReport)
        .filter(MprStateReport.state_id == state_id, MprStateReport.is_total_row.is_(False))
        .first()
        if state_id
        else None
    )
    selected_district = db.query(District).filter(District.id == district_id).first() if district_id else None
    fact_sheet = (
        db.query(DistrictFactSheet).filter(DistrictFactSheet.district_id == district_id).first()
        if district_id
        else None
    )
    selected_village = db.query(Village).filter(Village.id == village_id).first() if village_id else None

    cq = db.query(FraClaim)
    if state_id:
        cq = cq.filter(FraClaim.state_id == state_id)
    if district_id:
        cq = cq.filter(FraClaim.district_id == district_id)
    if village_id:
        cq = cq.filter(FraClaim.village_id == village_id)

    live_total = cq.count()
    live_approved = cq.filter(FraClaim.claim_status == "approved").count()
    live_rejected = cq.filter(FraClaim.claim_status == "rejected").count()
    live_pending = cq.filter(~FraClaim.claim_status.in_(["approved", "rejected"])).count()
    live_high_priority = cq.filter(FraClaim.priority_category == "High").count()

    # Primary KPI source depends on geographic selection (never inventing values)
    mpr_ref = state_mpr or total_mpr
    mpr_block = None
    if mpr_ref:
        mpr_block = {
            "scope": selected_state.name if state_mpr and selected_state else "All-India (MoTA MPR 31.07.2025)",
            "reporting_period": mpr_ref.reporting_period,
            "ifr_claims_received": mpr_ref.ifr_claims_received,
            "cr_claims_received": mpr_ref.cr_claims_received,
            "total_claims_received": mpr_ref.total_claims_received,
            "ifr_titles_distributed": mpr_ref.ifr_titles_distributed,
            "cr_titles_distributed": mpr_ref.cr_titles_distributed,
            "total_titles_distributed": mpr_ref.total_titles_distributed,
            "total_rejected": mpr_ref.total_rejected,
            "total_land_ha": float(mpr_ref.total_land_ha) if mpr_ref.total_land_ha is not None else None,
            "pct_disposed": float(mpr_ref.pct_disposed) if mpr_ref.pct_disposed is not None else None,
            "pct_titles_distributed": float(mpr_ref.pct_titles_distributed) if mpr_ref.pct_titles_distributed is not None else None,
            "is_lwe_state": bool(mpr_ref.is_lwe_state),
            "remarks": mpr_ref.remarks,
        }

    district_block = None
    if fact_sheet and selected_district:
        district_block = {
            "district_id": selected_district.id,
            "name": selected_district.name,
            "blocks_count": fact_sheet.blocks_count,
            "gps_count": fact_sheet.gps_count,
            "total_villages": fact_sheet.total_villages,
            "inhabited_villages": fact_sheet.inhabited_villages,
            "fra_potential_villages": fact_sheet.fra_potential_villages,
            "total_forest_area_sqkm": float(fact_sheet.total_forest_area_sqkm) if fact_sheet.total_forest_area_sqkm is not None else None,
            "potential_fra_area_sqkm": float(fact_sheet.potential_fra_area_sqkm) if fact_sheet.potential_fra_area_sqkm is not None else None,
            "potential_ifr_sqkm": float(fact_sheet.potential_ifr_sqkm) if fact_sheet.potential_ifr_sqkm is not None else None,
            "potential_cfr_sqkm": float(fact_sheet.potential_cfr_sqkm) if fact_sheet.potential_cfr_sqkm is not None else None,
            "is_lwe": bool(selected_district.is_lwe),
        }

    village_block = None
    if selected_village:
        village_block = {
            "village_id": selected_village.id,
            "name": selected_village.name,
            "lgd_code": selected_village.lgd_code,
            "population": selected_village.population,
            "st_population": selected_village.st_population,
            "households": selected_village.households,
            "forest_area_ha": float(selected_village.forest_area_ha) if selected_village.forest_area_ha is not None else None,
            "agricultural_land_ha": float(selected_village.agricultural_land_ha) if selected_village.agricultural_land_ha is not None else None,
            "built_up_area_ha": float(selected_village.built_up_area_ha) if selected_village.built_up_area_ha is not None else None,
            "water_body_area_ha": float(selected_village.water_body_area_ha) if selected_village.water_body_area_ha is not None else None,
            "other_area_ha": float(selected_village.other_area_ha) if selected_village.other_area_ha is not None else None,
            "is_forest_village": selected_village.is_forest_village,
            "is_fra_potential": selected_village.is_fra_potential,
        }

    return {
        "mpr_summary": mpr_block,
        "district_fact_sheet": district_block,
        "village_profile": village_block,
        "live_claims": {
            "total": live_total,
            "approved": live_approved,
            "pending": live_pending,
            "rejected": live_rejected,
            "high_priority": live_high_priority,
        },
        "registry_counts": {
            "states": db.query(State).count(),
            "districts": db.query(District).count(),
            "villages": db.query(Village).count(),
            "communities": db.query(Community).count(),
            "documents": db.query(DocumentRecord).count(),
            "schemes": db.query(GovernmentScheme).filter(GovernmentScheme.is_active.is_(True)).count(),
            "tasks_open": db.query(TaskItem).filter(TaskItem.status.in_(["pending", "in_progress"])).count(),
            "rules": db.query(FraRuleDefinition).filter(FraRuleDefinition.is_active.is_(True)).count(),
        },
    }


@router.get("/api/mpr/states")
def list_mpr_states(
    lwe_only: bool = Query(default=False),
    include_total: bool = Query(default=True),
    state_id: int | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(MprStateReport)
    if lwe_only:
        q = q.filter(MprStateReport.is_lwe_state.is_(True))
    if not include_total:
        q = q.filter(MprStateReport.is_total_row.is_(False))
    if state_id:
        q = q.filter(MprStateReport.state_id == state_id)
    if search:
        q = q.filter(MprStateReport.state_name_reported.ilike(f"%{search.strip()}%"))

    rows = q.order_by(MprStateReport.is_total_row.asc(), MprStateReport.serial_no.asc(), MprStateReport.id.asc()).all()
    items = [
        {
            "id": r.id,
            "state_id": r.state_id,
            "serial_no": r.serial_no,
            "state_name": r.state_name_reported,
            "reporting_period": r.reporting_period,
            "annexure_ref": r.annexure_ref,
            "ifr_claims_received": r.ifr_claims_received,
            "cr_claims_received": r.cr_claims_received,
            "total_claims_received": r.total_claims_received,
            "ifr_titles_distributed": r.ifr_titles_distributed,
            "cr_titles_distributed": r.cr_titles_distributed,
            "total_titles_distributed": r.total_titles_distributed,
            "total_rejected": r.total_rejected,
            "total_disposed": r.total_disposed,
            "total_land_ha": float(r.total_land_ha) if r.total_land_ha is not None else None,
            "pct_disposed": float(r.pct_disposed) if r.pct_disposed is not None else None,
            "pct_titles_distributed": float(r.pct_titles_distributed) if r.pct_titles_distributed is not None else None,
            "nodal_officer_appointed": r.nodal_officer_appointed,
            "sdlc_formed": r.sdlc_formed,
            "dlc_formed": r.dlc_formed,
            "slmc_formed": r.slmc_formed,
            "is_lwe_state": r.is_lwe_state,
            "is_total_row": r.is_total_row,
            "remarks": r.remarks,
        }
        for r in rows
    ]
    return {"items": items, "count": len(items)}


@router.get("/api/statistics")
def list_statistics(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(FraStatistics)
    if state_id:
        q = q.filter(FraStatistics.state_id == state_id)
    if district_id:
        q = q.filter(FraStatistics.district_id == district_id)
    rows = q.order_by(FraStatistics.id.asc()).all()
    items = [
        {
            "id": r.id,
            "state_id": r.state_id,
            "district_id": r.district_id,
            "report_date": r.report_date.isoformat() if r.report_date else None,
            "claims_received": r.claims_received,
            "claims_approved": r.claims_approved,
            "claims_pending": r.claims_pending,
            "claims_rejected": r.claims_rejected,
            "ifr_claims": r.ifr_claims,
            "cr_claims": r.cr_claims,
            "cfr_claims": r.cfr_claims,
            "forest_area_ha": float(r.forest_area_ha) if r.forest_area_ha is not None else None,
            "agricultural_land_ha": float(r.agricultural_land_ha) if r.agricultural_land_ha is not None else None,
            "source_row_reference": r.source_row_reference,
        }
        for r in rows
    ]
    return {"items": items, "count": len(items)}


@router.get("/api/statistics/trends")
def statistics_trends(
    state_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return top states by claims/titles from verified MPR July 2025 plus Odisha fact sheet breakdown."""
    q = db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(False))
    if state_id:
        q = q.filter(MprStateReport.state_id == state_id)
    rows = q.order_by(MprStateReport.total_claims_received.desc().nullslast()).limit(12).all()
    items = [
        {
            "name": r.state_name_reported,
            "received": r.total_claims_received or 0,
            "titles": r.total_titles_distributed or 0,
            "rejected": r.total_rejected or 0,
            "pct_titles": float(r.pct_titles_distributed) if r.pct_titles_distributed is not None else 0.0,
        }
        for r in rows
    ]
    return {"items": items, "count": len(items), "source": "MoTA MPR July 2025"}


@router.get("/api/analytics/overview")
def analytics_overview(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Structured chart datasets for the Atlas bottom analytics strip and Analytics module."""
    mpr_q = db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(False))
    if state_id:
        mpr_q = mpr_q.filter(MprStateReport.state_id == state_id)
    top_mpr = mpr_q.order_by(MprStateReport.total_claims_received.desc().nullslast()).limit(10).all()

    top_states_chart = [
        {
            "name": r.state_name_reported,
            "ifr_titles": r.ifr_titles_distributed or 0,
            "cr_titles": r.cr_titles_distributed or 0,
            "total_titles": r.total_titles_distributed or 0,
            "total_received": r.total_claims_received or 0,
            "rejected": r.total_rejected or 0,
            "pct_titles": float(r.pct_titles_distributed) if r.pct_titles_distributed is not None else 0.0,
        }
        for r in top_mpr
    ]

    # Live FraClaim distributions
    cq = db.query(FraClaim)
    if state_id:
        cq = cq.filter(FraClaim.state_id == state_id)
    if district_id:
        cq = cq.filter(FraClaim.district_id == district_id)
    if village_id:
        cq = cq.filter(FraClaim.village_id == village_id)

    all_claims = cq.all()
    stage_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {"IFR": 0, "CR": 0, "CFR": 0}
    priority_counts: dict[str, int] = {"High": 0, "Medium": 0, "Low": 0, "Unscored": 0}
    for c in all_claims:
        stage_counts[c.processing_stage] = stage_counts.get(c.processing_stage, 0) + 1
        type_counts[c.claim_type] = type_counts.get(c.claim_type, 0) + 1
        pcat = c.priority_category if c.priority_category in priority_counts else "Unscored"
        priority_counts[pcat] += 1

    # Verified Land Use breakdown ONLY from real village/district/MPR figures
    land_use: list[dict[str, Any]] = []
    land_use_source = "unavailable"
    if village_id:
        v = db.query(Village).filter(Village.id == village_id).first()
        if v:
            parts = [
                ("Forest", float(v.forest_area_ha)) if v.forest_area_ha is not None else None,
                ("Agriculture", float(v.agricultural_land_ha)) if v.agricultural_land_ha is not None else None,
                ("Built-up", float(v.built_up_area_ha)) if v.built_up_area_ha is not None else None,
                ("Water Body", float(v.water_body_area_ha)) if v.water_body_area_ha is not None else None,
                ("Other", float(v.other_area_ha)) if v.other_area_ha is not None else None,
            ]
            land_use = [{"name": k, "value": val} for item in parts if item for k, val in [item] if val > 0]
            if land_use:
                land_use_source = f"Village {v.name} (Ha)"
    elif district_id:
        fs = db.query(DistrictFactSheet).filter(DistrictFactSheet.district_id == district_id).first()
        if fs and fs.total_forest_area_sqkm is not None:
            total_f = float(fs.total_forest_area_sqkm)
            pot_ifr = float(fs.potential_ifr_sqkm or 0)
            pot_cfr = float(fs.potential_cfr_sqkm or 0)
            rem = max(total_f - pot_ifr - pot_cfr, 0.0)
            land_use = [
                {"name": "Potential IFR (sq.km)", "value": round(pot_ifr, 2)},
                {"name": "Potential CFR (sq.km)", "value": round(pot_cfr, 2)},
                {"name": "Remaining Forest Area (sq.km)", "value": round(rem, 2)},
            ]
            land_use_source = "Odisha FRA Atlas District Fact Sheet (sq.km)"

    # Odisha district fact sheets for comparative chart
    fs_rows = (
        db.query(DistrictFactSheet, District)
        .join(District, District.id == DistrictFactSheet.district_id)
        .all()
    )
    district_fact_comparison = [
        {
            "district": d.name,
            "district_id": d.id,
            "total_villages": fs.total_villages or 0,
            "fra_potential_villages": fs.fra_potential_villages or 0,
            "forest_sqkm": float(fs.total_forest_area_sqkm or 0),
            "potential_fra_sqkm": float(fs.potential_fra_area_sqkm or 0),
            "potential_ifr_sqkm": float(fs.potential_ifr_sqkm or 0),
            "potential_cfr_sqkm": float(fs.potential_cfr_sqkm or 0),
        }
        for fs, d in fs_rows
    ]

    recent_logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(10).all()
    recent_activities = [
        {
            "id": a.id,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "username": a.username or "system",
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in recent_logs
    ]

    return {
        "top_states": top_states_chart,
        "claims_by_stage": [{"stage": k, "count": v} for k, v in stage_counts.items()],
        "claims_by_type": [{"type": k, "count": v} for k, v in type_counts.items()],
        "claims_by_priority": [{"priority": k, "count": v} for k, v in priority_counts.items()],
        "land_use": {"available": len(land_use) > 0, "source": land_use_source, "items": land_use},
        "district_fact_comparison": district_fact_comparison,
        "recent_activities": recent_activities,
        "live_claims_total": len(all_claims),
    }


@router.get("/api/data-sources")
def list_data_sources(db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = db.query(DataSource).order_by(DataSource.id.asc()).all()
    return {
        "items": [
            {
                "id": d.id,
                "title": d.title,
                "publisher": d.publisher,
                "source_url": d.source_url,
                "publication_date": d.publication_date.isoformat() if d.publication_date else None,
                "reporting_period": d.reporting_period,
                "notes": d.notes,
                "verified": d.verified,
            }
            for d in rows
        ],
        "count": len(rows),
    }


@router.get("/api/guidance")
def get_fra_guidance(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return authoritative FRA 2006 Act, Amendment Rules 2012, and DA-JGUA 2024 operational guidance."""
    rules = db.query(FraRuleDefinition).filter(FraRuleDefinition.is_active.is_(True)).order_by(FraRuleDefinition.id.asc()).all()
    schemes_count = db.query(GovernmentScheme).filter(GovernmentScheme.is_active.is_(True)).count()
    return {
        "statutes": [
            {
                "code": "FRA-2006",
                "title": "The Scheduled Tribes and Other Traditional Forest Dwellers (Recognition of Forest Rights) Act, 2006",
                "key_provisions": [
                    "Section 3(1)(a): Individual Forest Rights (IFR) to hold and live in forest land under individual/common occupation for habitation or self-cultivation (up to 4 hectares per Sec 4(6)).",
                    "Section 3(1)(b)-(i): Community Rights (CR) including nistar, minor forest produce (MFP), grazing, water bodies, and habitat rights for PVTGs.",
                    "Section 3(1)(i): Community Forest Resource (CFR) rights to protect, regenerate, conserve, or manage any community forest resource sustainably.",
                    "Section 4(3): Cutoff date of occupation is 13 December 2005.",
                    "Section 2(o): Other Traditional Forest Dweller (OTFD) requires primary residence and dependence for at least 3 generations (75 years) prior to 13.12.2005.",
                ],
            },
            {
                "code": "FRA-RULES-2012",
                "title": "Forest Rights Amendment Rules, 2008 & 2012 (Form-A, Form-B, Form-C)",
                "key_provisions": [
                    "Three-tier statutory verification: Gram Sabha / Forest Rights Committee (FRC) -> Sub-Divisional Level Committee (SDLC) -> District Level Committee (DLC, final decision).",
                    "Rule 12A Safeguard: No claim shall be rejected solely due to missing documents or lack of formal revenue records; the Gram Sabha/SDLC must assist in collecting physical, oral, and elder evidence.",
                    "Rule 13: Prescribes multi-source evidence including government records, elder statements, census/voter extracts, and physical occupation indicators.",
                ],
            },
            {
                "code": "DA-JGUA-2024",
                "title": "Dharti Aaba Janjatiya Gram Utkarsh Abhiyan (MoTA Operational Guidelines, 30 Oct 2024)",
                "key_provisions": [
                    "Inter-ministerial convergence across 17 line ministries and 25 interventions targeting ST-majority and PVTG habitations.",
                    "Includes FRA Title-holder convergence with PM-KISAN, MGNREGA land development, Jal Jeevan Mission, PMAY-G, Van Dhan Vikas Kendras, and FRA Cell technical support.",
                ],
            },
        ],
        "rules": [
            {
                "id": r.id,
                "rule_code": r.rule_code,
                "section_reference": r.section_reference,
                "claim_type": r.claim_type,
                "title": r.title,
                "description": r.description,
                "is_legal_requirement": r.is_legal_requirement,
            }
            for r in rules
        ],
        "active_schemes_count": schemes_count,
    }
