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


def test_three_portals_sync_complaints_and_block_isolation():
    # 1. Verify fra_only cascading hierarchy never returns empty states/districts/blocks
    fra_states = client.get("/api/states?fra_only=true").json()["items"]
    assert len(fra_states) == 21
    ap = next(s for s in fra_states if s["name"] == "Andhra Pradesh")
    ap_dists = client.get(f"/api/districts?state_id={ap['id']}&fra_only=true").json()["items"]
    asr = next(d for d in ap_dists if "Alluri" in d["name"])
    asr_blks = client.get(f"/api/blocks?district_id={asr['id']}&fra_only=true").json()["items"]
    assert len(asr_blks) >= 2
    araku_blk = next(b for b in asr_blks if b["name"] == "Araku Valley")
    araku_vlgs = client.get(f"/api/villages?block_id={araku_blk['id']}").json()["items"]
    assert len(araku_vlgs) >= 1

    # 2. Verify 3 portals auth payloads
    admin_tok = _login("admin", "FraAdmin@2025")
    araku_off_tok = _login("officer_araku", "FraBlock@2025")
    talcher_off_tok = _login("block_talcher", "FraBlock@2025")
    app_tok = _login("applicant_demo", "FraApplicant@2025")
    viewer_tok = _login("viewer", "FraViewer@2025")

    araku_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {araku_off_tok}"}).json()
    assert araku_me["portal_type"] == "block_officer"
    assert len(araku_me["assigned_blocks"]) >= 2

    # 3. Applicant submits claim into Araku Valley Block -> syncs to Araku Block Officer & Super Admin
    sub_res = client.post(
        "/api/applicant/claims",
        headers={"Authorization": f"Bearer {app_tok}"},
        json={
            "claim_type": "IFR",
            "applicant_name": "Rama Rao Portal Test",
            "contact_number": "9876543210",
            "residential_address": "Araku Hamlet, ASR District",
            "state_id": ap["id"],
            "district_id": asr["id"],
            "block_id": araku_blk["id"],
            "village_id": araku_vlgs[0]["id"],
            "area_claimed": 2.0,
            "area_unit": "acres",
            "claim_description": "Self-cultivation on ancestral forest plot prior to 2005.",
            "occupied_before_cutoff": True,
        },
    )
    assert sub_res.status_code == 201, sub_res.text
    claim = sub_res.json()["claim"]
    claim_id = claim["id"]
    claim_num = claim["claim_number"]

    # Create a complaint linked to the claim
    cmp_res = client.post(
        "/api/complaints",
        headers={"Authorization": f"Bearer {app_tok}"},
        json={
            "applicant_name": "Rama Rao Portal Test",
            "contact_number": "9876543210",
            "residential_address": "Araku Hamlet, ASR District",
            "category": "delay_in_verification",
            "description": "Requesting FRC site verification date confirmation.",
            "claim_number_ref": claim_num,
        },
    )
    assert cmp_res.status_code == 201, cmp_res.text
    cmp_id = cmp_res.json()["complaint"]["id"]

    try:
        # Other viewer CANNOT see applicant_demo's private claim or complaint
        other_app_claims = client.get("/api/applicant/claims", headers={"Authorization": f"Bearer {viewer_tok}"}).json()["items"]
        assert all(c["id"] != claim_id for c in other_app_claims)
        other_view_detail = client.get(f"/api/claims/{claim_id}", headers={"Authorization": f"Bearer {viewer_tok}"})
        assert other_view_detail.status_code == 403
        other_cmps = client.get("/api/complaints", headers={"Authorization": f"Bearer {viewer_tok}"}).json()["items"]
        assert all(cp["id"] != cmp_id for cp in other_cmps)

        # Talcher Block Officer CANNOT access Araku Valley overview or Araku claim (403!)
        cross_blk = client.get(
            f"/api/block-officer/overview?block_id={araku_blk['id']}",
            headers={"Authorization": f"Bearer {talcher_off_tok}"},
        )
        assert cross_blk.status_code == 403
        cross_claim = client.get(f"/api/claims/{claim_id}", headers={"Authorization": f"Bearer {talcher_off_tok}"})
        assert cross_claim.status_code == 403

        # Araku Block Officer CAN see both the claim and complaint in Araku overview
        araku_ov = client.get(
            f"/api/block-officer/overview?block_id={araku_blk['id']}",
            headers={"Authorization": f"Bearer {araku_off_tok}"},
        )
        assert araku_ov.status_code == 200
        assert any(c["id"] == claim_id for c in araku_ov.json()["claims"])
        assert any(cp["id"] == cmp_id for cp in araku_ov.json()["complaints"])

        # Block Officer CANNOT bypass DLC to unilaterally approve a claim (403!)
        illegal_approve = client.post(
            f"/api/claims/{claim_id}/stage",
            headers={"Authorization": f"Bearer {araku_off_tok}"},
            json={"to_status": "approved", "remarks": "Attempted unilateral approval"},
        )
        assert illegal_approve.status_code == 403

        # Block Officer records field verification & requests document -> Applicant sees it immediately
        fv_res = client.post(
            f"/api/claims/{claim_id}/field-verification",
            headers={"Authorization": f"Bearer {araku_off_tok}"},
            json={
                "field_verification_notes": "Site inspected with FRC members; plot demarcated.",
                "to_status": "returned_for_correction",
                "requested_documents": ["Gram Sabha Resolution"],
                "boundary_verified": True,
            },
        )
        assert fv_res.status_code == 200
        assert fv_res.json()["claim"]["requested_documents"] == ["Gram Sabha Resolution"]

        # Applicant submits requested clarification -> moves back to under_verification
        corr_res = client.post(
            f"/api/applicant/claims/{claim_id}/correction",
            headers={"Authorization": f"Bearer {app_tok}"},
            json={"remarks": "Attached signed Gram Sabha resolution.", "evidence_submitted": ["Gram Sabha Resolution"]},
        )
        assert corr_res.status_code == 200
        assert corr_res.json()["claim"]["claim_status"] == "under_verification"

        # Block Officer updates complaint -> Super Admin sees everything
        upd_cmp = client.patch(
            f"/api/complaints/{cmp_id}",
            headers={"Authorization": f"Bearer {araku_off_tok}"},
            json={"status": "resolved", "resolution_notes": "FRC site visit completed."},
        )
        assert upd_cmp.status_code == 200

        admin_ov = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {admin_tok}"})
        assert admin_ov.status_code == 200
        assert any(c["id"] == claim_id for c in admin_ov.json()["recent_applicant_submissions"])
        assert any(cp["id"] == cmp_id and cp["status"] == "resolved" for cp in admin_ov.json()["complaints"])

        # WebSocket realtime channel connects and sends initial heartbeat payload
        with client.websocket_connect(f"/api/ws/events?token={admin_tok}") as ws:
            hello = ws.receive_json()
            assert hello["event"] == "connected"
            assert hello["portal_type"] == "super_admin"

        # GIS polygon/point layers return valid GeoJSON FeatureCollections
        dist_gis = client.get("/api/gis/layers/districts", headers={"Authorization": f"Bearer {admin_tok}"})
        assert dist_gis.status_code == 200
        assert dist_gis.json()["type"] == "FeatureCollection"
        vlg_gis = client.get("/api/gis/layers/villages", headers={"Authorization": f"Bearer {admin_tok}"})
        assert vlg_gis.status_code == 200
        assert vlg_gis.json()["type"] == "FeatureCollection"
    finally:
        client.delete(f"/api/claims/{claim_id}", headers={"Authorization": f"Bearer {admin_tok}"})
        from app.db import SessionLocal
        from app.models import Complaint

        with SessionLocal() as db:
            db.query(Complaint).filter(
                Complaint.description == "Requesting FRC site verification date confirmation."
            ).delete(synchronize_session=False)
            db.commit()



