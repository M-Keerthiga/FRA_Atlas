from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import WRITE_ROLES, get_current_user, require_roles
from app.db import get_db
from app.models import (
    Block,
    District,
    DistrictFactSheet,
    FraClaim,
    FraStatistics,
    GramPanchayat,
    MprStateReport,
    State,
    User,
    Village,
)
from app.schemas import VillageCreateRequest

router = APIRouter(tags=["geography"])


@router.get("/api/states")
def list_states(
    fra_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from sqlalchemy import func

    states = db.query(State).order_by(State.name.asc()).all()
    mpr_by_state = {
        m.state_id: m
        for m in db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(False)).all()
        if m.state_id is not None
    }
    dist_counts = dict(db.query(District.state_id, func.count(District.id)).group_by(District.state_id).all())
    vlg_counts = dict(
        db.query(District.state_id, func.count(Village.id))
        .join(Block, Block.district_id == District.id)
        .join(Village, Village.block_id == Block.id)
        .group_by(District.state_id)
        .all()
    )
    items = []
    for s in states:
        mpr = mpr_by_state.get(s.id)
        d_cnt = int(dist_counts.get(s.id, 0))
        v_cnt = int(vlg_counts.get(s.id, 0))
        has_fra = bool((mpr and (mpr.total_claims_received or 0) > 0) or d_cnt > 0)
        if fra_only and (d_cnt == 0 or not has_fra):
            continue
        items.append({
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "lgd_code": s.lgd_code,
            "centroid_lat": s.centroid_lat,
            "centroid_lon": s.centroid_lon,
            "is_lwe": bool(mpr.is_lwe_state) if mpr else False,
            "total_claims_received": mpr.total_claims_received if mpr else None,
            "total_titles_distributed": mpr.total_titles_distributed if mpr else None,
            "pct_disposed": float(mpr.pct_disposed) if mpr and mpr.pct_disposed is not None else None,
            "remarks": mpr.remarks if mpr else None,
            "districts_count": d_cnt,
            "villages_count": v_cnt,
            "has_fra_records": has_fra,
        })
    return {"items": items, "count": len(items)}


@router.get("/api/districts")
def list_districts(
    state_id: int | None = Query(default=None),
    fra_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from sqlalchemy import func

    q = db.query(District, State).join(State, State.id == District.state_id)
    if state_id is not None:
        q = q.filter(District.state_id == state_id)
    sheets = {fs.district_id: fs for fs in db.query(DistrictFactSheet).all()}
    vlg_counts = dict(
        db.query(Block.district_id, func.count(Village.id))
        .join(Village, Village.block_id == Block.id)
        .group_by(Block.district_id)
        .all()
    )
    claim_counts = dict(db.query(FraClaim.district_id, func.count(FraClaim.id)).group_by(FraClaim.district_id).all())

    items = []
    for d, s in q.order_by(District.name.asc()).all():
        fs = sheets.get(d.id)
        v_cnt = int(vlg_counts.get(d.id, 0))
        c_cnt = int(claim_counts.get(d.id, 0))
        if fra_only and v_cnt == 0 and c_cnt == 0 and not fs:
            continue
        items.append({
            "id": d.id,
            "state_id": d.state_id,
            "state_name": s.name,
            "code": d.code,
            "name": d.name,
            "centroid_lat": d.centroid_lat,
            "centroid_lon": d.centroid_lon,
            "is_lwe": d.is_lwe,
            "forest_area_ha": float(d.forest_area_ha) if d.forest_area_ha is not None else None,
            "fra_potential_villages": d.fra_potential_villages,
            "potential_ifr_sqkm": float(d.potential_ifr_sqkm) if d.potential_ifr_sqkm is not None else None,
            "potential_cfr_sqkm": float(d.potential_cfr_sqkm) if d.potential_cfr_sqkm is not None else None,
            "villages_count": v_cnt,
            "fact_sheet": {
                "blocks_count": fs.blocks_count,
                "gps_count": fs.gps_count,
                "total_villages": fs.total_villages,
                "inhabited_villages": fs.inhabited_villages,
                "uninhabited_villages": fs.uninhabited_villages,
                "fra_potential_villages": fs.fra_potential_villages,
                "fra_non_potential_villages": fs.fra_non_potential_villages,
                "unsurveyed_villages": fs.unsurveyed_villages,
                "forest_fringe_villages": fs.forest_fringe_villages,
                "villages_with_forest_land": fs.villages_with_forest_land,
                "total_forest_area_sqkm": float(fs.total_forest_area_sqkm) if fs.total_forest_area_sqkm else None,
                "potential_fra_area_sqkm": float(fs.potential_fra_area_sqkm) if fs.potential_fra_area_sqkm else None,
            } if fs else None,
        })
    return {"items": items, "count": len(items)}


@router.get("/api/blocks")
def list_blocks(
    district_id: int | None = Query(default=None),
    state_id: int | None = Query(default=None),
    fra_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    from sqlalchemy import func

    q = db.query(Block, District).join(District, District.id == Block.district_id)
    if district_id is not None:
        q = q.filter(Block.district_id == district_id)
    if state_id is not None:
        q = q.filter(District.state_id == state_id)
    vlg_counts = dict(db.query(Village.block_id, func.count(Village.id)).group_by(Village.block_id).all())
    claim_counts = dict(db.query(FraClaim.block_id, func.count(FraClaim.id)).group_by(FraClaim.block_id).all())

    items = []
    for b, d in q.order_by(Block.name.asc()).all():
        v_cnt = int(vlg_counts.get(b.id, 0))
        c_cnt = int(claim_counts.get(b.id, 0))
        if fra_only and v_cnt == 0 and c_cnt == 0:
            continue
        items.append({
            "id": b.id,
            "district_id": b.district_id,
            "district_name": d.name,
            "name": b.name,
            "lgd_code": b.lgd_code,
            "centroid_lat": b.centroid_lat,
            "centroid_lon": b.centroid_lon,
            "villages_count": v_cnt,
        })
    return {"items": items, "count": len(items)}


@router.get("/api/gram-panchayats")
def list_gram_panchayats(
    block_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(GramPanchayat)
    if block_id is not None:
        q = q.filter(GramPanchayat.block_id == block_id)
    gps = q.order_by(GramPanchayat.name.asc()).all()
    return {
        "items": [{"id": g.id, "block_id": g.block_id, "name": g.name, "lgd_code": g.lgd_code} for g in gps],
        "count": len(gps),
    }


@router.get("/api/villages")
def list_villages(
    block_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    gram_panchayat_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(Village, Block).join(Block, Block.id == Village.block_id)
    if block_id is not None:
        q = q.filter(Village.block_id == block_id)
    if district_id is not None:
        q = q.filter(Block.district_id == district_id)
    if gram_panchayat_id is not None:
        q = q.filter(Village.gram_panchayat_id == gram_panchayat_id)
    items = [
        {
            "id": v.id,
            "block_id": v.block_id,
            "block_name": b.name,
            "gram_panchayat_id": v.gram_panchayat_id,
            "name": v.name,
            "lgd_code": v.lgd_code,
            "population": v.population,
            "st_population": v.st_population,
            "households": v.households,
            "centroid_lat": v.centroid_lat,
            "centroid_lon": v.centroid_lon,
            "forest_area_ha": float(v.forest_area_ha) if v.forest_area_ha is not None else None,
            "agricultural_land_ha": float(v.agricultural_land_ha) if v.agricultural_land_ha is not None else None,
            "built_up_area_ha": float(v.built_up_area_ha) if v.built_up_area_ha is not None else None,
            "water_body_area_ha": float(v.water_body_area_ha) if v.water_body_area_ha is not None else None,
            "other_area_ha": float(v.other_area_ha) if v.other_area_ha is not None else None,
            "is_forest_village": v.is_forest_village,
            "is_fra_potential": v.is_fra_potential,
        }
        for v, b in q.order_by(Village.name.asc()).all()
    ]
    return {"items": items, "count": len(items)}


@router.post("/api/villages", status_code=201)
def create_village(
    payload: VillageCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    blk = db.query(Block).filter(Block.id == payload.block_id).first()
    if not blk:
        raise HTTPException(status_code=404, detail="Block not found.")
    existing = db.query(Village).filter(Village.block_id == payload.block_id, Village.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(status_code=409, detail="Village with that name already exists in the block.")
    v = Village(
        block_id=payload.block_id,
        gram_panchayat_id=payload.gram_panchayat_id,
        name=payload.name.strip(),
        lgd_code=payload.lgd_code,
        population=payload.population,
        st_population=payload.st_population,
        households=payload.households,
        centroid_lat=payload.centroid_lat or blk.centroid_lat,
        centroid_lon=payload.centroid_lon or blk.centroid_lon,
        forest_area_ha=payload.forest_area_ha,
        agricultural_land_ha=payload.agricultural_land_ha,
        built_up_area_ha=payload.built_up_area_ha,
        water_body_area_ha=payload.water_body_area_ha,
        other_area_ha=payload.other_area_ha,
        is_forest_village=payload.is_forest_village,
        is_fra_potential=payload.is_fra_potential,
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return {"id": v.id, "name": v.name, "block_id": v.block_id}


@router.get("/api/locations")
def search_locations(q: str = "", db: Session = Depends(get_db)) -> dict[str, Any]:
    term = q.strip()
    if not term:
        states = db.query(State).order_by(State.name.asc()).limit(35).all()
        return {
            "items": [
                {"type": "state", "id": s.id, "name": s.name, "lat": s.centroid_lat, "lon": s.centroid_lon}
                for s in states
            ]
        }

    like = f"%{term}%"
    results: list[dict[str, Any]] = []
    for s in db.query(State).filter(State.name.ilike(like)).limit(10).all():
        results.append({"type": "state", "id": s.id, "state_id": s.id, "name": s.name, "lat": s.centroid_lat, "lon": s.centroid_lon})
    for d in db.query(District).filter(District.name.ilike(like)).limit(10).all():
        results.append({"type": "district", "id": d.id, "state_id": d.state_id, "district_id": d.id, "name": d.name, "lat": d.centroid_lat, "lon": d.centroid_lon})
    for b in db.query(Block).filter(Block.name.ilike(like)).limit(10).all():
        results.append({"type": "block", "id": b.id, "district_id": b.district_id, "block_id": b.id, "name": b.name, "lat": b.centroid_lat, "lon": b.centroid_lon})
    for v in db.query(Village).filter(Village.name.ilike(like)).limit(10).all():
        results.append({"type": "village", "id": v.id, "block_id": v.block_id, "village_id": v.id, "name": v.name, "lat": v.centroid_lat, "lon": v.centroid_lon})
    return {"items": results}


@router.get("/api/geography/overview")
def get_geography_overview(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    block_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Contextual geographic profile merging official MPR/FactSheet aggregates and digitized claims."""
    profile: dict[str, Any] = {
        "level": "national",
        "title": "All-India FRA Status (MoTA MPR 31.07.2025)",
        "data_origin": "official_mpr_july_2025",
        "metrics": {},
        "claims_summary": {},
        "land_use_ha": {},
    }

    if village_id:
        v = db.query(Village).filter(Village.id == village_id).first()
        if not v:
            raise HTTPException(status_code=404, detail="Village not found.")
        profile["level"] = "village"
        profile["title"] = v.name
        profile["data_origin"] = "village_record"
        profile["metrics"] = {
            "population": v.population,
            "st_population": v.st_population,
            "households": v.households,
            "is_forest_village": v.is_forest_village,
            "is_fra_potential": v.is_fra_potential,
            "centroid": [v.centroid_lon, v.centroid_lat],
        }
        profile["land_use_ha"] = {
            "forest": float(v.forest_area_ha) if v.forest_area_ha is not None else 0,
            "agriculture": float(v.agricultural_land_ha) if v.agricultural_land_ha is not None else 0,
            "built_up": float(v.built_up_area_ha) if v.built_up_area_ha is not None else 0,
            "water_body": float(v.water_body_area_ha) if v.water_body_area_ha is not None else 0,
            "other": float(v.other_area_ha) if v.other_area_ha is not None else 0,
        }
    elif district_id:
        d = db.query(District).filter(District.id == district_id).first()
        if not d:
            raise HTTPException(status_code=404, detail="District not found.")
        fs = db.query(DistrictFactSheet).filter(DistrictFactSheet.district_id == d.id).first()
        profile["level"] = "district"
        profile["title"] = f"{d.name} District"
        profile["data_origin"] = "official_odisha_fact_sheet" if fs else "district_record"
        if fs:
            profile["metrics"] = {
                "blocks_count": fs.blocks_count,
                "gps_count": fs.gps_count,
                "total_villages": fs.total_villages,
                "inhabited_villages": fs.inhabited_villages,
                "uninhabited_villages": fs.uninhabited_villages,
                "fra_potential_villages": fs.fra_potential_villages,
                "fra_non_potential_villages": fs.fra_non_potential_villages,
                "unsurveyed_villages": fs.unsurveyed_villages,
                "forest_fringe_villages": fs.forest_fringe_villages,
                "villages_with_forest_land": fs.villages_with_forest_land,
                "total_forest_area_sqkm": float(fs.total_forest_area_sqkm) if fs.total_forest_area_sqkm else None,
                "potential_fra_area_sqkm": float(fs.potential_fra_area_sqkm) if fs.potential_fra_area_sqkm else None,
                "potential_ifr_sqkm": float(fs.potential_ifr_sqkm) if fs.potential_ifr_sqkm else None,
                "potential_cfr_sqkm": float(fs.potential_cfr_sqkm) if fs.potential_cfr_sqkm else None,
                "is_lwe": d.is_lwe,
            }
            tot_forest_ha = float(fs.total_forest_area_sqkm or 0) * 100.0
            pot_ifr_ha = float(fs.potential_ifr_sqkm or 0) * 100.0
            pot_cfr_ha = float(fs.potential_cfr_sqkm or 0) * 100.0
            profile["land_use_ha"] = {
                "forest_total": round(tot_forest_ha, 2),
                "potential_ifr": round(pot_ifr_ha, 2),
                "potential_cfr": round(pot_cfr_ha, 2),
                "remaining_forest": round(max(0.0, tot_forest_ha - pot_ifr_ha - pot_cfr_ha), 2),
            }
    elif state_id:
        st = db.query(State).filter(State.id == state_id).first()
        if not st:
            raise HTTPException(status_code=404, detail="State not found.")
        mpr = (
            db.query(MprStateReport)
            .filter(MprStateReport.state_id == st.id, MprStateReport.is_total_row.is_(False))
            .order_by(MprStateReport.report_date.desc())
            .first()
        )
        profile["level"] = "state"
        profile["title"] = st.name
        if mpr:
            profile["metrics"] = {
                "total_claims_received": mpr.total_claims_received,
                "ifr_claims_received": mpr.ifr_claims_received,
                "cr_claims_received": mpr.cr_claims_received,
                "total_titles_distributed": mpr.total_titles_distributed,
                "ifr_titles_distributed": mpr.ifr_titles_distributed,
                "cr_titles_distributed": mpr.cr_titles_distributed,
                "total_rejected": mpr.total_rejected,
                "total_disposed": mpr.total_disposed,
                "pct_disposed": float(mpr.pct_disposed) if mpr.pct_disposed is not None else None,
                "pct_titles_distributed": float(mpr.pct_titles_distributed) if mpr.pct_titles_distributed is not None else None,
                "total_land_ha": float(mpr.total_land_ha) if mpr.total_land_ha is not None else None,
                "total_land_acres": float(mpr.total_land_acres) if mpr.total_land_acres is not None else None,
                "is_lwe": mpr.is_lwe_state,
                "remarks": mpr.remarks,
            }
            if mpr.total_land_ha is not None:
                profile["land_use_ha"] = {
                    "ifr_forest_titles_ha": float(mpr.ifr_land_ha or 0),
                    "cr_forest_titles_ha": float(mpr.cr_land_ha or 0),
                }
    else:
        tot = db.query(MprStateReport).filter(MprStateReport.is_total_row.is_(True)).first()
        if tot:
            profile["metrics"] = {
                "total_claims_received": tot.total_claims_received,
                "ifr_claims_received": tot.ifr_claims_received,
                "cr_claims_received": tot.cr_claims_received,
                "total_titles_distributed": tot.total_titles_distributed,
                "ifr_titles_distributed": tot.ifr_titles_distributed,
                "cr_titles_distributed": tot.cr_titles_distributed,
                "total_rejected": tot.total_rejected,
                "total_disposed": tot.total_disposed,
                "pct_disposed": float(tot.pct_disposed) if tot.pct_disposed is not None else None,
                "pct_titles_distributed": float(tot.pct_titles_distributed) if tot.pct_titles_distributed is not None else None,
                "total_land_ha": float(tot.total_land_ha) if tot.total_land_ha is not None else None,
                "total_land_acres": float(tot.total_land_acres) if tot.total_land_acres is not None else None,
            }
            profile["land_use_ha"] = {
                "ifr_forest_titles_ha": float(tot.ifr_land_ha or 0),
                "cr_forest_titles_ha": float(tot.cr_land_ha or 0),
            }

    # Count individual digitized/officer claims in scope
    cq = db.query(FraClaim)
    if state_id:
        cq = cq.filter(FraClaim.state_id == state_id)
    if district_id:
        cq = cq.filter(FraClaim.district_id == district_id)
    if block_id:
        cq = cq.filter(FraClaim.block_id == block_id)
    if village_id:
        cq = cq.filter(FraClaim.village_id == village_id)
    claims = cq.all()
    profile["claims_summary"] = {
        "digitized_total": len(claims),
        "ifr": sum(1 for c in claims if c.claim_type == "IFR"),
        "cr": sum(1 for c in claims if c.claim_type == "CR"),
        "cfr": sum(1 for c in claims if c.claim_type == "CFR"),
        "approved": sum(1 for c in claims if c.claim_status == "approved"),
        "rejected": sum(1 for c in claims if c.claim_status == "rejected"),
        "pending": sum(1 for c in claims if c.claim_status not in ("approved", "rejected")),
    }
    return profile
