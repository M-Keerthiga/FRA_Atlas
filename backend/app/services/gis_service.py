from __future__ import annotations

import json
import math
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Block, District, DistrictFactSheet, FraClaim, GisFeature, MprStateReport, State, Village


def get_geojson_layer(
    db: Session,
    layer: str,
    state_id: int | None = None,
    district_id: int | None = None,
    block_id: int | None = None,
    village_id: int | None = None,
    claim_type: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    """Return a clean RFC 7946 GeoJSON FeatureCollection for the requested PostGIS layer."""
    features: list[dict[str, Any]] = []

    if layer == "states":
        conds: list[str] = []
        params: dict[str, Any] = {}
        if state_id is not None:
            conds.append("s.id = :state_id")
            params["state_id"] = state_id
        where_sql = f"WHERE {' AND '.join(conds)}" if conds else ""
        sql = text(f"""
            SELECT s.id, s.name, s.code, s.centroid_lon, s.centroid_lat,
                   ST_AsGeoJSON(s.boundary) AS geom_json,
                   m.total_claims_received, m.total_titles_distributed, m.pct_disposed,
                   m.total_land_ha, m.is_lwe_state, m.remarks
            FROM states s
            LEFT JOIN mpr_state_reports m ON m.state_id = s.id AND m.is_total_row = false
            {where_sql}
        """)
        for row in db.execute(sql, params).mappings():
            geom = json.loads(row["geom_json"]) if row["geom_json"] else (
                {"type": "Point", "coordinates": [row["centroid_lon"], row["centroid_lat"]]}
                if row["centroid_lon"] is not None and row["centroid_lat"] is not None
                else None
            )
            if not geom:
                continue
            features.append({
                "type": "Feature",
                "id": row["id"],
                "geometry": geom,
                "properties": {
                    "layer": "states",
                    "state_id": row["id"],
                    "name": row["name"],
                    "code": row["code"],
                    "total_claims_received": row["total_claims_received"],
                    "total_titles_distributed": row["total_titles_distributed"],
                    "pct_disposed": float(row["pct_disposed"]) if row["pct_disposed"] is not None else None,
                    "forest_land_ha": float(row["total_land_ha"]) if row["total_land_ha"] is not None else None,
                    "is_lwe": bool(row["is_lwe_state"]) if row["is_lwe_state"] is not None else False,
                    "remarks": row["remarks"],
                },
            })

    elif layer == "districts":
        conds: list[str] = []
        params: dict[str, Any] = {}
        if state_id is not None:
            conds.append("d.state_id = :state_id")
            params["state_id"] = state_id
        if district_id is not None:
            conds.append("d.id = :district_id")
            params["district_id"] = district_id
        where_sql = f"WHERE {' AND '.join(conds)}" if conds else ""
        sql = text(f"""
            SELECT d.id, d.name, d.state_id, s.name AS state_name, d.centroid_lon, d.centroid_lat,
                   d.is_lwe, d.fra_potential_villages, d.potential_ifr_sqkm, d.potential_cfr_sqkm,
                   d.forest_area_ha, ST_AsGeoJSON(d.boundary) AS geom_json,
                   fs.total_villages, fs.gps_count, fs.blocks_count, fs.total_forest_area_sqkm,
                   fs.potential_fra_area_sqkm
            FROM districts d
            JOIN states s ON s.id = d.state_id
            LEFT JOIN district_fact_sheets fs ON fs.district_id = d.id
            {where_sql}
        """)
        for row in db.execute(sql, params).mappings():
            geom = json.loads(row["geom_json"]) if row["geom_json"] else (
                {"type": "Point", "coordinates": [row["centroid_lon"], row["centroid_lat"]]}
                if row["centroid_lon"] is not None
                else None
            )
            if not geom:
                continue
            features.append({
                "type": "Feature",
                "id": row["id"],
                "geometry": geom,
                "properties": {
                    "layer": "districts",
                    "district_id": row["id"],
                    "state_id": row["state_id"],
                    "state_name": row["state_name"],
                    "name": row["name"],
                    "is_lwe": bool(row["is_lwe"]),
                    "blocks_count": row["blocks_count"],
                    "gps_count": row["gps_count"],
                    "total_villages": row["total_villages"],
                    "fra_potential_villages": row["fra_potential_villages"],
                    "total_forest_area_sqkm": float(row["total_forest_area_sqkm"]) if row["total_forest_area_sqkm"] else None,
                    "potential_fra_area_sqkm": float(row["potential_fra_area_sqkm"]) if row["potential_fra_area_sqkm"] else None,
                    "potential_ifr_sqkm": float(row["potential_ifr_sqkm"]) if row["potential_ifr_sqkm"] else None,
                    "potential_cfr_sqkm": float(row["potential_cfr_sqkm"]) if row["potential_cfr_sqkm"] else None,
                },
            })

    elif layer == "blocks":
        conds: list[str] = []
        params: dict[str, Any] = {}
        if district_id is not None:
            conds.append("b.district_id = :district_id")
            params["district_id"] = district_id
        if state_id is not None:
            conds.append("d.state_id = :state_id")
            params["state_id"] = state_id
        if block_id is not None:
            conds.append("b.id = :block_id")
            params["block_id"] = block_id
        where_sql = f"WHERE {' AND '.join(conds)}" if conds else ""
        sql = text(f"""
            SELECT b.id, b.name, b.district_id, d.name AS district_name,
                   b.centroid_lon, b.centroid_lat,
                   ST_AsGeoJSON(b.boundary) AS geom_json
            FROM blocks b
            JOIN districts d ON d.id = b.district_id
            {where_sql}
        """)
        for row in db.execute(sql, params).mappings():
            geom = json.loads(row["geom_json"]) if row["geom_json"] else (
                {"type": "Point", "coordinates": [row["centroid_lon"], row["centroid_lat"]]}
                if row["centroid_lon"] is not None and row["centroid_lat"] is not None
                else None
            )
            if not geom:
                continue
            features.append({
                "type": "Feature",
                "id": row["id"],
                "geometry": geom,
                "properties": {
                    "layer": "blocks",
                    "block_id": row["id"],
                    "district_id": row["district_id"],
                    "district_name": row["district_name"],
                    "name": row["name"],
                },
            })

    elif layer == "villages":
        conds = []
        params = {}
        if state_id is not None:
            conds.append("d.state_id = :state_id")
            params["state_id"] = state_id
        if district_id is not None:
            conds.append("b.district_id = :district_id")
            params["district_id"] = district_id
        if block_id is not None:
            conds.append("v.block_id = :block_id")
            params["block_id"] = block_id
        if village_id is not None:
            conds.append("v.id = :village_id")
            params["village_id"] = village_id
        where_sql = f"WHERE {' AND '.join(conds)}" if conds else ""
        sql = text(f"""
            SELECT v.id, v.name, v.block_id, v.population, v.st_population, v.households,
                   v.forest_area_ha, v.agricultural_land_ha, v.water_body_area_ha,
                   v.centroid_lon, v.centroid_lat, v.is_fra_potential,
                   ST_AsGeoJSON(v.boundary) AS geom_json
            FROM villages v
            JOIN blocks b ON b.id = v.block_id
            JOIN districts d ON d.id = b.district_id
            {where_sql}
        """)
        for row in db.execute(sql, params).mappings():
            geom = json.loads(row["geom_json"]) if row["geom_json"] else (
                {"type": "Point", "coordinates": [row["centroid_lon"], row["centroid_lat"]]}
                if row["centroid_lon"] is not None
                else None
            )
            if not geom:
                continue
            features.append({
                "type": "Feature",
                "id": row["id"],
                "geometry": geom,
                "properties": {
                    "layer": "villages",
                    "village_id": row["id"],
                    "name": row["name"],
                    "population": row["population"],
                    "st_population": row["st_population"],
                    "households": row["households"],
                    "forest_area_ha": float(row["forest_area_ha"]) if row["forest_area_ha"] is not None else None,
                    "agricultural_land_ha": float(row["agricultural_land_ha"]) if row["agricultural_land_ha"] is not None else None,
                    "water_body_area_ha": float(row["water_body_area_ha"]) if row["water_body_area_ha"] is not None else None,
                },
            })

    elif layer in ("claims", "claims_ifr", "claims_cr", "claims_cfr"):
        type_filter = claim_type
        if layer == "claims_ifr":
            type_filter = "IFR"
        elif layer == "claims_cr":
            type_filter = "CR"
        elif layer == "claims_cfr":
            type_filter = "CFR"

        conds = []
        params = {}
        if state_id is not None:
            conds.append("c.state_id = :state_id")
            params["state_id"] = state_id
        if district_id is not None:
            conds.append("c.district_id = :district_id")
            params["district_id"] = district_id
        if block_id is not None:
            conds.append("c.block_id = :block_id")
            params["block_id"] = block_id
        if village_id is not None:
            conds.append("c.village_id = :village_id")
            params["village_id"] = village_id
        if type_filter is not None:
            conds.append("c.claim_type = :claim_type")
            params["claim_type"] = type_filter
        if status is not None:
            conds.append("c.claim_status = :status")
            params["status"] = status
        where_sql = f"WHERE {' AND '.join(conds)}" if conds else ""

        sql = text(f"""
            SELECT c.id, c.claim_number, c.claim_type, c.claim_status, c.processing_stage,
                   c.claimant_category, c.land_area_claimed_ha, c.priority_score, c.priority_category,
                   c.latitude, c.longitude, c.state_id, c.district_id, c.block_id, c.village_id,
                   ST_AsGeoJSON(COALESCE(c.boundary, c.location)) AS geom_json
            FROM fra_claims c
            {where_sql}
        """)
        for row in db.execute(sql, params).mappings():
            geom = json.loads(row["geom_json"]) if row["geom_json"] else (
                {"type": "Point", "coordinates": [row["longitude"], row["latitude"]]}
                if row["longitude"] is not None and row["latitude"] is not None
                else None
            )
            if not geom:
                continue
            features.append({
                "type": "Feature",
                "id": row["id"],
                "geometry": geom,
                "properties": {
                    "layer": layer,
                    "claim_id": row["id"],
                    "claim_number": row["claim_number"],
                    "claim_type": row["claim_type"],
                    "claim_status": row["claim_status"],
                    "processing_stage": row["processing_stage"],
                    "claimant_category": row["claimant_category"],
                    "land_area_claimed_ha": float(row["land_area_claimed_ha"]) if row["land_area_claimed_ha"] is not None else None,
                    "priority_score": row["priority_score"],
                    "priority_category": row["priority_category"],
                },
            })

    else:
        # Generic gis_features table layers: forest_cover, agriculture, water_body, settlement, lulc, road_infrastructure, elevation_sample
        conds = ["feature_type = :feature_type"]
        params = {"feature_type": layer}
        if state_id is not None:
            conds.append("state_id = :state_id")
            params["state_id"] = state_id
        if district_id is not None:
            conds.append("district_id = :district_id")
            params["district_id"] = district_id
        if block_id is not None:
            conds.append("block_id = :block_id")
            params["block_id"] = block_id
        if village_id is not None:
            conds.append("village_id = :village_id")
            params["village_id"] = village_id
        where_sql = f"WHERE {' AND '.join(conds)}"
        sql = text(f"""
            SELECT id, feature_type, name, state_id, district_id, block_id, village_id,
                   area_ha, elevation_m, properties_json, data_origin, ST_AsGeoJSON(geom) AS geom_json
            FROM gis_features
            {where_sql}
        """)
        for row in db.execute(sql, params).mappings():
            if not row["geom_json"]:
                continue
            props = dict(row["properties_json"] or {})
            props.update({
                "layer": layer,
                "feature_id": row["id"],
                "name": row["name"],
                "area_ha": float(row["area_ha"]) if row["area_ha"] is not None else None,
                "elevation_m": row["elevation_m"],
                "data_origin": row["data_origin"],
            })
            features.append({
                "type": "Feature",
                "id": row["id"],
                "geometry": json.loads(row["geom_json"]),
                "properties": props,
            })

    return {
        "type": "FeatureCollection",
        "layer": layer,
        "count": len(features),
        "features": features,
    }


def measure_spatial_geometry(db: Session, coordinates: list[list[float]], mode: str = "distance") -> dict[str, Any]:
    """Compute accurate geodesic distance or area in PostGIS (WGS84 spheroid)."""
    if mode == "area":
        if len(coordinates) < 3:
            raise ValueError("Polygon measurement requires at least 3 coordinates.")
        ring = list(coordinates)
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        coord_str = ", ".join(f"{float(lon)} {float(lat)}" for lon, lat in ring)
        wkt = f"POLYGON(({coord_str}))"
        row = db.execute(
            text("""
                SELECT
                    ST_Area(ST_GeogFromText(:wkt)) AS area_sqm,
                    ST_Perimeter(ST_GeogFromText(:wkt)) AS perimeter_m
            """),
            {"wkt": wkt},
        ).mappings().first()
        area_sqm = float(row["area_sqm"]) if row and row["area_sqm"] is not None else 0.0
        perim_m = float(row["perimeter_m"]) if row and row["perimeter_m"] is not None else 0.0
        return {
            "mode": "area",
            "area_sqm": round(area_sqm, 2),
            "area_ha": round(area_sqm / 10000.0, 4),
            "area_sqkm": round(area_sqm / 1_000_000.0, 4),
            "perimeter_km": round(perim_m / 1000.0, 3),
        }

    # Distance mode
    if len(coordinates) < 2:
        raise ValueError("Distance measurement requires at least 2 coordinates.")
    coord_str = ", ".join(f"{float(lon)} {float(lat)}" for lon, lat in coordinates)
    wkt = f"LINESTRING({coord_str})"
    row = db.execute(
        text("SELECT ST_Length(ST_GeogFromText(:wkt)) AS length_m"),
        {"wkt": wkt},
    ).mappings().first()
    length_m = float(row["length_m"]) if row and row["length_m"] is not None else 0.0
    return {
        "mode": "distance",
        "distance_m": round(length_m, 2),
        "distance_km": round(length_m / 1000.0, 3),
    }


def get_geographic_bounds(
    db: Session,
    state_id: int | None = None,
    district_id: int | None = None,
    block_id: int | None = None,
    village_id: int | None = None,
) -> dict[str, Any]:
    """Return bounding box [minLon, minLat, maxLon, maxLat], center [lon, lat], zoom, and GeoJSON boundary."""
    if village_id is not None:
        sql = text("""
            SELECT v.id, v.name, v.centroid_lon, v.centroid_lat,
                   ST_XMin(v.boundary) AS xmin, ST_YMin(v.boundary) AS ymin,
                   ST_XMax(v.boundary) AS xmax, ST_YMax(v.boundary) AS ymax,
                   ST_AsGeoJSON(v.boundary) AS geom_json,
                   b.name AS block_name, d.name AS district_name, s.name AS state_name
            FROM villages v
            JOIN blocks b ON b.id = v.block_id
            JOIN districts d ON d.id = b.district_id
            JOIN states s ON s.id = d.state_id
            WHERE v.id = :village_id
        """)
        row = db.execute(sql, {"village_id": village_id}).mappings().first()
        if row:
            geom = json.loads(row["geom_json"]) if row["geom_json"] else None
            clon = row["centroid_lon"] or ((row["xmin"] + row["xmax"]) / 2.0 if row["xmin"] is not None else 82.87)
            clat = row["centroid_lat"] or ((row["ymin"] + row["ymax"]) / 2.0 if row["ymin"] is not None else 18.32)
            if row["xmin"] is not None and row["ymin"] is not None:
                bbox = [float(row["xmin"]), float(row["ymin"]), float(row["xmax"]), float(row["ymax"])]
            else:
                bbox = [clon - 0.02, clat - 0.02, clon + 0.02, clat + 0.02]
            return {
                "level": "village",
                "id": row["id"],
                "name": row["name"],
                "display_name": f"{row['name']}, {row['block_name']} Block, {row['district_name']}, {row['state_name']}",
                "bbox": bbox,
                "center": [round(float(clon), 5), round(float(clat), 5)],
                "zoom": 14.5,
                "geojson": {
                    "type": "Feature",
                    "geometry": geom or {
                        "type": "Polygon",
                        "coordinates": [[
                            [bbox[0], bbox[1]], [bbox[2], bbox[1]],
                            [bbox[2], bbox[3]], [bbox[0], bbox[3]],
                            [bbox[0], bbox[1]]
                        ]]
                    },
                    "properties": {"level": "village", "id": row["id"], "name": row["name"]}
                }
            }

    if block_id is not None:
        sql = text("""
            SELECT b.id, b.name, b.centroid_lon, b.centroid_lat,
                   ST_XMin(b.boundary) AS xmin, ST_YMin(b.boundary) AS ymin,
                   ST_XMax(b.boundary) AS xmax, ST_YMax(b.boundary) AS ymax,
                   ST_AsGeoJSON(b.boundary) AS geom_json,
                   d.name AS district_name, s.name AS state_name
            FROM blocks b
            JOIN districts d ON d.id = b.district_id
            JOIN states s ON s.id = d.state_id
            WHERE b.id = :block_id
        """)
        row = db.execute(sql, {"block_id": block_id}).mappings().first()
        if row:
            geom = json.loads(row["geom_json"]) if row["geom_json"] else None
            clon = row["centroid_lon"] or ((row["xmin"] + row["xmax"]) / 2.0 if row["xmin"] is not None else 82.88)
            clat = row["centroid_lat"] or ((row["ymin"] + row["ymax"]) / 2.0 if row["ymin"] is not None else 18.33)
            if row["xmin"] is not None and row["ymin"] is not None:
                bbox = [float(row["xmin"]), float(row["ymin"]), float(row["xmax"]), float(row["ymax"])]
            else:
                bbox = [clon - 0.15, clat - 0.15, clon + 0.15, clat + 0.15]
            return {
                "level": "block",
                "id": row["id"],
                "name": row["name"],
                "display_name": f"{row['name']} Block, {row['district_name']}, {row['state_name']}",
                "bbox": bbox,
                "center": [round(float(clon), 5), round(float(clat), 5)],
                "zoom": 11.5,
                "geojson": {
                    "type": "Feature",
                    "geometry": geom or {
                        "type": "Polygon",
                        "coordinates": [[
                            [bbox[0], bbox[1]], [bbox[2], bbox[1]],
                            [bbox[2], bbox[3]], [bbox[0], bbox[3]],
                            [bbox[0], bbox[1]]
                        ]]
                    },
                    "properties": {"level": "block", "id": row["id"], "name": row["name"]}
                }
            }

    if district_id is not None:
        sql = text("""
            SELECT d.id, d.name, d.centroid_lon, d.centroid_lat,
                   ST_XMin(d.boundary) AS xmin, ST_YMin(d.boundary) AS ymin,
                   ST_XMax(d.boundary) AS xmax, ST_YMax(d.boundary) AS ymax,
                   ST_AsGeoJSON(d.boundary) AS geom_json,
                   s.name AS state_name
            FROM districts d
            JOIN states s ON s.id = d.state_id
            WHERE d.id = :district_id
        """)
        row = db.execute(sql, {"district_id": district_id}).mappings().first()
        if row:
            geom = json.loads(row["geom_json"]) if row["geom_json"] else None
            clon = row["centroid_lon"] or ((row["xmin"] + row["xmax"]) / 2.0 if row["xmin"] is not None else 84.8)
            clat = row["centroid_lat"] or ((row["ymin"] + row["ymax"]) / 2.0 if row["ymin"] is not None else 20.8)
            if row["xmin"] is not None and row["ymin"] is not None:
                bbox = [float(row["xmin"]), float(row["ymin"]), float(row["xmax"]), float(row["ymax"])]
            else:
                bbox = [clon - 0.45, clat - 0.45, clon + 0.45, clat + 0.45]
            return {
                "level": "district",
                "id": row["id"],
                "name": row["name"],
                "display_name": f"{row['name']} District, {row['state_name']}",
                "bbox": bbox,
                "center": [round(float(clon), 5), round(float(clat), 5)],
                "zoom": 9.2,
                "geojson": {
                    "type": "Feature",
                    "geometry": geom or {
                        "type": "Polygon",
                        "coordinates": [[
                            [bbox[0], bbox[1]], [bbox[2], bbox[1]],
                            [bbox[2], bbox[3]], [bbox[0], bbox[3]],
                            [bbox[0], bbox[1]]
                        ]]
                    },
                    "properties": {"level": "district", "id": row["id"], "name": row["name"]}
                }
            }

    if state_id is not None:
        sql = text("""
            SELECT s.id, s.name, s.centroid_lon, s.centroid_lat,
                   ST_XMin(s.boundary) AS xmin, ST_YMin(s.boundary) AS ymin,
                   ST_XMax(s.boundary) AS xmax, ST_YMax(s.boundary) AS ymax,
                   ST_AsGeoJSON(s.boundary) AS geom_json
            FROM states s
            WHERE s.id = :state_id
        """)
        row = db.execute(sql, {"state_id": state_id}).mappings().first()
        if row:
            geom = json.loads(row["geom_json"]) if row["geom_json"] else None
            clon = row["centroid_lon"] or ((row["xmin"] + row["xmax"]) / 2.0 if row["xmin"] is not None else 79.7)
            clat = row["centroid_lat"] or ((row["ymin"] + row["ymax"]) / 2.0 if row["ymin"] is not None else 15.9)
            if row["xmin"] is not None and row["ymin"] is not None:
                bbox = [float(row["xmin"]), float(row["ymin"]), float(row["xmax"]), float(row["ymax"])]
            else:
                bbox = [clon - 2.5, clat - 2.5, clon + 2.5, clat + 2.5]
            return {
                "level": "state",
                "id": row["id"],
                "name": row["name"],
                "display_name": f"{row['name']}, India",
                "bbox": bbox,
                "center": [round(float(clon), 5), round(float(clat), 5)],
                "zoom": 6.8,
                "geojson": {
                    "type": "Feature",
                    "geometry": geom or {
                        "type": "Polygon",
                        "coordinates": [[
                            [bbox[0], bbox[1]], [bbox[2], bbox[1]],
                            [bbox[2], bbox[3]], [bbox[0], bbox[3]],
                            [bbox[0], bbox[1]]
                        ]]
                    },
                    "properties": {"level": "state", "id": row["id"], "name": row["name"]}
                }
            }

    # National default (All-India)
    return {
        "level": "national",
        "id": None,
        "name": "India",
        "display_name": "All India (National Baseline)",
        "bbox": [68.1, 6.7, 97.4, 37.1],
        "center": [78.9629, 20.5937],
        "zoom": 4.5,
        "geojson": None
    }

