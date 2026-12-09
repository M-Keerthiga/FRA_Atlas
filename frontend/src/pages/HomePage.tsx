import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Database,
  FileText,
  Layers,
  Map as MapIcon,
  ScanText,
  ShieldCheck,
  Trees,
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useRealtime } from "../contexts/RealtimeContext";
import { DashboardSummary, MprStateRow } from "../types";

interface DataSourceRow {
  id: number;
  title: string;
  publisher?: string;
  reporting_period?: string;
  notes?: string;
  verified: boolean;
}

export const HomePage: React.FC = () => {
  const { isAdmin } = useAuth();
  const { claimsVersion, complaintsVersion, adminVersion } = useRealtime();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [mprRows, setMprRows] = useState<MprStateRow[]>([]);
  const [sources, setSources] = useState<DataSourceRow[]>([]);
  const [adminKpis, setAdminKpis] = useState<Record<string, number> | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<DashboardSummary>("/api/dashboard/summary"),
      api.get<{ items: MprStateRow[] }>("/api/mpr/states", { params: { include_total: false } }),
      api.get<{ items: DataSourceRow[] }>("/api/data-sources"),
    ])
      .then(([sRes, mRes, dRes]) => {
        setSummary(sRes.data);
        const sorted = [...(mRes.data.items || [])]
          .filter((r) => (r.total_claims_received || 0) > 0)
          .sort((a, b) => (b.total_titles_distributed || 0) - (a.total_titles_distributed || 0))
          .slice(0, 10);
        setMprRows(sorted);
        setSources(dRes.data.items || []);
      })
      .finally(() => setLoading(false));

    if (isAdmin) {
      api
        .get<{ kpis: Record<string, number> }>("/api/admin/overview")
        .then((r) => setAdminKpis(r.data.kpis || null))
        .catch(() => {});
    }
  }, [isAdmin, claimsVersion, complaintsVersion, adminVersion]);

  const mpr = summary?.mpr_summary;

  return (
    <div className="page-container">
      <div className="panel" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 14 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
            <Trees size={20} color="#00d6b5" />
            <h1 style={{ margin: 0, fontSize: 20 }}>FRA Atlas — Geospatial Decision Support System</h1>
            <span className="badge badge-teal">MoTA MPR Verified (31.07.2025)</span>
          </div>
          <p style={{ margin: 0, color: "var(--text-secondary)", maxWidth: 820 }}>
            Integrated Forest Rights Act (2006) claims digitization, multi-tier Gram Sabha / SDLC / DLC workflow,
            explainable prioritization, PostGIS spatial mapping, and DA-JGUA scheme convergence.
          </p>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Link to="/atlas" className="btn btn-primary">
            <MapIcon size={14} /> Open GIS Atlas <ArrowRight size={14} />
          </Link>
          <Link to="/forms" className="btn">
            <FileText size={14} /> File Form-A/B/C
          </Link>
          <Link to="/digitization" className="btn">
            <ScanText size={14} /> OCR Digitization
          </Link>
        </div>
      </div>

      <div className="notice-banner">
        <ShieldCheck size={16} color="#00d6b5" />
        <span>
          <strong>Governance & Rule 12A Safeguard:</strong> AI assessments, scheme eligibility suggestions, and priority scores are strictly advisory.
          Missing documents never cause automated rejection; statutory decisions rest with the Gram Sabha, SDLC, and DLC.
        </span>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">All-India Claims Received (MPR)</div>
          <div className="kpi-value">
            {mpr?.total_claims_received != null ? mpr.total_claims_received.toLocaleString("en-IN") : loading ? "..." : "NA"}
          </div>
          <div className="kpi-sub">
            IFR: {mpr?.ifr_claims_received?.toLocaleString("en-IN") || "NA"} | CR: {mpr?.cr_claims_received?.toLocaleString("en-IN") || "NA"}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">Titles Distributed (MPR)</div>
          <div className="kpi-value" style={{ color: "#10b981" }}>
            {mpr?.total_titles_distributed != null ? mpr.total_titles_distributed.toLocaleString("en-IN") : loading ? "..." : "NA"}
          </div>
          <div className="kpi-sub">
            Title Rate: {mpr?.pct_titles_distributed != null ? `${mpr.pct_titles_distributed}%` : "NA"} | Disposed: {mpr?.pct_disposed != null ? `${mpr.pct_disposed}%` : "NA"}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">Forest Land Recognized (MPR)</div>
          <div className="kpi-value" style={{ color: "#22d3ee" }}>
            {mpr?.total_land_ha != null ? `${Math.round(mpr.total_land_ha).toLocaleString("en-IN")} Ha` : loading ? "..." : "NA"}
          </div>
          <div className="kpi-sub">Period: {mpr?.reporting_period || "2025-07-31"}</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">Digitized & Officer Claims in DB</div>
          <div className="kpi-value" style={{ color: "#f59e0b" }}>
            {summary?.live_claims?.total ?? (loading ? "..." : 0)}
          </div>
          <div className="kpi-sub">
            Approved: {summary?.live_claims?.approved ?? 0} | Pending: {summary?.live_claims?.pending ?? 0} | High Priority: {summary?.live_claims?.high_priority ?? 0}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">Active Rules, Schemes & States</div>
          <div className="kpi-value">
            {summary?.registry_counts?.states ?? 0} States
          </div>
          <div className="kpi-sub">
            {summary?.registry_counts?.schemes ?? 0} Welfare Schemes | {summary?.registry_counts?.rules ?? 0} FRA Rules
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 14 }}>
        <div className="panel">
          <div className="panel-header">
            <div className="panel-title">
              <BarChart3 size={16} color="#00d6b5" />
              <span>Top 10 States — Claims Received vs Titles Distributed (MoTA MPR 31.07.2025)</span>
            </div>
            <Link to="/analytics" className="btn btn-sm">Full Analytics</Link>
          </div>
          <div style={{ width: "100%", height: 290 }}>
            <ResponsiveContainer>
              <BarChart data={mprRows} margin={{ top: 8, right: 12, left: 0, bottom: 32 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#0d4b58" />
                <XAxis dataKey="state_name" stroke="#8bb4bd" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" interval={0} />
                <YAxis stroke="#8bb4bd" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#01212b", border: "1px solid #197a89", color: "#e6f4f5" }} />
                <Bar dataKey="total_claims_received" name="Claims Received" fill="#38bdf8" radius={[3, 3, 0, 0]} />
                <Bar dataKey="total_titles_distributed" name="Titles Distributed" fill="#00d6b5" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div className="panel-title">
              <Layers size={16} color="#00d6b5" />
              <span>Quick Access Modules</span>
            </div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            <Link to="/atlas" className="panel" style={{ textDecoration: "none", color: "inherit", background: "var(--bg-panel-elevated)" }}>
              <strong style={{ color: "var(--accent-teal)" }}>GIS Atlas & Spatial</strong>
              <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 4 }}>
                Interactive PostGIS map, distance/area tools, district fact sheets & layers.
              </div>
            </Link>
            <Link to="/claims" className="panel" style={{ textDecoration: "none", color: "inherit", background: "var(--bg-panel-elevated)" }}>
              <strong style={{ color: "var(--accent-teal)" }}>Claims & Priority Queue</strong>
              <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 4 }}>
                FRC/SDLC/DLC stage transitions, FRA rules engine & scheme convergence.
              </div>
            </Link>
            <Link to="/digitization" className="panel" style={{ textDecoration: "none", color: "inherit", background: "var(--bg-panel-elevated)" }}>
              <strong style={{ color: "var(--accent-teal)" }}>Multilingual OCR</strong>
              <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 4 }}>
                Extract Form-A/B/C PDFs & scans in English, Hindi, Odia & regional scripts.
              </div>
            </Link>
            <Link to="/reports" className="panel" style={{ textDecoration: "none", color: "inherit", background: "var(--bg-panel-elevated)" }}>
              <strong style={{ color: "var(--accent-teal)" }}>Official Reports</strong>
              <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 4 }}>
                Export verified datasets as PDF, Excel (.xlsx), or CSV.
              </div>
            </Link>
          </div>
        </div>
      </div>

      {isAdmin && adminKpis && (
        <div className="panel" style={{ borderColor: "rgba(0,214,181,0.35)" }}>
          <div className="panel-header">
            <div className="panel-title">
              <ShieldCheck size={16} color="#00d6b5" />
              <span>Live Portal Synchronization & Officer Monitoring (Super Admin)</span>
            </div>
            <Link to="/admin" className="btn btn-primary btn-sm">
              Manage Officers, Blocks & Grievances <ArrowRight size={13} />
            </Link>
          </div>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Live IFR / CFR Claims</div>
              <div className="kpi-value">{adminKpis.ifr_claims ?? 0} / {adminKpis.cfr_claims ?? 0}</div>
              <div className="kpi-sub">Total Live: {adminKpis.total_claims ?? 0}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Citizen Portal Submissions</div>
              <div className="kpi-value" style={{ color: "#22d3ee" }}>{adminKpis.applicant_submissions ?? 0}</div>
              <div className="kpi-sub">Pending Verification: {adminKpis.pending_verification ?? 0}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Open Complaints / Grievances</div>
              <div className="kpi-value" style={{ color: "#f59e0b" }}>{adminKpis.complaints_open ?? 0}</div>
              <div className="kpi-sub">Total Grievances: {adminKpis.complaints_total ?? 0}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Delayed (&gt;30 Days) & Tasks</div>
              <div className="kpi-value" style={{ color: "#ef4444" }}>{adminKpis.delayed_applications ?? 0}</div>
              <div className="kpi-sub">Pending Officer Tasks: {adminKpis.pending_tasks ?? 0}</div>
            </div>
          </div>
        </div>
      )}

      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <Database size={16} color="#00d6b5" />
            <span>Verified Official Data Sources Provenance</span>
          </div>
          <span className="badge badge-green">Zero Synthetic Records</span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Source Title</th>
                <th>Publisher</th>
                <th>Reporting Period</th>
                <th>Status</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((s) => (
                <tr key={s.id}>
                  <td><strong>{s.title}</strong></td>
                  <td>{s.publisher || "—"}</td>
                  <td>{s.reporting_period || "—"}</td>
                  <td>
                    <span className={`badge ${s.verified ? "badge-green" : "badge-amber"}`}>
                      <CheckCircle2 size={11} /> {s.verified ? "Verified" : "Reference"}
                    </span>
                  </td>
                  <td style={{ color: "var(--text-secondary)" }}>{s.notes || "—"}</td>
                </tr>
              ))}
              {sources.length === 0 && (
                <tr>
                  <td colSpan={5} style={{ color: "var(--text-secondary)" }}>No data sources registered.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
