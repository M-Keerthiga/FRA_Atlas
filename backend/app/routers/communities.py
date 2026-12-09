from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.security import WRITE_ROLES, get_optional_user, record_audit_log, require_roles
from app.db import get_db
from app.models import Community, District, State, User
from app.schemas import CommunityCreateRequest

router = APIRouter(tags=["communities"])


@router.get("/api/communities")
def list_communities(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    community_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    q = db.query(Community, State).join(State, State.id == Community.state_id)
    if state_id is not None:
        q = q.filter(Community.state_id == state_id)
    if district_id is not None:
        q = q.filter(Community.district_id == district_id)
    if community_type:
        q = q.filter(Community.community_type == community_type)

    rows = q.order_by(Community.id.desc()).all()
    dist_map = {d.id: d.name for d in db.query(District).all()}

    items = [
        {
            "id": c.id,
            "state_id": c.state_id,
            "state_name": s.name,
            "district_id": c.district_id,
            "district_name": dist_map.get(c.district_id) if c.district_id else None,
            "block_id": c.block_id,
            "village_id": c.village_id,
            "name": c.name,
            "community_type": c.community_type,
            "clan_name": c.clan_name,
            "households_count": c.households_count,
            "population": c.population,
            "primary_livelihood": c.primary_livelihood,
            "forest_dependence_notes": c.forest_dependence_notes,
            "cfr_area_ha": float(c.cfr_area_ha) if c.cfr_area_ha is not None else None,
            "is_pvtg": c.is_pvtg,
            "data_origin": c.data_origin,
        }
        for c, s in rows
    ]
    return {"items": items, "count": len(items)}


@router.post("/api/communities", status_code=201)
def create_community(
    payload: CommunityCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    st = db.query(State).filter(State.id == payload.state_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="State not found.")
    c = Community(
        state_id=payload.state_id,
        district_id=payload.district_id,
        block_id=payload.block_id,
        village_id=payload.village_id,
        name=payload.name.strip(),
        community_type=payload.community_type,
        clan_name=payload.clan_name,
        households_count=payload.households_count,
        population=payload.population,
        primary_livelihood=payload.primary_livelihood,
        forest_dependence_notes=payload.forest_dependence_notes,
        cfr_area_ha=payload.cfr_area_ha,
        is_pvtg=payload.is_pvtg,
        data_origin="officer_entry",
    )
    db.add(c)
    db.flush()
    record_audit_log(
        db, user=current_user, action="create_community", entity_type="community", entity_id=c.id,
        details={"name": c.name, "type": c.community_type}, request=request,
    )
    db.commit()
    db.refresh(c)
    return {"id": c.id, "name": c.name, "community_type": c.community_type}


@router.delete("/api/communities/{community_id}")
def delete_community(
    community_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer")),
) -> dict[str, str]:
    c = db.query(Community).filter(Community.id == community_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Community not found.")
    db.delete(c)
    record_audit_log(db, user=current_user, action="delete_community", entity_type="community", entity_id=community_id, request=request)
    db.commit()
    return {"status": "deleted"}
