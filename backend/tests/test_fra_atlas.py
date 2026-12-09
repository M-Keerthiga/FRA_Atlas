from __future__ import annotations

import io
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app

client = TestClient(app)


def _login(username: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_postgis_and_ollama():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database_connected"] is True
    assert data["postgis_version"] is not None
    assert data["ollama_model"]


def test_verified_mpr_and_geography_data():
    states_resp = client.get("/api/states")
    assert states_resp.status_code == 200
    assert states_resp.json()["count"] >= 33

    dist_resp = client.get("/api/districts")
    assert dist_resp.status_code == 200
    names = {d["name"] for d in dist_resp.json()["items"]}
    assert "Angul" in names and "Balangir" in names

    mpr_resp = client.get("/api/mpr/states")
    assert mpr_resp.status_code == 200
    rows = mpr_resp.json()["items"]
    assert len(rows) >= 34
    totals = [r for r in rows if r["is_total_row"]]
    assert len(totals) == 1
    assert totals[0]["total_claims_received"] == 5156090
    assert totals[0]["total_titles_distributed"] == 2513062


def test_rbac_and_geographic_scope_enforcement():
    # Unauthenticated claim creation fails
    unauth = client.post("/api/claims", json={
        "claim_type": "IFR",
        "applicant_name": "Unauthorized Test",
        "state_id": 13,
        "district_id": 1,
    })
    assert unauth.status_code in (401, 403)

    # Read-only viewer cannot create claims
    viewer_tok = _login("viewer", "FraViewer@2025")
    viewer_res = client.post(
        "/api/claims",
        headers={"Authorization": f"Bearer {viewer_tok}"},
        json={"claim_type": "IFR", "applicant_name": "Viewer Fail", "state_id": 13, "district_id": 1},
    )
    assert viewer_res.status_code == 403

    # Angul officer cannot create claim in Balangir (district_id=2)
    angul_tok = _login("district_angul", "FraDistrict@2025")
    cross_res = client.post(
        "/api/claims",
        headers={"Authorization": f"Bearer {angul_tok}"},
        json={"claim_type": "IFR", "applicant_name": "Cross Dist", "state_id": 13, "district_id": 2},
    )
    assert cross_res.status_code == 403


def test_claim_lifecycle_rule12a_priority_and_cleanup():
    admin_tok = _login("admin", "FraAdmin@2025")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    create_res = client.post(
        "/api/claims",
        headers=headers,
        json={
            "claim_type": "IFR",
            "applicant_name": "Test Fra Claimant",
            "claimant_category": "FDST",
            "state_id": 13,
            "district_id": 1,
            "occupied_before_cutoff": True,
            "land_area_claimed_ha": 1.8,
            "missing_documents": ["Ration Card Copy"],
            "evidence_submitted": ["Elder Oral Statement"],
        },
    )
    assert create_res.status_code == 201, create_res.text
    claim = create_res.json()["claim"]
    claim_id = claim["id"]
    assert claim["priority_score"] is not None
    assert create_res.json()["rules_evaluation"]["human_verification_required"] is True

    try:
        # Rule 12A prevents rejection without substantive reasoned order
        empty_reject = client.post(
            f"/api/claims/{claim_id}/stage",
            headers=headers,
            json={"to_status": "rejected", "to_stage": "dlc", "remarks": "", "rejection_reason": ""},
        )
        assert empty_reject.status_code == 400

        # Valid stage progression to Gram Sabha
        gs_res = client.post(
            f"/api/claims/{claim_id}/stage",
            headers=headers,
            json={"to_status": "pending_gram_sabha", "to_stage": "gram_sabha", "remarks": "Forwarded to FRC"},
        )
        assert gs_res.status_code == 200
        assert gs_res.json()["claim"]["processing_stage"] == "gram_sabha"

        # Officer priority override works and is logged
        ov_res = client.post(
            f"/api/claims/{claim_id}/override-priority",
            headers=headers,
            json={"override_score": 88.0, "reason": "Urgent field verification for old claim"},
        )
        assert ov_res.status_code == 200
        assert ov_res.json()["claim"]["priority_override_score"] == 88.0

        # Fetch full detail
        det_res = client.get(f"/api/claims/{claim_id}", headers=headers)
        assert det_res.status_code == 200
        assert len(det_res.json()["schemes"]) >= 1
    finally:
        del_res = client.delete(f"/api/claims/{claim_id}", headers=headers)
        assert del_res.status_code == 200


def test_gis_geojson_and_postgis_measure():
    layers = client.get("/api/gis/layers")
    assert layers.status_code == 200
    assert layers.json()["counts"]["states"] == 33

    dist_geo = client.get("/api/gis/layers/districts")
    assert dist_geo.status_code == 200
    assert dist_geo.json()["type"] == "FeatureCollection"
    assert dist_geo.json()["count"] >= 2

    # Geodesic distance in PostGIS
    dist_m = client.post("/api/gis/measure", json={
        "mode": "distance",
        "coordinates": [[85.09, 20.84], [85.20, 20.90]],
    })
    assert dist_m.status_code == 200
    assert dist_m.json()["distance_km"] > 10.0

    # Geodesic polygon area in PostGIS
    area_m = client.post("/api/gis/measure", json={
        "mode": "area",
        "coordinates": [[85.0, 20.8], [85.1, 20.8], [85.1, 20.9], [85.0, 20.9]],
    })
    assert area_m.status_code == 200
    assert area_m.json()["area_sqkm"] > 100.0


def test_ocr_image_upload_and_verify_cleanup():
    admin_tok = _login("admin", "FraAdmin@2025")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    img = Image.new("RGB", (900, 320), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((30, 30), "FORM-A INDIVIDUAL FOREST RIGHTS CLAIM", fill="black")
    draw.text((30, 80), "Applicant Name: Birsa Munda Test", fill="black")
    draw.text((30, 130), "District: Angul", fill="black")
    draw.text((30, 180), "Area Claimed: 2.25 ha", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    up_res = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("test_form_a.png", buf.getvalue(), "image/png")},
        data={"target_language": "en", "use_ai_refinement": "false"},
    )
    assert up_res.status_code == 201, up_res.text
    doc = up_res.json()
    assert doc["extracted_text"]
    assert doc["detected_language"] == "en"

    ver_res = client.post(
        f"/api/documents/{doc['id']}/verify",
        headers=headers,
        json={"verified_fields": {"claim_type": "IFR", "applicant_name": "Birsa Munda Test"}},
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["verification_status"] == "verified"


def test_reports_pdf_xlsx_csv_and_guidance_ai():
    pdf_r = client.get("/api/reports/download?report_type=state_mpr&format=pdf")
    assert pdf_r.status_code == 200
    assert pdf_r.content.startswith(b"%PDF-")

    xlsx_r = client.get("/api/reports/download?report_type=state_mpr&format=xlsx")
    assert xlsx_r.status_code == 200
    assert xlsx_r.content.startswith(b"PK")

    csv_r = client.get("/api/reports/download?report_type=district&format=csv")
    assert csv_r.status_code == 200
    assert "Angul" in csv_r.text and "Balangir" in csv_r.text

    guid_r = client.get("/api/guidance")
    assert guid_r.status_code == 200
    assert len(guid_r.json()["rules"]) >= 10

    ai_r = client.post("/api/ai/insights", json={"state_id": 13, "district_id": 1})
    assert ai_r.status_code == 200
    assert ai_r.json()["human_verification_required"] is True


def test_document_training_registry_and_mpr_tracking():
    reg = client.get("/api/documents/training-registry")
    assert reg.status_code == 200
    data = reg.json()
    assert data["mpr_document"] is not None
    assert data["mpr_document"]["original_filename"] == "MPR July 2025.pdf"
    assert data["mpr_document"]["ocr_status"] == "Indexed/Trained"
    assert data["mpr_records_count"] >= 34
    assert data["summary"]["total_macro_claims_reported"] == 5156090
    assert data["summary"]["total_macro_titles_distributed"] == 2513062

    # Reprocess test
    mpr_id = data["mpr_document"]["id"]
    rep = client.post(f"/api/documents/{mpr_id}/reprocess")
    assert rep.status_code == 200
    assert rep.json()["ocr_status"] == "Indexed/Trained"


def test_gis_boundary_and_layers():
    # National scope
    nat = client.get("/api/gis/boundary")
    assert nat.status_code == 200
    assert nat.json()["level"] == "national"
    assert len(nat.json()["bbox"]) == 4

    # State scope (Andhra Pradesh)
    states = client.get("/api/states").json()["items"]
    ap = next((s for s in states if s["name"] == "Andhra Pradesh"), None)
    assert ap is not None
    st_resp = client.get(f"/api/gis/boundary?state_id={ap['id']}")
    assert st_resp.status_code == 200
    assert st_resp.json()["level"] == "state"
    assert st_resp.json()["geojson"] is not None

    # Layer endpoints
    layers_resp = client.get("/api/gis/layers")
    assert layers_resp.status_code == 200
    assert len(layers_resp.json()["items"]) >= 14


