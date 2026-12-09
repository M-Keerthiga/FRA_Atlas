import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Download,
  FilePlus2,
  FileText,
  HelpCircle,
  Map as MapIcon,
  MessageSquareWarning,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { API_ORIGIN, api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useRealtime } from "../contexts/RealtimeContext";
import { useToast } from "../contexts/ToastContext";
import {
  BlockItem,
  ClaimItem,
  ComplaintItem,
  DashboardSummary,
  DistrictItem,
  StateItem,
  VillageItem,
} from "../types";

interface ApplicantClaimItem extends ClaimItem {
  history?: Array<{
    id: number;
    from_status?: string | null;
    to_status: string;
    from_stage?: string | null;
    to_stage: string;
    remarks?: string | null;
    changed_at?: string | null;
  }>;
  documents?: Array<{
    id: number;
    original_filename: string;
    file_type: string;
    verification_status: string;
    created_at?: string | null;
  }>;
}

interface GuidanceData {
  statutes: Array<{ code: string; title: string; key_provisions: string[] }>;
  rules: Array<{
    id: number;
    rule_code: string;
    section_reference: string;
    claim_type: string;
    title: string;
    description: string;
    is_legal_requirement: boolean;
  }>;
}

const FAQS = [
  {
    q: "Who is eligible to apply under the Forest Rights Act, 2006?",
    a: "Forest Dwelling Scheduled Tribes (FDST) primarily residing in and depending on forest land prior to 13 December 2005, and Other Traditional Forest Dwellers (OTFD) who have primarily resided in and depended on forest land for at least 3 generations (75 years) prior to 13 December 2005.",
  },
  {
    q: "What is the maximum land ceiling for Individual Forest Rights (IFR)?",
    a: "Under Section 4(6) of FRA 2006, IFR patta is granted for actual area under occupation for habitation or self-cultivation, subject to a maximum ceiling of 4 hectares.",
  },
  {
    q: "Can my claim be rejected automatically if I lack formal revenue records?",
    a: "No. Under Rule 12A and Rule 13 of the Forest Rights Amendment Rules 2012, no claim can be rejected merely for lack of formal government records. Elder statements, physical occupation evidence, and Gram Sabha site inspection must be considered.",
  },
  {
    q: "How do I track or submit requested additional documents?",
    a: "Open the 'Track My Applications' tab. If the Block Officer or FRC requests additional proofs or returns the claim for clarification, an alert banner and upload form will appear directly on your application card.",
  },
];

export const ViewerPortalPage: React.FC = () => {
  const { user, refreshMe } = useAuth();
  const { claimsVersion, complaintsVersion } = useRealtime();
  const { pushToast } = useToast();

  const [activeTab, setActiveTab] = useState<
    "guidelines" | "apply" | "track" | "complaints" | "public"
  >("guidelines");

  // Public stats & guidance
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [guidance, setGuidance] = useState<GuidanceData | null>(null);

  // Geo dropdowns for forms
  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [blocks, setBlocks] = useState<BlockItem[]>([]);
  const [villages, setVillages] = useState<VillageItem[]>([]);

  // Application form state
  const [claimType, setClaimType] = useState<"IFR" | "CR" | "CFR">("IFR");
  const [applicantName, setApplicantName] = useState(user?.full_name || "");
  const [parentName, setParentName] = useState("");
  const [spouseName, setSpouseName] = useState("");
  const [contactNumber, setContactNumber] = useState(user?.contact_number || "");
  const [residentialAddress, setResidentialAddress] = useState(user?.residential_address || "");
  const [gramSabhaName, setGramSabhaName] = useState("");
  const [category, setCategory] = useState("FDST");
  const [tribe, setTribe] = useState("");
  const [stateId, setStateId] = useState("");
  const [districtId, setDistrictId] = useState("");
  const [blockId, setBlockId] = useState("");
  const [villageId, setVillageId] = useState("");
  const [areaClaimed, setAreaClaimed] = useState("1.5");
  const [areaUnit, setAreaUnit] = useState<"ha" | "acres" | "sq_m">("ha");
  const [surveyNumber, setSurveyNumber] = useState("");
  const [locationDescription, setLocationDescription] = useState("");
  const [claimDescription, setClaimDescription] = useState("");
  const [occupiedBeforeCutoff, setOccupiedBeforeCutoff] = useState(true);
  const [uploadedDocs, setUploadedDocs] = useState<
    Array<{ id: number; original_filename: string; document_label: string }>
  >([]);
  const [submittingClaim, setSubmittingClaim] = useState(false);

  // Tracking & correction state
  const [myClaims, setMyClaims] = useState<ApplicantClaimItem[]>([]);
  const [correctionRemarks, setCorrectionRemarks] = useState<Record<number, string>>({});
  const [correctionDocs, setCorrectionDocs] = useState<Record<number, number[]>>({});

  // Complaint state
  const [myComplaints, setMyComplaints] = useState<ComplaintItem[]>([]);
  const [cmpCategory, setCmpCategory] = useState("delay_in_verification");
  const [cmpClaimRef, setCmpClaimRef] = useState("");
  const [cmpDesc, setCmpDesc] = useState("");
  const [cmpContact, setCmpContact] = useState(user?.contact_number || "");
  const [cmpAddress, setCmpAddress] = useState(user?.residential_address || "");
  const [cmpStateId, setCmpStateId] = useState("");
  const [cmpDistrictId, setCmpDistrictId] = useState("");
  const [cmpBlockId, setCmpBlockId] = useState("");
  const [cmpDistricts, setCmpDistricts] = useState<DistrictItem[]>([]);
  const [cmpBlocks, setCmpBlocks] = useState<BlockItem[]>([]);
  const [cmpDocIds, setCmpDocIds] = useState<number[]>([]);
  const [submittingCmp, setSubmittingCmp] = useState(false);

  useEffect(() => {
    api.get<DashboardSummary>("/api/dashboard/summary").then((r) => setSummary(r.data));
    api.get<GuidanceData>("/api/guidance").then((r) => setGuidance(r.data));
    api.get<{ items: StateItem[] }>("/api/states", { params: { fra_only: true } }).then((r) => setStates(r.data.items || []));
  }, []);

  useEffect(() => {
    if (user) {
      setApplicantName((prev) => prev || user.full_name);
      setContactNumber((prev) => prev || user.contact_number || "");
      setResidentialAddress((prev) => prev || user.residential_address || "");
      setCmpContact((prev) => prev || user.contact_number || "");
      setCmpAddress((prev) => prev || user.residential_address || "");
    }
  }, [user]);

  const loadPersonalData = useCallback(async () => {
    if (!user) {
      setMyClaims([]);
      setMyComplaints([]);
      return;
    }
    try {
      const [cRes, cmpRes] = await Promise.all([
        api.get<{ items: ApplicantClaimItem[] }>("/api/applicant/claims"),
        api.get<{ items: ComplaintItem[] }>("/api/complaints"),
      ]);
      setMyClaims(cRes.data.items || []);
      setMyComplaints(cmpRes.data.items || []);
    } catch {
      // Ignore if unauthenticated
    }
  }, [user]);

  useEffect(() => {
    loadPersonalData();
  }, [loadPersonalData, claimsVersion, complaintsVersion]);

  // Geo cascades for Application Form
  useEffect(() => {
    if (!stateId) {
      setDistricts([]);
      setDistrictId("");
      return;
    }
    api
      .get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: stateId, fra_only: true } })
      .then((r) => setDistricts(r.data.items || []));
    setDistrictId("");
    setBlockId("");
    setVillageId("");
  }, [stateId]);

  useEffect(() => {
    if (!districtId) {
      setBlocks([]);
      setBlockId("");
      return;
    }
    api
      .get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: districtId } })
      .then((r) => setBlocks(r.data.items || []));
    setBlockId("");
    setVillageId("");
  }, [districtId]);

  useEffect(() => {
    if (!blockId) {
      setVillages([]);
      setVillageId("");
      return;
    }
    api
      .get<{ items: VillageItem[] }>("/api/villages", { params: { block_id: blockId } })
      .then((r) => setVillages(r.data.items || []));
    setVillageId("");
  }, [blockId]);

  // Geo cascades for Complaint Form
  useEffect(() => {
    if (!cmpStateId) {
      setCmpDistricts([]);
      setCmpDistrictId("");
      return;
    }
    api
      .get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: cmpStateId } })
      .then((r) => setCmpDistricts(r.data.items || []));
    setCmpDistrictId("");
    setCmpBlockId("");
  }, [cmpStateId]);

  useEffect(() => {
    if (!cmpDistrictId) {
      setCmpBlocks([]);
      setCmpBlockId("");
      return;
    }
    api
      .get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: cmpDistrictId } })
      .then((r) => setCmpBlocks(r.data.items || []));
    setCmpBlockId("");
  }, [cmpDistrictId]);

  const handleUploadSupportingFile = async (
    file: File,
    label: string,
    target: "claim" | "complaint" | { correctionClaimId: number }
  ) => {
    if (!user) {
      pushToast("Please sign in via the Viewer / Applicant Portal to upload documents.", "error");
      return;
    }
    const fd = new FormData();
    fd.append("file", file);
    fd.append("document_label", label);
    try {
      const res = await api.post<{ id: number; original_filename: string; document_label: string }>(
        "/api/applicant/documents/upload",
        fd,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      if (target === "claim") {
        setUploadedDocs((prev) => [...prev, res.data]);
      } else if (target === "complaint") {
        setCmpDocIds((prev) => [...prev, res.data.id]);
      } else {
        const cid = target.correctionClaimId;
        setCorrectionDocs((prev) => ({
          ...prev,
          [cid]: [...(prev[cid] || []), res.data.id],
        }));
      }
      pushToast(`Attached "${res.data.original_filename}" (${label})`, "success");
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const downloadPrivateDoc = async (docId: number, filename: string) => {
    try {
      const res = await api.get(`/api/documents/${docId}/file`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const handleClaimSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      pushToast("Please sign in to submit an FRA application.", "error");
      return;
    }
    if (!stateId || !districtId || !blockId) {
      pushToast("Please select State, District, and Block.", "error");
      return;
    }
    setSubmittingClaim(true);
    try {
      const res = await api.post<{ claim: ApplicantClaimItem }>("/api/applicant/claims", {
        claim_type: claimType,
        applicant_name: applicantName,
        father_or_mother_name: parentName || null,
        spouse_name: spouseName || null,
        contact_number: contactNumber,
        residential_address: residentialAddress,
        claimant_category: category,
        tribe_or_community: tribe || null,
        gram_sabha_name: gramSabhaName || null,
        state_id: Number(stateId),
        district_id: Number(districtId),
        block_id: Number(blockId),
        village_id: villageId ? Number(villageId) : null,
        area_claimed: Number(areaClaimed),
        area_unit: areaUnit,
        survey_number: surveyNumber || null,
        location_description: locationDescription || null,
        claim_description: claimDescription,
        occupied_before_cutoff: occupiedBeforeCutoff,
        evidence_submitted: uploadedDocs.map((d) => `${d.document_label}: ${d.original_filename}`),
        document_ids: uploadedDocs.map((d) => d.id),
      });
      pushToast(`Application submitted! Reference ID: ${res.data.claim.claim_number}`, "success");
      setClaimDescription("");
      setSurveyNumber("");
      setLocationDescription("");
      setUploadedDocs([]);
      await loadPersonalData();
      await refreshMe();
      setActiveTab("track");
    } catch (err) {
      pushToast(extractApiError(err), "error");
    } finally {
      setSubmittingClaim(false);
    }
  };

  const handleCorrectionSubmit = async (claimId: number) => {
    try {
      await api.post(`/api/applicant/claims/${claimId}/correction`, {
        remarks: correctionRemarks[claimId] || "Submitted requested documents.",
        document_ids: correctionDocs[claimId] || [],
        evidence_submitted: correctionDocs[claimId]?.length ? ["Additional Applicant Verification Proof"] : [],
      });
      pushToast("Additional documents submitted to Block Officer.", "success");
      setCorrectionRemarks((p) => ({ ...p, [claimId]: "" }));
      setCorrectionDocs((p) => ({ ...p, [claimId]: [] }));
      await loadPersonalData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const handleComplaintSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      pushToast("Please sign in to submit a grievance.", "error");
      return;
    }
    setSubmittingCmp(true);
    try {
      const res = await api.post<{ complaint: ComplaintItem }>("/api/complaints", {
        applicant_name: applicantName || user.full_name,
        contact_number: cmpContact,
        residential_address: cmpAddress,
        category: cmpCategory,
        description: cmpDesc,
        claim_number_ref: cmpClaimRef || null,
        state_id: cmpStateId ? Number(cmpStateId) : null,
        district_id: cmpDistrictId ? Number(cmpDistrictId) : null,
        block_id: cmpBlockId ? Number(cmpBlockId) : null,
        supporting_document_ids: cmpDocIds,
      });
      pushToast(`Complaint registered: ${res.data.complaint.complaint_number}`, "success");
      setCmpDesc("");
      setCmpClaimRef("");
      setCmpDocIds([]);
      await loadPersonalData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    } finally {
      setSubmittingCmp(false);
    }
  };

  return (
    <div className="page-container">
      {/* Portal Header */}
      <div className="panel" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <ShieldCheck size={20} color="#00d6b5" />
            <h1 style={{ margin: 0, fontSize: 19 }}>Citizen & Applicant FRA Portal</h1>
            <span className="badge badge-teal">Private & Secured</span>
          </div>
          <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 3 }}>
            {user
              ? `Signed in as ${user.full_name} (${user.username}) — You can only view and manage your own private applications & grievances.`
              : "Public View — Read guidelines & statistics, or sign in via Viewer / Applicant Portal to submit and track your FRA claim."}
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Link to="/atlas" className="btn btn-sm">
            <MapIcon size={13} /> Open 3D GIS Atlas
          </Link>
          <a
            href={`${API_ORIGIN}/api/reports/download?report_type=state_mpr&format=pdf`}
            target="_blank"
            rel="noreferrer"
            className="btn btn-sm"
          >
            <Download size={13} /> Download Public MPR PDF
          </a>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${activeTab === "guidelines" ? "active" : ""}`} onClick={() => setActiveTab("guidelines")}>
          <BookOpen size={13} /> FRA Guidelines & FAQs
        </button>
        <button type="button" className={`tab-btn ${activeTab === "apply" ? "active" : ""}`} onClick={() => setActiveTab("apply")}>
          <FilePlus2 size={13} /> Submit FRA Application
        </button>
        <button type="button" className={`tab-btn ${activeTab === "track" ? "active" : ""}`} onClick={() => setActiveTab("track")}>
          <ClipboardList size={13} /> Track My Applications ({myClaims.length})
        </button>
        <button type="button" className={`tab-btn ${activeTab === "complaints" ? "active" : ""}`} onClick={() => setActiveTab("complaints")}>
          <MessageSquareWarning size={13} /> Complaints & Grievances ({myComplaints.length})
        </button>
        <button type="button" className={`tab-btn ${activeTab === "public" ? "active" : ""}`} onClick={() => setActiveTab("public")}>
          <FileText size={13} /> Public FRA Information
        </button>
      </div>

      {/* TAB 1: FRA GUIDELINES */}
      {activeTab === "guidelines" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title"><BookOpen size={16} color="#00d6b5" /> Forest Rights Act, 2006 — Citizen Eligibility & Procedures</span>
              <span className="badge badge-green">Official Rules</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(290px, 1fr))", gap: 12 }}>
              {(guidance?.statutes || []).map((st) => (
                <div key={st.code} className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                  <div style={{ fontWeight: 700, color: "#00d6b5", marginBottom: 6 }}>{st.title}</div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12 }}>
                    {st.key_provisions.map((p, i) => (
                      <li key={i} style={{ marginBottom: 4 }}>{p}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
            <div className="panel">
              <div className="panel-header">
                <span className="panel-title"><FileText size={15} color="#00d6b5" /> Required Documents Checklist (Rule 13)</span>
              </div>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, display: "flex", flexDirection: "column", gap: 6 }}>
                <li>Identity Proof (Aadhaar / Voter ID / Ration Card / ST Certificate)</li>
                <li>Statement of Elders or Gram Sabha Resolution confirming residence prior to 13.12.2005</li>
                <li>Land/Forest Occupation Proof (Survey/Khasra extract, house tax receipt, physical assets/wells/trees)</li>
                <li>For OTFD: Evidence of 3 generations (75 years) residence prior to 13.12.2005</li>
                <li>For CFR (Form-C): Map/sketch of customary community forest boundary + Gram Sabha resolution</li>
              </ul>
            </div>

            <div className="panel">
              <div className="panel-header">
                <span className="panel-title"><HelpCircle size={15} color="#00d6b5" /> Frequently Asked Questions</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {FAQS.map((faq, idx) => (
                  <div key={idx} style={{ background: "var(--bg-panel-elevated)", padding: 9, borderRadius: 6, border: "1px solid var(--border-subtle)" }}>
                    <div style={{ fontWeight: 700, color: "#00d6b5", fontSize: 12 }}>{faq.q}</div>
                    <div style={{ fontSize: 11.5, color: "var(--text-secondary)", marginTop: 3 }}>{faq.a}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: FRA APPLICATION FORM */}
      {activeTab === "apply" && (
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title"><FilePlus2 size={17} color="#00d6b5" /> Citizen FRA Claim Submission Form (IFR / CR / CFR)</span>
            <span className="badge badge-teal">Synced Directly to Block Officer & Super Admin</span>
          </div>

          {!user && (
            <div className="warn-banner" style={{ marginBottom: 12 }}>
              Please click "Officer / Portal Sign In" in the top bar and select "Viewer / Applicant" to sign in or register before submitting an application.
            </div>
          )}

          <form onSubmit={handleClaimSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="form-grid">
              <div>
                <label className="field-label">Claim Category *</label>
                <select className="select-dark" value={claimType} onChange={(e) => setClaimType(e.target.value as "IFR" | "CR" | "CFR")}>
                  <option value="IFR">IFR — Individual Forest Rights (Form-A)</option>
                  <option value="CR">CR — Community Rights (Form-B)</option>
                  <option value="CFR">CFR — Community Forest Resource Rights (Form-C)</option>
                </select>
              </div>
              <div>
                <label className="field-label">Applicant / Claimant Name *</label>
                <input className="input-dark" required value={applicantName} onChange={(e) => setApplicantName(e.target.value)} placeholder="Full legal name" />
              </div>
              <div>
                <label className="field-label">Father's / Mother's Name</label>
                <input className="input-dark" value={parentName} onChange={(e) => setParentName(e.target.value)} />
              </div>
              <div>
                <label className="field-label">Spouse Name (Joint Title Holder)</label>
                <input className="input-dark" value={spouseName} onChange={(e) => setSpouseName(e.target.value)} />
              </div>
            </div>

            <div className="form-grid">
              <div>
                <label className="field-label">Contact Mobile Number *</label>
                <input className="input-dark" required value={contactNumber} onChange={(e) => setContactNumber(e.target.value)} placeholder="10-digit mobile number" />
              </div>
              <div>
                <label className="field-label">Residential Address *</label>
                <input className="input-dark" required value={residentialAddress} onChange={(e) => setResidentialAddress(e.target.value)} placeholder="Hamlet / Street / House No." />
              </div>
              <div>
                <label className="field-label">Community Category *</label>
                <select className="select-dark" value={category} onChange={(e) => setCategory(e.target.value)}>
                  <option value="FDST">Forest Dwelling Scheduled Tribe (FDST)</option>
                  <option value="OTFD">Other Traditional Forest Dweller (OTFD)</option>
                  <option value="PVTG">PVTG</option>
                  <option value="Community">Gram Sabha / Community</option>
                </select>
              </div>
              <div>
                <label className="field-label">Tribe / Gram Sabha Name</label>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                  <input className="input-dark" value={tribe} onChange={(e) => setTribe(e.target.value)} placeholder="Tribe / Clan" />
                  <input className="input-dark" value={gramSabhaName} onChange={(e) => setGramSabhaName(e.target.value)} placeholder="Gram Sabha" />
                </div>
              </div>
            </div>

            <div className="form-grid">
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
              <div>
                <label className="field-label">Block *</label>
                <select className="select-dark" required value={blockId} onChange={(e) => setBlockId(e.target.value)} disabled={!districtId}>
                  <option value="">Select Block</option>
                  {blocks.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="field-label">Village</label>
                <select className="select-dark" value={villageId} onChange={(e) => setVillageId(e.target.value)} disabled={!blockId}>
                  <option value="">Select Village (Optional)</option>
                  {villages.map((v) => (
                    <option key={v.id} value={v.id}>{v.name}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-grid">
              <div>
                <label className="field-label">Area Claimed & Unit *</label>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 110px", gap: 6 }}>
                  <input className="input-dark" type="number" step="0.01" min="0.01" required value={areaClaimed} onChange={(e) => setAreaClaimed(e.target.value)} />
                  <select className="select-dark" value={areaUnit} onChange={(e) => setAreaUnit(e.target.value as "ha" | "acres" | "sq_m")}>
                    <option value="ha">Hectares</option>
                    <option value="acres">Acres</option>
                    <option value="sq_m">Sq. Meters</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="field-label">Survey / Compartment / Landmark</label>
                <input className="input-dark" value={surveyNumber} onChange={(e) => setSurveyNumber(e.target.value)} placeholder="Plot / Forest Compartment" />
              </div>
              <div style={{ gridColumn: "span 2" }}>
                <label className="field-label">Location of Claimed Forest Land</label>
                <input className="input-dark" value={locationDescription} onChange={(e) => setLocationDescription(e.target.value)} placeholder="Boundary landmarks, stream/hill proximity..." />
              </div>
            </div>

            <div>
              <label className="field-label">Claim Description & Livelihood Dependence *</label>
              <textarea className="textarea-dark" rows={3} required value={claimDescription} onChange={(e) => setClaimDescription(e.target.value)} placeholder="Describe habitation, cultivation, minor forest produce collection, or traditional community resource usage..." />
            </div>

            <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12 }}>
              <input type="checkbox" checked={occupiedBeforeCutoff} onChange={(e) => setOccupiedBeforeCutoff(e.target.checked)} />
              <span>Land / forest resource has been occupied/used prior to 13 December 2005</span>
            </label>

            {/* Supporting Document Uploads */}
            <div className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
              <div style={{ fontWeight: 700, marginBottom: 8, color: "#00d6b5", fontSize: 12 }}>
                Upload Supporting Proofs (PDF, PNG, JPG, DOCX — Stored Securely Outside Public Web Directories)
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 8 }}>
                {[
                  { label: "Identity Document" },
                  { label: "Land / Forest Evidence" },
                  { label: "Elder / Gram Sabha Proof" },
                ].map((slot) => (
                  <label key={slot.label} className="btn btn-sm" style={{ justifyContent: "flex-start" }}>
                    <Upload size={13} /> Attach {slot.label}
                    <input
                      type="file"
                      hidden
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) handleUploadSupportingFile(f, slot.label, "claim");
                      }}
                    />
                  </label>
                ))}
              </div>
              {uploadedDocs.length > 0 && (
                <div style={{ marginTop: 8, display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {uploadedDocs.map((d) => (
                    <span key={d.id} className="badge badge-green">
                      <CheckCircle2 size={11} /> {d.document_label}: {d.original_filename}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div>
              <button type="submit" className="btn btn-primary" disabled={!user || submittingClaim}>
                {submittingClaim ? "Submitting Application..." : "Submit FRA Claim Application"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* TAB 3: TRACK MY APPLICATIONS */}
      {activeTab === "track" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {!user ? (
            <div className="warn-banner">Sign in via the Viewer / Applicant portal to view your private submitted applications.</div>
          ) : myClaims.length === 0 ? (
            <div className="panel" style={{ color: "var(--text-secondary)" }}>
              You have not submitted any FRA applications yet. Use the "Submit FRA Application" tab to file a new claim.
            </div>
          ) : (
            myClaims.map((c) => (
              <div key={c.id} className="panel">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 8 }}>
                  <div>
                    <strong style={{ fontSize: 15, color: "#00d6b5" }}>{c.claim_number}</strong>
                    <span className="badge badge-teal" style={{ marginLeft: 8 }}>{c.claim_type}</span>
                    <span className="badge badge-amber" style={{ marginLeft: 6 }}>Stage: {c.processing_stage}</span>
                  </div>
                  <span className={`badge ${c.claim_status === "approved" ? "badge-green" : c.claim_status === "rejected" ? "badge-red" : "badge-amber"}`}>
                    Status: {c.claim_status}
                  </span>
                </div>

                <div style={{ fontSize: 12, color: "var(--text-secondary)", marginBottom: 8 }}>
                  Submitted: {c.application_date || c.created_at?.slice(0, 10)} | Location: {c.village_name ? `${c.village_name}, ` : ""}{c.block_name}, {c.district_name}, {c.state_name} | Area: {c.land_area_claimed_ha ?? "—"} ha
                </div>

                {c.officer_remarks && (
                  <div className="notice-banner" style={{ marginBottom: 8 }}>
                    <span><strong>Officer Remarks:</strong> {c.officer_remarks}</span>
                  </div>
                )}

                {((c.requested_documents && c.requested_documents.length > 0) || c.claim_status === "returned_for_correction") && (
                  <div className="panel" style={{ background: "rgba(245, 158, 11, 0.08)", borderColor: "#f59e0b", marginBottom: 8 }}>
                    <div style={{ fontWeight: 700, color: "#f59e0b", display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
                      <AlertTriangle size={14} /> Action Required — Requested Documents / Clarification
                    </div>
                    {c.requested_documents && c.requested_documents.length > 0 && (
                      <div style={{ fontSize: 12, marginBottom: 6 }}>Requested: {c.requested_documents.join(", ")}</div>
                    )}
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                      <input
                        className="input-dark"
                        style={{ flex: 1, minWidth: 220 }}
                        placeholder="Add clarification note..."
                        value={correctionRemarks[c.id] || ""}
                        onChange={(e) => setCorrectionRemarks((p) => ({ ...p, [c.id]: e.target.value }))}
                      />
                      <label className="btn btn-sm">
                        <Upload size={12} /> Attach Proof ({(correctionDocs[c.id] || []).length})
                        <input
                          type="file"
                          hidden
                          onChange={(e) => {
                            const f = e.target.files?.[0];
                            if (f) handleUploadSupportingFile(f, "Requested Clarification Proof", { correctionClaimId: c.id });
                          }}
                        />
                      </label>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => handleCorrectionSubmit(c.id)}>
                        Submit Clarification
                      </button>
                    </div>
                  </div>
                )}

                {/* Uploaded documents */}
                {c.documents && c.documents.length > 0 && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 8 }}>
                    {c.documents.map((doc) => (
                      <button
                        key={doc.id}
                        type="button"
                        className="btn btn-sm"
                        onClick={() => downloadPrivateDoc(doc.id, doc.original_filename)}
                      >
                        <Download size={11} /> {doc.original_filename} ({doc.verification_status})
                      </button>
                    ))}
                  </div>
                )}

                {/* Status Timeline */}
                {c.history && c.history.length > 0 && (
                  <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 8 }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-secondary)", marginBottom: 4 }}>Application Timeline</div>
                    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                      {c.history.map((h) => (
                        <div key={h.id} style={{ fontSize: 11, borderLeft: "2px solid #00d6b5", paddingLeft: 8 }}>
                          <strong>{h.to_status}</strong> ({h.to_stage}) — {h.remarks || "Updated"}{" "}
                          <span style={{ color: "var(--text-muted)" }}>{h.changed_at?.slice(0, 16).replace("T", " ")}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 4: COMPLAINTS & GRIEVANCES */}
      {activeTab === "complaints" && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1.1fr", gap: 14 }}>
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title"><MessageSquareWarning size={16} color="#00d6b5" /> Submit Complaint / Grievance</span>
            </div>
            {!user ? (
              <div className="warn-banner">Please sign in to submit and track complaints.</div>
            ) : (
              <form onSubmit={handleComplaintSubmit} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                  <div>
                    <label className="field-label">Complaint Category *</label>
                    <select className="select-dark" value={cmpCategory} onChange={(e) => setCmpCategory(e.target.value)}>
                      <option value="delay_in_verification">Delay in Verification</option>
                      <option value="boundary_dispute">Boundary / Land Dispute</option>
                      <option value="missing_record_issue">Missing Record / Remand Issue</option>
                      <option value="eviction_threat">Unlawful Eviction Threat (Sec 4(5))</option>
                      <option value="document_request">Document Request Clarification</option>
                      <option value="title_correction">Patta / Title Correction</option>
                      <option value="other">Other Grievance</option>
                    </select>
                  </div>
                  <div>
                    <label className="field-label">Related Claim Ref # (Optional)</label>
                    <input className="input-dark" value={cmpClaimRef} onChange={(e) => setCmpClaimRef(e.target.value)} placeholder="e.g. FRA-AP-IFR-..." />
                  </div>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                  <div>
                    <label className="field-label">Contact Number *</label>
                    <input className="input-dark" required value={cmpContact} onChange={(e) => setCmpContact(e.target.value)} />
                  </div>
                  <div>
                    <label className="field-label">Address *</label>
                    <input className="input-dark" required value={cmpAddress} onChange={(e) => setCmpAddress(e.target.value)} />
                  </div>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6 }}>
                  <select className="select-dark" value={cmpStateId} onChange={(e) => setCmpStateId(e.target.value)}>
                    <option value="">State (Optional)</option>
                    {states.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                  <select className="select-dark" value={cmpDistrictId} onChange={(e) => setCmpDistrictId(e.target.value)} disabled={!cmpStateId}>
                    <option value="">District</option>
                    {cmpDistricts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                  </select>
                  <select className="select-dark" value={cmpBlockId} onChange={(e) => setCmpBlockId(e.target.value)} disabled={!cmpDistrictId}>
                    <option value="">Block</option>
                    {cmpBlocks.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="field-label">Complaint Description *</label>
                  <textarea className="textarea-dark" rows={3} required minLength={10} value={cmpDesc} onChange={(e) => setCmpDesc(e.target.value)} placeholder="Describe your grievance clearly..." />
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <label className="btn btn-sm">
                    <Upload size={12} /> Attach Supporting Doc ({cmpDocIds.length})
                    <input
                      type="file"
                      hidden
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) handleUploadSupportingFile(f, "Complaint Evidence", "complaint");
                      }}
                    />
                  </label>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={submittingCmp}>
                    {submittingCmp ? "Submitting..." : "Submit Grievance"}
                  </button>
                </div>
              </form>
            )}
          </div>

          <div className="panel">
            <div className="panel-header">
              <span className="panel-title">My Grievance Tracker ({myComplaints.length})</span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 480, overflowY: "auto" }}>
              {myComplaints.length === 0 ? (
                <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>No complaints submitted yet.</div>
              ) : (
                myComplaints.map((cp) => (
                  <div key={cp.id} className="panel" style={{ background: "var(--bg-panel-elevated)", padding: 10 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <strong style={{ color: "#00d6b5" }}>{cp.complaint_number}</strong>
                      <span className={`badge ${cp.status === "resolved" || cp.status === "closed" ? "badge-green" : "badge-amber"}`}>
                        {cp.status}
                      </span>
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 3 }}>
                      {cp.category} | Filed: {cp.submission_date} {cp.claim_number_ref ? `| Claim: ${cp.claim_number_ref}` : ""}
                    </div>
                    <div style={{ fontSize: 12, marginTop: 5 }}>{cp.description}</div>
                    {(cp.officer_remarks || cp.resolution_notes) && (
                      <div style={{ fontSize: 11, color: "#6ee7b7", marginTop: 6, borderTop: "1px solid var(--border-subtle)", paddingTop: 4 }}>
                        <strong>Official Response:</strong> {cp.resolution_notes || cp.officer_remarks}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: PUBLIC INFORMATION */}
      {activeTab === "public" && (
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title"><FileText size={16} color="#00d6b5" /> Publicly Available FRA Statistics & Reports</span>
          </div>
          <div className="kpi-grid" style={{ marginBottom: 14 }}>
            <div className="kpi-card">
              <div className="kpi-label">National Claims Received (MPR)</div>
              <div className="kpi-value">{summary?.mpr_summary?.total_claims_received?.toLocaleString("en-IN") || "—"}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Titles Distributed</div>
              <div className="kpi-value" style={{ color: "#10b981" }}>{summary?.mpr_summary?.total_titles_distributed?.toLocaleString("en-IN") || "—"}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Distribution Rate</div>
              <div className="kpi-value" style={{ color: "#00d6b5" }}>{summary?.mpr_summary?.pct_titles_distributed ?? "—"}%</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Forest Land Settled</div>
              <div className="kpi-value" style={{ color: "#22d3ee" }}>{summary?.mpr_summary?.total_land_ha?.toLocaleString("en-IN") || "—"} Ha</div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <Link to="/atlas" className="btn btn-primary btn-sm"><MapIcon size={13} /> Explore 3D Geospatial Atlas</Link>
            <Link to="/reports" className="btn btn-sm"><Download size={13} /> Public Reports Repository</Link>
          </div>
        </div>
      )}
    </div>
  );
};

export default ViewerPortalPage;
