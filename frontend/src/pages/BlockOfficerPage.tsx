import React, { useCallback, useEffect, useState } from "react";
import {
  Building2,
  CheckCircle2,
  CheckSquare,
  ClipboardCheck,
  Download,
  FileText,
  Map as MapIcon,
  MessageSquareWarning,
  ShieldCheck,
  Trees,
} from "lucide-react";
import { AtlasMap, LayerFeatureCollection } from "../components/AtlasMap";
import { API_ORIGIN, api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useRealtime } from "../contexts/RealtimeContext";
import { useToast } from "../contexts/ToastContext";
import { AssignedBlockItem, ClaimItem, ComplaintItem } from "../types";

interface VillageStatRow {
  village_id: number;
  name: string;
  population?: number | null;
  st_population?: number | null;
  households?: number | null;
  forest_area_ha?: number | null;
  agricultural_land_ha?: number | null;
  total_claims: number;
  ifr_claims: number;
  cr_claims: number;
  cfr_claims: number;
  approved_claims: number;
  pending_claims: number;
  progress_pct: number;
}

interface BlockOverviewPayload {
  assigned_blocks: AssignedBlockItem[];
  active_block: AssignedBlockItem;
  kpis: {
    total_villages: number;
    total_claims: number;
    submitted_claims: number;
    under_verification: number;
    pending_higher_authority: number;
    approved_claims: number;
    rejected_claims: number;
    returned_claims: number;
    ifr_claims: number;
    cr_claims: number;
    cfr_claims: number;
    field_verified_count: number;
    pending_tasks: number;
    open_complaints: number;
    total_complaints: number;
  };
  villages: VillageStatRow[];
  claims: ClaimItem[];
  recent_applicant_submissions: ClaimItem[];
  complaints: ComplaintItem[];
  tasks: Array<{
    id: number;
    title: string;
    description?: string;
    task_type: string;
    claim_id?: number;
    status: string;
    priority: string;
    due_date?: string;
  }>;
}

interface ClaimDetailDocs {
  claim: ClaimItem;
  documents: Array<{
    id: number;
    original_filename: string;
    file_type: string;
    verification_status: string;
  }>;
  history: Array<{
    id: number;
    from_status?: string;
    to_status: string;
    to_stage: string;
    remarks?: string;
    changed_at?: string;
  }>;
}

export const BlockOfficerPage: React.FC = () => {
  const { user } = useAuth();
  const { claimsVersion, complaintsVersion, tasksVersion } = useRealtime();
  const { pushToast } = useToast();

  const [selectedBlockId, setSelectedBlockId] = useState<number | undefined>(
    user?.assigned_blocks?.[0]?.id || user?.assigned_block_id || undefined
  );
  const [data, setData] = useState<BlockOverviewPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"claims" | "villages" | "complaints" | "map">("claims");

  // Claim workbench selection
  const [selectedClaim, setSelectedClaim] = useState<ClaimDetailDocs | null>(null);
  const [fieldNotes, setFieldNotes] = useState("");
  const [officerRemarks, setOfficerRemarks] = useState("");
  const [requestedDocInput, setRequestedDocInput] = useState("");
  const [nextStatus, setNextStatus] = useState("under_verification");
  const [boundaryVerified, setBoundaryVerified] = useState(true);

  // Complaint workbench
  const [cmpStatusMap, setCmpStatusMap] = useState<Record<number, string>>({});
  const [cmpNotesMap, setCmpNotesMap] = useState<Record<number, string>>({});

  // Block 3D Map state
  const [mapViewMode, setMapViewMode] = useState<"2d" | "3d">("3d");
  const [blockBoundary, setBlockBoundary] = useState<GeoJSON.Feature | null>(null);
  const [blockBbox, setBlockBbox] = useState<[number, number, number, number] | null>(null);
  const [layerData, setLayerData] = useState<Record<string, LayerFeatureCollection>>({});

  const loadOverview = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<BlockOverviewPayload>("/api/block-officer/overview", {
        params: selectedBlockId ? { block_id: selectedBlockId } : {},
      });
      setData(res.data);
      if (!selectedBlockId && res.data.active_block?.id) {
        setSelectedBlockId(res.data.active_block.id);
      }
    } catch (err) {
      pushToast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  }, [selectedBlockId, pushToast]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview, claimsVersion, complaintsVersion, tasksVersion]);

  // Load 3D Map boundary & layers for active block
  useEffect(() => {
    const bid = data?.active_block?.id;
    if (!bid) return;
    api.get<{ bbox: [number, number, number, number]; geojson: GeoJSON.Feature | null }>("/api/gis/boundary", {
      params: { block_id: bid },
    }).then((r) => {
      setBlockBbox(r.data.bbox || null);
      setBlockBoundary(r.data.geojson || null);
    });

    const layers = ["blocks", "villages", "claims_ifr", "claims_cr", "claims_cfr", "forest_cover"];
    Promise.all(
      layers.map((lid) =>
        api
          .get<LayerFeatureCollection>(`/api/gis/layers/${lid}`, { params: { block_id: bid } })
          .then((r) => [lid, r.data] as const)
      )
    ).then((entries) => {
      const next: Record<string, LayerFeatureCollection> = {};
      for (const [k, v] of entries) next[k] = v;
      setLayerData(next);
    });
  }, [data?.active_block?.id, claimsVersion]);

  const openClaimDetail = async (claimId: number) => {
    try {
      const res = await api.get<ClaimDetailDocs>(`/api/claims/${claimId}`);
      setSelectedClaim(res.data);
      setFieldNotes(res.data.claim.field_verification_notes || "");
      setOfficerRemarks(res.data.claim.officer_remarks || "");
      setRequestedDocInput((res.data.claim.requested_documents || []).join(", "));
      setBoundaryVerified(Boolean(res.data.claim.boundary_verified));
      setNextStatus(
        res.data.claim.claim_status === "submitted"
          ? "under_verification"
          : res.data.claim.claim_status
      );
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const submitFieldVerification = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedClaim) return;
    const reqDocs = requestedDocInput
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    try {
      await api.post(`/api/claims/${selectedClaim.claim.id}/field-verification`, {
        field_verification_notes: fieldNotes,
        officer_remarks: officerRemarks || null,
        to_status: nextStatus,
        requested_documents: reqDocs,
        boundary_verified: boundaryVerified,
      });
      pushToast("Field verification & status synced with Applicant and Super Admin.", "success");
      await openClaimDetail(selectedClaim.claim.id);
      await loadOverview();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const verifyDoc = async (docId: number) => {
    try {
      await api.post(`/api/documents/${docId}/verify`, { verified_fields: { verified_by_block_officer: true } });
      pushToast("Document marked verified.", "success");
      if (selectedClaim) await openClaimDetail(selectedClaim.claim.id);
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

  const updateComplaint = async (cpId: number) => {
    try {
      await api.patch(`/api/complaints/${cpId}`, {
        status: cmpStatusMap[cpId] || "under_review",
        resolution_notes: cmpNotesMap[cpId] || "Reviewed by Block Officer",
      });
      pushToast("Complaint updated & applicant notified.", "success");
      await loadOverview();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const updateTaskStatus = async (taskId: number, status: string) => {
    try {
      await api.patch(`/api/tasks/${taskId}`, { status });
      pushToast(`Task updated to ${status}.`, "success");
      await loadOverview();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  if (loading && !data) {
    return (
      <div className="page-container">
        <div className="panel">Loading assigned Block Officer workspace...</div>
      </div>
    );
  }

  const assignedBlocks = data?.assigned_blocks || [];
  const activeBlock = data?.active_block;
  const kpis = data?.kpis;

  return (
    <div className="page-container">
      {/* Block Officer Header & Multi-Block Selector */}
      <div className="panel" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Building2 size={20} color="#00d6b5" />
            <h1 style={{ margin: 0, fontSize: 19 }}>
              Block Officer Dashboard — {activeBlock?.name || "Assigned Block"}
            </h1>
            <span className="badge badge-teal">
              {activeBlock?.district_name}, {activeBlock?.state_name}
            </span>
          </div>
          <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 3 }}>
            Strictly scoped to assigned jurisdiction ({assignedBlocks.length} assigned block{assignedBlocks.length === 1 ? "" : "s"}). Final title approval rests with DLC (Sec 6).
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          {assignedBlocks.length > 1 ? (
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>Switch Assigned Block:</span>
              <select
                className="select-dark"
                style={{ width: 200 }}
                value={activeBlock?.id || ""}
                onChange={(e) => {
                  setSelectedBlockId(Number(e.target.value));
                  setSelectedClaim(null);
                }}
              >
                {assignedBlocks.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} ({b.district_name})
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <span className="badge badge-green">Locked to: {activeBlock?.name}</span>
          )}
          <a
            href={`${API_ORIGIN}/api/reports/download?report_type=district&format=csv${activeBlock?.district_id ? `&district_id=${activeBlock.district_id}` : ""}`}
            target="_blank"
            rel="noreferrer"
            className="btn btn-sm"
          >
            <Download size={12} /> Block CSV Summary
          </a>
        </div>
      </div>

      {/* Block KPI Grid */}
      {kpis && (
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Villages in Block</div>
            <div className="kpi-value">{kpis.total_villages}</div>
            <div className="kpi-sub">Active FRA Monitoring</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Total Claims</div>
            <div className="kpi-value">{kpis.total_claims}</div>
            <div className="kpi-sub">IFR: {kpis.ifr_claims} | CR: {kpis.cr_claims} | CFR: {kpis.cfr_claims}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Pending / Under Verification</div>
            <div className="kpi-value" style={{ color: "#f59e0b" }}>
              {kpis.submitted_claims + kpis.under_verification + kpis.returned_claims}
            </div>
            <div className="kpi-sub">Submitted: {kpis.submitted_claims} | Returned: {kpis.returned_claims}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Forwarded / Decided</div>
            <div className="kpi-value" style={{ color: "#10b981" }}>
              {kpis.pending_higher_authority + kpis.approved_claims}
            </div>
            <div className="kpi-sub">At SDLC/DLC: {kpis.pending_higher_authority} | Approved: {kpis.approved_claims}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Field Verified / Grievances</div>
            <div className="kpi-value" style={{ color: "#22d3ee" }}>{kpis.field_verified_count}</div>
            <div className="kpi-sub">Open Complaints: {kpis.open_complaints} | Tasks: {kpis.pending_tasks}</div>
          </div>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${activeTab === "claims" ? "active" : ""}`} onClick={() => setActiveTab("claims")}>
          <ClipboardCheck size={13} /> Claims & Field Verification ({data?.claims.length || 0})
        </button>
        <button type="button" className={`tab-btn ${activeTab === "villages" ? "active" : ""}`} onClick={() => setActiveTab("villages")}>
          <Trees size={13} /> Village Monitoring ({data?.villages.length || 0})
        </button>
        <button type="button" className={`tab-btn ${activeTab === "complaints" ? "active" : ""}`} onClick={() => setActiveTab("complaints")}>
          <MessageSquareWarning size={13} /> Block Grievances ({data?.complaints.length || 0})
        </button>
        <button type="button" className={`tab-btn ${activeTab === "map" ? "active" : ""}`} onClick={() => setActiveTab("map")}>
          <MapIcon size={13} /> Block 3D Map & Tasks ({data?.tasks.length || 0})
        </button>
      </div>

      {/* TAB 1: CLAIMS & FIELD VERIFICATION WORKBENCH */}
      {activeTab === "claims" && (
        <div style={{ display: "grid", gridTemplateColumns: selectedClaim ? "1.15fr 1fr" : "1fr", gap: 14 }}>
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title"><FileText size={16} color="#00d6b5" /> Claims in {activeBlock?.name} Block</span>
              <span className="badge badge-teal">{data?.recent_applicant_submissions.length || 0} Citizen Portal Submissions</span>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Claim #</th>
                    <th>Applicant</th>
                    <th>Village</th>
                    <th>Type / Area</th>
                    <th>Stage & Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(data?.claims || []).map((c) => (
                    <tr key={c.id}>
                      <td><strong>{c.claim_number}</strong></td>
                      <td>
                        {c.applicant_name}
                        {c.contact_number && <div style={{ fontSize: 10, color: "var(--text-secondary)" }}>{c.contact_number}</div>}
                      </td>
                      <td>{c.village_name || "—"}</td>
                      <td>{c.claim_type} ({c.land_area_claimed_ha ?? "—"} ha)</td>
                      <td>
                        <span className={`badge ${c.claim_status === "approved" ? "badge-green" : c.claim_status === "rejected" ? "badge-red" : "badge-amber"}`}>
                          {c.claim_status}
                        </span>
                        <div style={{ fontSize: 10, color: "var(--text-secondary)" }}>{c.processing_stage}</div>
                      </td>
                      <td>
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => openClaimDetail(c.id)}>
                          Review & Verify
                        </button>
                      </td>
                    </tr>
                  ))}
                  {(data?.claims || []).length === 0 && (
                    <tr>
                      <td colSpan={6} style={{ color: "var(--text-secondary)" }}>No claims filed in {activeBlock?.name} Block yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {selectedClaim && (
            <div className="panel">
              <div className="panel-header">
                <span className="panel-title">Review: {selectedClaim.claim.claim_number}</span>
                <button type="button" className="btn btn-sm" onClick={() => setSelectedClaim(null)}>Close</button>
              </div>
              <div style={{ fontSize: 12, display: "flex", flexDirection: "column", gap: 6, marginBottom: 10 }}>
                <div><strong>Applicant:</strong> {selectedClaim.claim.applicant_name} | <strong>Contact:</strong> {selectedClaim.claim.contact_number || "—"}</div>
                <div><strong>Address:</strong> {selectedClaim.claim.residential_address || "—"}</div>
                <div><strong>Description:</strong> {selectedClaim.claim.claim_description || selectedClaim.claim.officer_remarks || "—"}</div>
              </div>

              {/* Uploaded Supporting Documents */}
              <div className="panel" style={{ background: "var(--bg-panel-elevated)", marginBottom: 10 }}>
                <div style={{ fontWeight: 700, fontSize: 12, color: "#00d6b5", marginBottom: 6 }}>
                  Uploaded Supporting Documents ({selectedClaim.documents.length})
                </div>
                {selectedClaim.documents.length === 0 ? (
                  <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>No documents attached.</div>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {selectedClaim.documents.map((doc) => (
                      <div key={doc.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, fontSize: 11 }}>
                        <span>{doc.original_filename} <span className="badge badge-slate">{doc.verification_status}</span></span>
                        <div style={{ display: "flex", gap: 4 }}>
                          <button type="button" className="btn btn-sm" onClick={() => downloadPrivateDoc(doc.id, doc.original_filename)}>
                            <Download size={11} /> View
                          </button>
                          {doc.verification_status !== "verified" && (
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => verifyDoc(doc.id)}>
                              <CheckCircle2 size={11} /> Verify
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Field Verification & Forward Form */}
              <form onSubmit={submitFieldVerification} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div>
                  <label className="field-label">Field Verification Findings *</label>
                  <textarea className="textarea-dark" rows={2} required value={fieldNotes} onChange={(e) => setFieldNotes(e.target.value)} placeholder="On-site FRC inspection details, boundary GPS verification, physical evidence observed..." />
                </div>
                <div>
                  <label className="field-label">Officer Observations / Remarks</label>
                  <input className="input-dark" value={officerRemarks} onChange={(e) => setOfficerRemarks(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">Request Missing Documents (comma-separated, notifies applicant)</label>
                  <input className="input-dark" value={requestedDocInput} onChange={(e) => setRequestedDocInput(e.target.value)} placeholder="e.g. Gram Sabha Resolution Copy, Elder Statement" />
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr auto", gap: 8, alignItems: "center" }}>
                  <div>
                    <label className="field-label">Permitted Processing Status</label>
                    <select className="select-dark" value={nextStatus} onChange={(e) => setNextStatus(e.target.value)}>
                      <option value="under_verification">Under Verification (Block / FRC)</option>
                      <option value="pending_gram_sabha">Pending at Gram Sabha</option>
                      <option value="pending_sdlc">Verify & Forward to SDLC (Higher Authority)</option>
                      <option value="pending_dlc">Forward to DLC</option>
                      <option value="returned_for_correction">Request Additional Documents / Correction</option>
                    </select>
                  </div>
                  <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11, marginTop: 14 }}>
                    <input type="checkbox" checked={boundaryVerified} onChange={(e) => setBoundaryVerified(e.target.checked)} />
                    Boundary Verified
                  </label>
                </div>
                <div className="notice-banner" style={{ fontSize: 11 }}>
                  <ShieldCheck size={14} color="#00d6b5" />
                  <span>Statutory Safeguard: Final Patta approval/rejection is reserved for the District Level Committee (DLC).</span>
                </div>
                <button type="submit" className="btn btn-primary btn-sm">
                  Save Field Verification & Update Status
                </button>
              </form>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: VILLAGE MONITORING */}
      {activeTab === "villages" && (
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title"><Trees size={16} color="#00d6b5" /> Village-Wise FRA Monitoring — {activeBlock?.name}</span>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Village Name</th>
                  <th>Population (ST)</th>
                  <th>Forest / Agri (Ha)</th>
                  <th>Total Claims</th>
                  <th>IFR / CR / CFR</th>
                  <th>Approved / Pending</th>
                  <th>Progress</th>
                </tr>
              </thead>
              <tbody>
                {(data?.villages || []).map((v) => (
                  <tr key={v.village_id}>
                    <td><strong>{v.name}</strong></td>
                    <td>{v.population ?? "—"} ({v.st_population ?? "—"})</td>
                    <td>{v.forest_area_ha ?? "—"} / {v.agricultural_land_ha ?? "—"}</td>
                    <td><strong>{v.total_claims}</strong></td>
                    <td>{v.ifr_claims} / {v.cr_claims} / {v.cfr_claims}</td>
                    <td><span style={{ color: "#10b981" }}>{v.approved_claims}</span> / <span style={{ color: "#f59e0b" }}>{v.pending_claims}</span></td>
                    <td>{v.progress_pct}%</td>
                  </tr>
                ))}
                {(data?.villages || []).length === 0 && (
                  <tr>
                    <td colSpan={7} style={{ color: "var(--text-secondary)" }}>No village rows registered for this block.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: COMPLAINTS & GRIEVANCES */}
      {activeTab === "complaints" && (
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title"><MessageSquareWarning size={16} color="#00d6b5" /> Block Complaints & Grievances</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {(data?.complaints || []).map((cp) => (
              <div key={cp.id} className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <div>
                    <strong style={{ color: "#00d6b5" }}>{cp.complaint_number}</strong> — {cp.applicant_name} ({cp.contact_number})
                    <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                      Category: {cp.category} | Filed: {cp.submission_date} {cp.claim_number_ref ? `| Ref: ${cp.claim_number_ref}` : ""}
                    </div>
                  </div>
                  <span className={`badge ${cp.status === "resolved" || cp.status === "closed" ? "badge-green" : "badge-amber"}`}>
                    {cp.status}
                  </span>
                </div>
                <div style={{ fontSize: 12, marginTop: 6 }}>{cp.description}</div>
                <div style={{ display: "flex", gap: 8, marginTop: 8, flexWrap: "wrap", alignItems: "center" }}>
                  <select
                    className="select-dark"
                    style={{ width: 170 }}
                    value={cmpStatusMap[cp.id] || cp.status}
                    onChange={(e) => setCmpStatusMap((p) => ({ ...p, [cp.id]: e.target.value }))}
                  >
                    <option value="submitted">Submitted</option>
                    <option value="under_review">Under Review</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="escalated">Escalate to DLC/Admin</option>
                  </select>
                  <input
                    className="input-dark"
                    style={{ flex: 1, minWidth: 220 }}
                    placeholder="Add officer resolution notes..."
                    value={cmpNotesMap[cp.id] ?? cp.resolution_notes ?? ""}
                    onChange={(e) => setCmpNotesMap((p) => ({ ...p, [cp.id]: e.target.value }))}
                  />
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => updateComplaint(cp.id)}>
                    Update Grievance
                  </button>
                </div>
              </div>
            ))}
            {(data?.complaints || []).length === 0 && (
              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>No grievances in this block.</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: BLOCK 3D GIS MAP & TASKS */}
      {activeTab === "map" && (
        <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 14 }}>
          <div className="panel" style={{ padding: 8 }}>
            <AtlasMap
              viewMode={mapViewMode}
              onViewModeChange={setMapViewMode}
              enabledLayers={{
                blocks: true,
                villages: true,
                claims_ifr: true,
                claims_cr: true,
                claims_cfr: true,
                forest_cover: true,
              }}
              layerData={layerData}
              focusBounds={blockBbox}
              selectedBoundary={blockBoundary}
              toolMode="none"
              measureCoords={[]}
              onMapCoordinateClick={() => {}}
              showLegend={false}
              onToggleLegend={() => {}}
              onClearMeasure={() => {}}
              height="480px"
            />
          </div>
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title"><CheckSquare size={15} color="#00d6b5" /> Assigned Block Tasks ({data?.tasks.length || 0})</span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {(data?.tasks || []).map((tk) => (
                <div key={tk.id} className="panel" style={{ background: "var(--bg-panel-elevated)", padding: 10 }}>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <strong style={{ fontSize: 12 }}>{tk.title}</strong>
                    <span className={`badge ${tk.status === "completed" ? "badge-green" : "badge-amber"}`}>{tk.status}</span>
                  </div>
                  {tk.description && <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 3 }}>{tk.description}</div>}
                  {tk.status !== "completed" && (
                    <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                      <button type="button" className="btn btn-sm" onClick={() => updateTaskStatus(tk.id, "in_progress")}>Start</button>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => updateTaskStatus(tk.id, "completed")}>Complete</button>
                    </div>
                  )}
                </div>
              ))}
              {(data?.tasks || []).length === 0 && (
                <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>No pending tasks in this block.</div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default BlockOfficerPage;
