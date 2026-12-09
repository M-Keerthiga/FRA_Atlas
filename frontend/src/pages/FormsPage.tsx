import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FilePlus2, ShieldCheck } from "lucide-react";
import { api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { BlockItem, DistrictItem, StateItem, VillageItem } from "../types";

export const FormsPage: React.FC = () => {
  const { canWrite } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [claimType, setClaimType] = useState<"IFR" | "CR" | "CFR">("IFR");
  const [applicantName, setApplicantName] = useState("");
  const [spouseName, setSpouseName] = useState("");
  const [parentName, setParentName] = useState("");
  const [category, setCategory] = useState("FDST");
  const [tribe, setTribe] = useState("");

  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [blocks, setBlocks] = useState<BlockItem[]>([]);
  const [villages, setVillages] = useState<VillageItem[]>([]);
  const [stateId, setStateId] = useState("");
  const [districtId, setDistrictId] = useState("");
  const [blockId, setBlockId] = useState("");
  const [villageId, setVillageId] = useState("");

  const [landHa, setLandHa] = useState("");
  const [habHa, setHabHa] = useState("");
  const [cultHa, setCultHa] = useState("");
  const [surveyNo, setSurveyNo] = useState("");
  const [compNo, setCompNo] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [cutoffOk, setCutoffOk] = useState(true);
  const [otfdOk, setOtfdOk] = useState(false);
  const [remarks, setRemarks] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.get<{ items: StateItem[] }>("/api/states").then((r) => setStates(r.data.items || []));
  }, []);

  useEffect(() => {
    if (!stateId) {
      setDistricts([]);
      setDistrictId("");
      return;
    }
    api.get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: stateId } }).then((r) => setDistricts(r.data.items || []));
  }, [stateId]);

  useEffect(() => {
    if (!districtId) {
      setBlocks([]);
      setBlockId("");
      return;
    }
    api.get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: districtId } }).then((r) => setBlocks(r.data.items || []));
  }, [districtId]);

  useEffect(() => {
    if (!blockId) {
      setVillages([]);
      setVillageId("");
      return;
    }
    api.get<{ items: VillageItem[] }>("/api/villages", { params: { block_id: blockId } }).then((r) => setVillages(r.data.items || []));
  }, [blockId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!stateId || !districtId) {
      pushToast("Select State and District.", "error");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.post("/api/claims", {
        claim_type: claimType,
        applicant_name: applicantName,
        spouse_name: spouseName || null,
        father_or_mother_name: parentName || null,
        claimant_category: category,
        tribe_or_community: tribe || null,
        state_id: Number(stateId),
        district_id: Number(districtId),
        block_id: blockId ? Number(blockId) : null,
        village_id: villageId ? Number(villageId) : null,
        occupied_before_cutoff: cutoffOk,
        otfd_three_generations_verified: otfdOk,
        land_area_claimed_ha: landHa ? Number(landHa) : null,
        area_habitation_ha: habHa ? Number(habHa) : null,
        area_cultivation_ha: cultHa ? Number(cultHa) : null,
        survey_number: surveyNo || null,
        compartment_number: compNo || null,
        latitude: lat ? Number(lat) : null,
        longitude: lon ? Number(lon) : null,
        officer_remarks: remarks || null,
      });
      pushToast(`Created FRA Claim ${res.data.claim.claim_number}`, "success");
      navigate("/claims");
    } catch (err) {
      pushToast(extractApiError(err), "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-container">
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <FilePlus2 size={18} color="#00d6b5" />
            <span>Statutory FRA Claim Registration — Form-A (IFR) / Form-B (CR) / Form-C (CFR)</span>
          </div>
          <span className="badge badge-teal">Forest Rights Rules 2008 / 2012</span>
        </div>

        {!canWrite && (
          <div className="warn-banner" style={{ marginBottom: 12 }}>
            Sign in with an Officer or Gram Sabha FRC account to submit statutory FRA claims into PostgreSQL.
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="form-grid">
            <div>
              <label className="field-label">Statutory Form / Right Type</label>
              <select className="select-dark" value={claimType} onChange={(e) => setClaimType(e.target.value as "IFR" | "CR" | "CFR")}>
                <option value="IFR">Form-A: Individual Forest Rights (IFR)</option>
                <option value="CR">Form-B: Community Rights (CR)</option>
                <option value="CFR">Form-C: Community Forest Resource (CFR)</option>
              </select>
            </div>
            <div>
              <label className="field-label">Claimant / Gram Sabha Name *</label>
              <input className="input-dark" required value={applicantName} onChange={(e) => setApplicantName(e.target.value)} placeholder="Full name or Gram Sabha committee" />
            </div>
            <div>
              <label className="field-label">Claimant Category</label>
              <select className="select-dark" value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="FDST">Forest Dwelling Scheduled Tribe (FDST)</option>
                <option value="OTFD">Other Traditional Forest Dweller (OTFD)</option>
                <option value="PVTG">Particularly Vulnerable Tribal Group (PVTG)</option>
                <option value="Community">Gram Sabha / Village Community</option>
              </select>
            </div>
            <div>
              <label className="field-label">Tribe / Community Name</label>
              <input className="input-dark" value={tribe} onChange={(e) => setTribe(e.target.value)} placeholder="e.g. Kondh, Gond, Santhal..." />
            </div>
          </div>

          <div className="form-grid">
            <div>
              <label className="field-label">Spouse Name (Joint Title Holder per Sec 4(4))</label>
              <input className="input-dark" value={spouseName} onChange={(e) => setSpouseName(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Father / Mother Name</label>
              <input className="input-dark" value={parentName} onChange={(e) => setParentName(e.target.value)} />
            </div>
            <div>
              <label className="field-label">State *</label>
              <select className="select-dark" required value={stateId} onChange={(e) => setStateId(e.target.value)}>
                <option value="">Select State</option>
                {states.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="field-label">District *</label>
              <select className="select-dark" required value={districtId} onChange={(e) => setDistrictId(e.target.value)} disabled={!stateId}>
                <option value="">Select District</option>
                {districts.map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-grid">
            <div>
              <label className="field-label">Block / Tehsil</label>
              <select className="select-dark" value={blockId} onChange={(e) => setBlockId(e.target.value)} disabled={!districtId}>
                <option value="">Optional Block</option>
                {blocks.map((b) => (
                  <option key={b.id} value={b.id}>{b.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="field-label">Village</label>
              <select className="select-dark" value={villageId} onChange={(e) => setVillageId(e.target.value)} disabled={!blockId}>
                <option value="">Optional Village</option>
                {villages.map((v) => (
                  <option key={v.id} value={v.id}>{v.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="field-label">Total Land Claimed (Ha)</label>
              <input className="input-dark" type="number" step="0.01" min="0" value={landHa} onChange={(e) => setLandHa(e.target.value)} placeholder="Max 4.00 Ha for IFR" />
            </div>
            <div>
              <label className="field-label">Habitation / Cultivation Area (Ha)</label>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                <input className="input-dark" type="number" step="0.01" min="0" value={habHa} onChange={(e) => setHabHa(e.target.value)} placeholder="Habitation" />
                <input className="input-dark" type="number" step="0.01" min="0" value={cultHa} onChange={(e) => setCultHa(e.target.value)} placeholder="Cultivation" />
              </div>
            </div>
          </div>

          <div className="form-grid">
            <div>
              <label className="field-label">Survey / Khasra / Plot Number</label>
              <input className="input-dark" value={surveyNo} onChange={(e) => setSurveyNo(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Forest Compartment / Block</label>
              <input className="input-dark" value={compNo} onChange={(e) => setCompNo(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Latitude (WGS84)</label>
              <input className="input-dark" type="number" step="0.00001" value={lat} onChange={(e) => setLat(e.target.value)} placeholder="Defaults to District/Village centroid" />
            </div>
            <div>
              <label className="field-label">Longitude (WGS84)</label>
              <input className="input-dark" type="number" step="0.00001" value={lon} onChange={(e) => setLon(e.target.value)} placeholder="Defaults to District/Village centroid" />
            </div>
          </div>

          <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
            <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <input type="checkbox" checked={cutoffOk} onChange={(e) => setCutoffOk(e.target.checked)} />
              <span>Occupied prior to cut-off date 13 December 2005 (Sec 4(3))</span>
            </label>
            <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <input type="checkbox" checked={otfdOk} onChange={(e) => setOtfdOk(e.target.checked)} />
              <span>OTFD 3-generation / 75-year residence statement attached (Sec 2(o))</span>
            </label>
          </div>

          <div>
            <label className="field-label">Gram Sabha / FRC Officer Remarks</label>
            <textarea className="textarea-dark" rows={2} value={remarks} onChange={(e) => setRemarks(e.target.value)} />
          </div>

          <div className="notice-banner">
            <ShieldCheck size={15} color="#00d6b5" />
            <span>Submitting evaluates deterministic FRA 2006 statutory rules, calculates explainable priority, and matches welfare schemes automatically.</span>
          </div>

          <div>
            <button type="submit" className="btn btn-primary" disabled={!canWrite || submitting}>
              {submitting ? "Submitting & Evaluating Rules..." : "Submit Statutory FRA Claim"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
