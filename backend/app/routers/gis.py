from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.core.security import WRITE_ROLES, get_optional_user, record_audit_log, require_roles
from app.db import get_db
from app.models import Block, District, FraClaim, GisFeature, State, User, Village
from app.schemas import MeasureRequest
from app.services.gis_service import get_geojson_layer, get_geographic_bounds, measure_spatial_geometry

router = APIRouter(tags=["gis"])

LAYER_CATALOG = [
    {"id": "states", "label": "State Boundaries / Centroids", "group": "Administrative"},
    {"id": "districts", "label": "District Boundaries / Centroids", "group": "Administrative"},
    {"id": "blocks", "label": "Block Boundaries / Centroids", "group": "Administrative"},
    {"id": "villages", "label": "Village Boundaries / Centroids", "group": "Administrative"},
    {"id": "claims_ifr", "label": "IFR Claims (Form-A)", "group": "FRA Claims"},
    {"id": "claims_cr", "label": "CR Claims (Form-B)", "group": "FRA Claims"},
    {"id": "claims_cfr", "label": "CFR Claims (Form-C)", "group": "FRA Claims"},
    {"id": "forest_cover", "label": "Forest Cover", "group": "Land & Assets"},
    {"id": "agriculture", "label": "Agricultural Land", "group": "Land & Assets"},
    {"id": "water_body", "label": "Water Bodies", "group": "Land & Assets"},
    {"id": "settlement", "label": "Settlements", "group": "Land & Assets"},
    {"id": "lulc", "label": "Land Use / Land Cover (LULC)", "group": "Land & Assets"},
    {"id": "road_infrastructure", "label": "Road & Infrastructure", "group": "Infrastructure"},
    {"id": "elevation_sample", "label": "Elevation Samples", "group": "Terrain"},
]


@router.get("/api/gis/boundary")
def get_scope_boundary(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    block_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return the bounding box, center, recommended zoom, and boundary GeoJSON for the active geographic scope."""
    return get_geographic_bounds(
        db=db,
        state_id=state_id,
        district_id=district_id,
        block_id=block_id,
        village_id=village_id,
    )


@router.get("/api/gis/layers")
def list_gis_layers(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return metadata and real database feature counts for every GIS layer."""
    counts = {
        "states": db.query(State).filter(State.centroid_lat.isnot(None)).count(),
        "districts": db.query(District).count(),
        "blocks": db.query(Block).count(),
        "villages": db.query(Village).count(),
        "claims": db.query(FraClaim).count(),
        "claims_ifr": db.query(FraClaim).filter(FraClaim.claim_type == "IFR").count(),
        "claims_cr": db.query(FraClaim).filter(FraClaim.claim_type == "CR").count(),
        "claims_cfr": db.query(FraClaim).filter(FraClaim.claim_type == "CFR").count(),
    }
    gis_counts = (
        db.query(GisFeature.feature_type, func.count(GisFeature.id))
        .group_by(GisFeature.feature_type)
        .all()
    )
    for ftype, cnt in gis_counts:
        counts[ftype] = int(cnt)

    # Check if polygon boundaries exist for admin layers
    poly_counts = db.execute(
        text("""
            SELECT
                (SELECT COUNT(*) FROM districts WHERE boundary IS NOT NULL) AS dist_poly,
                (SELECT COUNT(*) FROM blocks WHERE boundary IS NOT NULL) AS block_poly,
                (SELECT COUNT(*) FROM villages WHERE boundary IS NOT NULL) AS village_poly
        """)
    ).mappings().first()

    items = []
    for meta in LAYER_CATALOG:
        lid = meta["id"]
        cnt = counts.get(lid, 0)
        geom_note = "verified"
        if lid == "districts" and (poly_counts["dist_poly"] or 0) == 0 and cnt > 0:
            geom_note = "centroids_only_polygons_unavailable"
        elif lid == "blocks" and (poly_counts["block_poly"] or 0) == 0 and cnt > 0:
            geom_note = "centroids_only_polygons_unavailable"
        elif lid == "villages" and (poly_counts["village_poly"] or 0) == 0:
            geom_note = "empty_awaiting_upload" if cnt == 0 else "centroids_only_polygons_unavailable"
        elif cnt == 0:
            geom_note = "unavailable_empty"

        items.append({
            **meta,
            "feature_count": cnt,
            "availability": geom_note,
        })

    return {"items": items, "counts": counts}


@router.get("/api/gis/layers/{layer}")
def get_gis_layer(
    layer: str,
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    block_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    claim_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    return get_geojson_layer(
        db,
        layer=layer,
        state_id=state_id,
        district_id=district_id,
        block_id=block_id,
        village_id=village_id,
        claim_type=claim_type,
        status=status,
    )


@router.get("/api/map/districts")
def map_districts_alias(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_geojson_layer(db, layer="districts", state_id=state_id, district_id=district_id)


@router.get("/api/map/claims")
def map_claims_alias(
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    block_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    claim_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_geojson_layer(
        db,
        layer="claims",
        state_id=state_id,
        district_id=district_id,
        block_id=block_id,
        village_id=village_id,
        claim_type=claim_type,
        status=status,
    )


@router.post("/api/gis/measure")
def measure_geometry(payload: MeasureRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return measure_spatial_geometry(db, coordinates=payload.coordinates, mode=payload.mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid spatial geometry: {exc}")


@router.post("/api/gis/elevation-profile")
def elevation_profile(
    coordinates: list[list[float]] = Body(..., embed=True),
    village_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return real verified elevation samples from gis_features / villages along or near transect, or explicit unavailability."""
    if len(coordinates) < 2:
        raise HTTPException(status_code=400, detail="Elevation profile requires at least 2 coordinates.")

    dist_res = measure_spatial_geometry(db, coordinates=coordinates, mode="distance")
    samples = (
        db.query(GisFeature)
        .filter(GisFeature.feature_type == "elevation_sample", GisFeature.elevation_m.isnot(None))
    )
    if village_id:
        samples = samples.filter(GisFeature.village_id == village_id)
    elif district_id:
        samples = samples.filter(GisFeature.district_id == district_id)
    rows = samples.order_by(GisFeature.id.asc()).limit(50).all()

    if rows:
        return {
            "available": True,
            "source": "verified_elevation_samples",
            "distance_km": dist_res["distance_km"],
            "points": [
                {"name": r.name or f"Pt {idx + 1}", "elevation_m": float(r.elevation_m)}
                for idx, r in enumerate(rows)
            ],
        }

    if village_id:
        v = db.query(Village).filter(Village.id == village_id).first()
        if v and (v.elevation_min_m is not None or v.elevation_mean_m is not None or v.elevation_max_m is not None):
            return {
                "available": True,
                "source": "village_elevation_summary",
                "distance_km": dist_res["distance_km"],
                "points": [
                    {"name": "Min", "elevation_m": float(v.elevation_min_m or 0)},
                    {"name": "Mean", "elevation_m": float(v.elevation_mean_m or 0)},
                    {"name": "Max", "elevation_m": float(v.elevation_max_m or 0)},
                ],
            }

    return {
        "available": False,
        "source": "no_dem_imported",
        "distance_km": dist_res["distance_km"],
        "points": [],
        "message": "No verified DEM or elevation samples imported for this area yet.",
    }


@router.post("/api/gis/features", status_code=201)
def upload_geojson_features(
    payload: dict[str, Any] = Body(...),
    feature_type: str = Query(...),
    state_id: int | None = Query(default=None),
    district_id: int | None = Query(default=None),
    block_id: int | None = Query(default=None),
    village_id: int | None = Query(default=None),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    """Import verified GeoJSON Feature or FeatureCollection into PostGIS gis_features table."""
    if payload.get("type") == "FeatureCollection":
        feats = payload.get("features") or []
    elif payload.get("type") == "Feature":
        feats = [payload]
    else:
        raise HTTPException(status_code=400, detail="Payload must be GeoJSON Feature or FeatureCollection.")

    inserted_ids: list[int] = []
    for feat in feats[:200]:
        geom = feat.get("geometry")
        if not geom:
            continue
        props = feat.get("properties") or {}
        geom_json = json.dumps(geom)
        row = db.execute(
            text("""
                INSERT INTO gis_features
                    (feature_type, name, state_id, district_id, block_id, village_id, area_ha, elevation_m, properties_json, geom, data_origin)
                VALUES
                    (:feature_type, :name, :state_id, :district_id, :block_id, :village_id, :area_ha, :elevation_m, CAST(:props AS jsonb), ST_SetSRID(ST_GeomFromGeoJSON(:geom_json), 4326), 'gis_upload')
                RETURNING id
            """),
            {
                "feature_type": feature_type,
                "name": props.get("name"),
                "state_id": state_id,
                "district_id": district_id,
                "block_id": block_id,
                "village_id": village_id,
                "area_ha": props.get("area_ha"),
                "elevation_m": props.get("elevation_m"),
                "props": json.dumps(props),
                "geom_json": geom_json,
            },
        ).first()
        if row:
            inserted_ids.append(int(row[0]))

    record_audit_log(
        db,
        user=current_user,
        action="upload_gis_features",
        entity_type="gis_feature",
        entity_id=",".join(str(x) for x in inserted_ids[:10]),
        details={"feature_type": feature_type, "inserted": len(inserted_ids)},
        request=request,
    )
    db.commit()
    return {"inserted_count": len(inserted_ids), "ids": inserted_ids}
