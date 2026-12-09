import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  Building2,
  CheckCircle2,
  MessageSquareWarning,
  Shield,
  UserPlus,
  Users,
} from "lucide-react";
import { api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useRealtime } from "../contexts/RealtimeContext";
import { useToast } from "../contexts/ToastContext";
import { AuthUser, BlockItem, ClaimItem, ComplaintItem, DistrictItem, StateItem } from "../types";

interface AdminOverviewPayload {
  mpr_baseline: {
    total_claims_received: number;
    total_titles_distributed: number;
    pct_titles_distributed: number;
  };
  kpis: {
    total_claims: number;
    ifr_claims: number;
    cr_claims: number;
    cfr_claims: number;
    submitted: number;
    pending_verification: number;
    approved: number;
    rejected: number;
    delayed_applications: number;
    applicant_submissions: number;
    complaints_total: number;
    complaints_open: number;
    pending_tasks: number;
  };
  district_stats: Array<{ district_id: number; district_name: string; state_name: string; live_claims: number }>;
  block_stats: Array<{ block_id: number; block_name: string; district_name: string; live_claims: number }>;
  recent_applicant_submissions: ClaimItem[];
  delayed_claims: ClaimItem[];
  complaints: ComplaintItem[];
  block_officer_activities: Array<{
    id: number;
    username?: string;
    action: string;
    entity_type: string;
    entity_id?: string;
    details?: Record<string, unknown>;
    created_at?: string;
  }>;
  recent_activities: Array<{
    id: number;
    username?: string;
    user_role?: string;
    action: string;
    entity_type: string;
    entity_id?: string;
    created_at?: string;
  }>;
}

export const AdminGovernancePage: React.FC = () => {
  const { isAdmin } = useAuth();
  const { adminVersion, claimsVersion, complaintsVersion } = useRealtime();
  const { pushToast } = useToast();

  const [tab, setTab] = useState<"monitoring" | "officers" | "complaints" | "activity">("monitoring");
  const [overview, setOverview] = useState<AdminOverviewPayload | null>(null);
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [blocks, setBlocks] = useState<BlockItem[]>([]);

  // Create officer form
  const [newUsername, setNewUsername] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newFullName, setNewFullName] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState("block_officer");
  const [selectedStateId, setSelectedStateId] = useState("");
  const [selectedDistrictId, setSelectedDistrictId] = useState("");
  const [selectedBlockIds, setSelectedBlockIds] = useState<number[]>([]);

  // Multi-block assignment modal/inline state
  const [editingOfficer, setEditingOfficer] = useState<AuthUser | null>(null);
  const [editStateId, setEditStateId] = useState("");
  const [editDistrictId, setEditDistrictId] = useState("");
  const [editBlockIds, setEditBlockIds] = useState<number[]>([]);
  const [editBlocksPool, setEditBlocksPool] = useState<BlockItem[]>([]);

  // Complaint updates
  const [cmpStatusMap, setCmpStatusMap] = useState<Record<number, string>>({});
  const [cmpNotesMap, setCmpNotesMap] = useState<Record<number, string>>({});

  const loadData = useCallback(async () => {
    if (!isAdmin) return;
    try {
      const [ovRes, uRes, sRes] = await Promise.all([
        api.get<AdminOverviewPayload>("/api/admin/overview"),
        api.get<{ items: AuthUser[] }>("/api/admin/users"),
        api.get<{ items: StateItem[] }>("/api/states", { params: { fra_only: true } }),
      ]);
      setOverview(ovRes.data);
      setUsers(uRes.data.items || []);
      setStates(sRes.data.items || []);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  }, [isAdmin, pushToast]);

  useEffect(() => {
    loadData();
  }, [loadData, adminVersion, claimsVersion, complaintsVersion]);

  useEffect(() => {
    if (!selectedStateId) {
      setDistricts([]);
      setBlocks([]);
      return;
    }
    api.get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: selectedStateId } }).then((r) => setDistricts(r.data.items || []));
  }, [selectedStateId]);

  useEffect(() => {
    if (!selectedDistrictId) {
      setBlocks([]);
      return;
    }
    api.get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: selectedDistrictId } }).then((r) => setBlocks(r.data.items || []));
  }, [selectedDistrictId]);

  useEffect(() => {
    if (!editDistrictId) return;
    api.get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: editDistrictId } }).then((r) => setEditBlocksPool(r.data.items || []));
  }, [editDistrictId]);

  const toggleNewBlock = (bid: number) => {
    setSelectedBlockIds((prev) => (prev.includes(bid) ? prev.filter((x) => x !== bid) : [...prev, bid]));
  };

  const toggleEditBlock = (bid: number) => {
    setEditBlockIds((prev) => (prev.includes(bid) ? prev.filter((x) => x !== bid) : [...prev, bid]));
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/admin/officers", {
        username: newUsername,
        email: newEmail,
        full_name: newFullName,
        password: newPassword,
        role: newRole,
        block_ids: selectedBlockIds,
        assigned_state_id: selectedStateId ? Number(selectedStateId) : null,
        assigned_district_id: selectedDistrictId ? Number(selectedDistrictId) : null,
      });
      pushToast(`Created ${newRole} account (${newUsername}).`, "success");
      setNewUsername("");
      setNewEmail("");
      setNewFullName("");
      setNewPassword("");
      setSelectedBlockIds([]);
      await loadData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const openBlockAssigner = (u: AuthUser) => {
    setEditingOfficer(u);
    setEditBlockIds((u.assigned_blocks || []).map((b) => b.id));
    const sid = u.assigned_state_id ? String(u.assigned_state_id) : "";
    const did = u.assigned_district_id ? String(u.assigned_district_id) : "";
    setEditStateId(sid);
    setEditDistrictId(did);
    if (sid) {
      api.get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: sid } }).then((r) => setDistricts(r.data.items || []));
    }
    if (did) {
      api.get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: did } }).then((r) => setEditBlocksPool(r.data.items || []));
    }
  };

  const saveOfficerBlocks = async () => {
    if (!editingOfficer) return;
    try {
      await api.put(`/api/admin/users/${editingOfficer.id}/blocks`, { block_ids: editBlockIds });
      pushToast(`Updated block assignments for ${editingOfficer.full_name}.`, "success");
      setEditingOfficer(null);
      await loadData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const toggleUserActive = async (u: AuthUser) => {
    try {
      await api.patch(`/api/admin/users/${u.id}/status`, { is_active: !u.is_active });
      pushToast(`${u.username} is now ${!u.is_active ? "Active" : "Inactive"}.`, "success");
      await loadData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const handleUpdateComplaint = async (cpId: number) => {
    try {
      await api.patch(`/api/complaints/${cpId}`, {
        status: cmpStatusMap[cpId] || "under_review",
        resolution_notes: cmpNotesMap[cpId] || "Reviewed by Super Admin",
      });
      pushToast("Complaint updated & synchronized.", "success");
      await loadData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  if (!isAdmin) {
    return (
      <div className="page-container">
        <div className="warn-banner">Super Admin or State Admin credentials are required to access System Governance.</div>
      </div>
    );
  }

  const k = overview?.kpis;

  return (
    <div className="page-container">
      <div className="panel" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Shield size={20} color="#00d6b5" />
            <h1 style={{ margin: 0, fontSize: 19 }}>Super Admin System Governance & Live Portal Monitoring</h1>
            <span className="badge badge-teal">Country-Wide Access</span>
          </div>
          <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 2 }}>
            Manage Block Officers & multi-block assignments, monitor citizen submissions, complaints, delayed workflows & audit logs.
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Link to="/claims" className="btn btn-sm">Open Claims Workbench</Link>
          <Link to="/atlas" className="btn btn-primary btn-sm">Open 3D GIS Atlas</Link>
        </div>
      </div>

      {/* System KPIs */}
      {k && (
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Live Claims (IFR / CR / CFR)</div>
            <div className="kpi-value">{k.total_claims}</div>
            <div className="kpi-sub">IFR: {k.ifr_claims} | CR: {k.cr_claims} | CFR: {k.cfr_claims}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Pending Verification</div>
            <div className="kpi-value" style={{ color: "#f59e0b" }}>{k.pending_verification}</div>
            <div className="kpi-sub">Submitted: {k.submitted} | Citizen Portal: {k.applicant_submissions}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Approved / Rejected</div>
            <div className="kpi-value" style={{ color: "#10b981" }}>{k.approved} / {k.rejected}</div>
            <div className="kpi-sub">MPR Titles: {overview?.mpr_baseline.total_titles_distributed.toLocaleString("en-IN")}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Delayed (&gt;30 Days) & Tasks</div>
            <div className="kpi-value" style={{ color: "#ef4444" }}>{k.delayed_applications}</div>
            <div className="kpi-sub">Open Tasks: {k.pending_tasks}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Complaints & Grievances</div>
            <div className="kpi-value" style={{ color: "#22d3ee" }}>{k.complaints_open} / {k.complaints_total}</div>
            <div className="kpi-sub">Open / Total Grievances</div>
          </div>
        </div>
      )}

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === "monitoring" ? "active" : ""}`} onClick={() => setTab("monitoring")}>
          <Activity size={13} /> District/Block Stats & Submissions
        </button>
        <button type="button" className={`tab-btn ${tab === "officers" ? "active" : ""}`} onClick={() => setTab("officers")}>
          <Users size={13} /> Officers, Block Assignments & Accounts ({users.length})
        </button>
        <button type="button" className={`tab-btn ${tab === "complaints" ? "active" : ""}`} onClick={() => setTab("complaints")}>
          <MessageSquareWarning size={13} /> Grievances ({overview?.complaints.length || 0})
        </button>
        <button type="button" className={`tab-btn ${tab === "activity" ? "active" : ""}`} onClick={() => setTab("activity")}>
          <Shield size={13} /> Block Officer Activity & Audit Logs
        </button>
      </div>

      {/* TAB 1: MONITORING */}
      {tab === "monitoring" && overview && (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
            <div className="panel">
              <div className="panel-header"><span className="panel-title">District-Wise Live Claims</span></div>
              <div className="table-wrap" style={{ maxHeight: 250 }}>
                <table className="data-table">
                  <thead><tr><th>District</th><th>State</th><th>Live Claims</th></tr></thead>
                  <tbody>
                    {overview.district_stats.map((d) => (
                      <tr key={d.district_id}>
                        <td><strong>{d.district_name}</strong></td>
                        <td>{d.state_name}</td>
                        <td>{d.live_claims}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header"><span className="panel-title">Block-Wise Live Claims</span></div>
              <div className="table-wrap" style={{ maxHeight: 250 }}>
                <table className="data-table">
                  <thead><tr><th>Block</th><th>District</th><th>Live Claims</th></tr></thead>
                  <tbody>
                    {overview.block_stats.map((b) => (
                      <tr key={b.block_id}>
                        <td><strong>{b.block_name}</strong></td>
                        <td>{b.district_name}</td>
                        <td>{b.live_claims}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
            <div className="panel">
              <div className="panel-header">
                <span className="panel-title">Recent Citizen / Applicant Submissions ({overview.recent_applicant_submissions.length})</span>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>Claim #</th><th>Applicant</th><th>Block / District</th><th>Status</th></tr></thead>
                  <tbody>
                    {overview.recent_applicant_submissions.map((c) => (
                      <tr key={c.id}>
                        <td><strong>{c.claim_number}</strong></td>
                        <td>{c.applicant_name}</td>
                        <td>{c.block_name || "—"}, {c.district_name || "—"}</td>
                        <td><span className="badge badge-amber">{c.claim_status}</span></td>
                      </tr>
                    ))}
                    {overview.recent_applicant_submissions.length === 0 && (
                      <tr><td colSpan={4} style={{ color: "var(--text-secondary)" }}>No citizen submissions yet.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <span className="panel-title"><AlertTriangle size={15} color="#f59e0b" /> Delayed Applications (&gt;30 Days)</span>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>Claim #</th><th>Applicant</th><th>Applied</th><th>Stage</th></tr></thead>
                  <tbody>
                    {overview.delayed_claims.map((c) => (
                      <tr key={c.id}>
                        <td><strong>{c.claim_number}</strong></td>
                        <td>{c.applicant_name}</td>
                        <td>{c.application_date || c.created_at?.slice(0, 10)}</td>
                        <td><span className="badge badge-red">{c.processing_stage}</span></td>
                      </tr>
                    ))}
                    {overview.delayed_claims.length === 0 && (
                      <tr><td colSpan={4} style={{ color: "var(--text-secondary)" }}>No delayed claims over 30 days.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: OFFICERS & BLOCK ASSIGNMENTS */}
      {tab === "officers" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title"><UserPlus size={16} color="#00d6b5" /> Create Block Officer / Portal Account</span>
            </div>
            <form onSubmit={handleCreateUser} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div className="form-grid">
                <input className="input-dark" required placeholder="Username *" value={newUsername} onChange={(e) => setNewUsername(e.target.value)} />
                <input className="input-dark" required placeholder="Full Name *" value={newFullName} onChange={(e) => setNewFullName(e.target.value)} />
                <input className="input-dark" type="email" required placeholder="Email *" value={newEmail} onChange={(e) => setNewEmail(e.target.value)} />
                <input className="input-dark" type="password" required minLength={6} placeholder="Password (min 6 chars) *" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
              </div>
              <div className="form-grid">
                <select className="select-dark" value={newRole} onChange={(e) => setNewRole(e.target.value)}>
                  <option value="block_officer">Block Officer</option>
                  <option value="district_officer">District Officer (DLC)</option>
                  <option value="applicant">Viewer / Applicant</option>
                  <option value="readonly_user">Read-Only Viewer</option>
                </select>
                <select className="select-dark" value={selectedStateId} onChange={(e) => setSelectedStateId(e.target.value)}>
                  <option value="">Select State (for Block Officer)</option>
                  {states.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
                <select className="select-dark" value={selectedDistrictId} onChange={(e) => setSelectedDistrictId(e.target.value)} disabled={!selectedStateId}>
                  <option value="">Select District</option>
                  {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </div>
              {blocks.length > 0 && newRole === "block_officer" && (
                <div className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                  <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, color: "#00d6b5" }}>
                    Assign Block(s) to this Officer (multi-select):
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
                    {blocks.map((b) => (
                      <label key={b.id} style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 12 }}>
                        <input type="checkbox" checked={selectedBlockIds.includes(b.id)} onChange={() => toggleNewBlock(b.id)} />
                        <span>{b.name}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}
              <div>
                <button type="submit" className="btn btn-primary btn-sm">Create Account & Assign Blocks</button>
              </div>
            </form>
          </div>

          {editingOfficer && (
            <div className="panel" style={{ borderColor: "#00d6b5" }}>
              <div className="panel-header">
                <span className="panel-title"><Building2 size={15} color="#00d6b5" /> Assign Blocks for {editingOfficer.full_name} ({editingOfficer.username})</span>
                <button type="button" className="btn btn-sm" onClick={() => setEditingOfficer(null)}>Close</button>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 10 }}>
                <select className="select-dark" value={editStateId} onChange={(e) => {
                  setEditStateId(e.target.value);
                  setEditDistrictId("");
                  api.get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: e.target.value } }).then((r) => setDistricts(r.data.items || []));
                }}>
                  <option value="">Filter State</option>
                  {states.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
                <select className="select-dark" value={editDistrictId} onChange={(e) => setEditDistrictId(e.target.value)} disabled={!editStateId}>
                  <option value="">Filter District</option>
                  {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 10 }}>
                {editBlocksPool.map((b) => (
                  <label key={b.id} style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 12 }}>
                    <input type="checkbox" checked={editBlockIds.includes(b.id)} onChange={() => toggleEditBlock(b.id)} />
                    <span>{b.name}</span>
                  </label>
                ))}
              </div>
              <button type="button" className="btn btn-primary btn-sm" onClick={saveOfficerBlocks}>
                <CheckCircle2 size={13} /> Save Block Assignments ({editBlockIds.length} selected)
              </button>
            </div>
          )}

          <div className="panel">
            <div className="panel-header"><span className="panel-title">Registered Officers & Viewer/Applicant Accounts</span></div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr><th>Username</th><th>Full Name</th><th>Role / Portal</th><th>Assigned Blocks</th><th>Status</th><th>Actions</th></tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td><strong>{u.username}</strong></td>
                      <td>{u.full_name}<div style={{ fontSize: 10, color: "var(--text-secondary)" }}>{u.email}</div></td>
                      <td><span className="badge badge-teal">{u.role}</span></td>
                      <td>
                        {(u.assigned_blocks || []).length > 0
                          ? (u.assigned_blocks || []).map((b) => b.name).join(", ")
                          : "—"}
                      </td>
                      <td>
                        <span className={`badge ${u.is_active ? "badge-green" : "badge-red"}`}>
                          {u.is_active ? "Active" : "Disabled"}
                        </span>
                      </td>
                      <td style={{ display: "flex", gap: 6 }}>
                        {u.role === "block_officer" && (
                          <button type="button" className="btn btn-sm" onClick={() => openBlockAssigner(u)}>
                            Assign Blocks
                          </button>
                        )}
                        <button type="button" className="btn btn-sm" onClick={() => toggleUserActive(u)}>
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: COMPLAINTS */}
      {tab === "complaints" && overview && (
        <div className="panel">
          <div className="panel-header"><span className="panel-title">All Citizen Complaints & Grievances</span></div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {overview.complaints.map((cp) => (
              <div key={cp.id} className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <div>
                    <strong style={{ color: "#00d6b5" }}>{cp.complaint_number}</strong> — {cp.applicant_name} ({cp.contact_number})
                    <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                      {cp.block_name ? `${cp.block_name} Block, ` : ""}{cp.district_name || ""} | Category: {cp.category} | {cp.submission_date}
                    </div>
                  </div>
                  <span className={`badge ${cp.status === "resolved" || cp.status === "closed" ? "badge-green" : "badge-amber"}`}>{cp.status}</span>
                </div>
                <div style={{ fontSize: 12, marginTop: 6 }}>{cp.description}</div>
                <div style={{ display: "flex", gap: 8, marginTop: 8, flexWrap: "wrap" }}>
                  <select className="select-dark" style={{ width: 160 }} value={cmpStatusMap[cp.id] || cp.status} onChange={(e) => setCmpStatusMap((p) => ({ ...p, [cp.id]: e.target.value }))}>
                    <option value="submitted">Submitted</option>
                    <option value="under_review">Under Review</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </select>
                  <input className="input-dark" style={{ flex: 1, minWidth: 220 }} placeholder="Resolution notes..." value={cmpNotesMap[cp.id] ?? cp.resolution_notes ?? ""} onChange={(e) => setCmpNotesMap((p) => ({ ...p, [cp.id]: e.target.value }))} />
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => handleUpdateComplaint(cp.id)}>Save</button>
                </div>
              </div>
            ))}
            {overview.complaints.length === 0 && <div style={{ color: "var(--text-secondary)", fontSize: 12 }}>No complaints registered yet.</div>}
          </div>
        </div>
      )}

      {/* TAB 4: BLOCK OFFICER ACTIVITY & AUDIT LOGS */}
      {tab === "activity" && overview && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
          <div className="panel">
            <div className="panel-header"><span className="panel-title">Block Officer Actions Log</span></div>
            <div className="table-wrap" style={{ maxHeight: 380 }}>
              <table className="data-table">
                <thead><tr><th>Time</th><th>Officer</th><th>Action</th><th>Entity</th></tr></thead>
                <tbody>
                  {overview.block_officer_activities.map((a) => (
                    <tr key={a.id}>
                      <td>{a.created_at?.slice(0, 19).replace("T", " ")}</td>
                      <td><strong>{a.username}</strong></td>
                      <td><code>{a.action}</code></td>
                      <td>{a.entity_type} #{a.entity_id || "—"}</td>
                    </tr>
                  ))}
                  {overview.block_officer_activities.length === 0 && (
                    <tr><td colSpan={4} style={{ color: "var(--text-secondary)" }}>No Block Officer actions recorded yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header"><span className="panel-title">System-Wide Security & Audit Trail</span></div>
            <div className="table-wrap" style={{ maxHeight: 380 }}>
              <table className="data-table">
                <thead><tr><th>Time</th><th>User (Role)</th><th>Action</th><th>Entity</th></tr></thead>
                <tbody>
                  {overview.recent_activities.map((a) => (
                    <tr key={a.id}>
                      <td>{a.created_at?.slice(0, 19).replace("T", " ")}</td>
                      <td><strong>{a.username}</strong> ({a.user_role})</td>
                      <td><code>{a.action}</code></td>
                      <td>{a.entity_type} #{a.entity_id || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminGovernancePage;
