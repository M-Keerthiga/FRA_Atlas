import React, { useEffect, useState } from "react";
import { BarChart3 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import { MprStateRow } from "../types";

interface OverviewPayload {
  top_states: Array<{ name: string; ifr_titles: number; cr_titles: number; total_titles: number; total_received: number; pct_titles: number }>;
  district_fact_comparison: Array<{
    district: string;
    total_villages: number;
    fra_potential_villages: number;
    forest_sqkm: number;
    potential_fra_sqkm: number;
    potential_ifr_sqkm: number;
    potential_cfr_sqkm: number;
  }>;
  claims_by_stage: Array<{ stage: string; count: number }>;
  claims_by_type: Array<{ type: string; count: number }>;
  live_claims_total: number;
}

export const AnalyticsPage: React.FC = () => {
  const [mprStates, setMprStates] = useState<MprStateRow[]>([]);
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [lweOnly, setLweOnly] = useState(false);

  useEffect(() => {
    api
      .get<{ items: MprStateRow[] }>("/api/mpr/states", { params: { lwe_only: lweOnly, include_total: true } })
      .then((r) => setMprStates(r.data.items || []));
  }, [lweOnly]);

  useEffect(() => {
    api.get<OverviewPayload>("/api/analytics/overview").then((r) => setOverview(r.data));
  }, []);

  return (
    <div className="page-container">
      <div className="panel" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 18, display: "flex", alignItems: "center", gap: 8 }}>
            <BarChart3 size={18} color="#00d6b5" />
            National MPR & Odisha District Spatial Analytics
          </h1>
          <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
            Verified MoTA MPR (as on 31.07.2025), Odisha FRA Atlas District Fact Sheets (Angul & Balangir), and live workflow telemetry.
          </div>
        </div>
        <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <input type="checkbox" checked={lweOnly} onChange={(e) => setLweOnly(e.target.checked)} />
          <span>Filter LWE Focus States Only</span>
        </label>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.2fr 1fr", gap: 14 }}>
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">IFR vs CR Titles Distributed — Top States (MoTA MPR)</span>
          </div>
          <div style={{ width: "100%", height: 300 }}>
            <ResponsiveContainer>
              <BarChart data={overview?.top_states || []} margin={{ bottom: 32 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#0d4b58" />
                <XAxis dataKey="name" stroke="#8bb4bd" tick={{ fontSize: 10 }} angle={-22} textAnchor="end" interval={0} />
                <YAxis stroke="#8bb4bd" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#01212b", border: "1px solid #197a89" }} />
                <Legend />
                <Bar dataKey="ifr_titles" stackId="a" name="IFR Titles" fill="#00d6b5" />
                <Bar dataKey="cr_titles" stackId="a" name="CR Titles" fill="#a855f7" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">Odisha FRA Atlas — District Fact Sheet Comparison (sq.km)</span>
          </div>
          <div style={{ width: "100%", height: 300 }}>
            <ResponsiveContainer>
              <BarChart data={overview?.district_fact_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#0d4b58" />
                <XAxis dataKey="district" stroke="#8bb4bd" />
                <YAxis stroke="#8bb4bd" />
                <Tooltip contentStyle={{ background: "#01212b", border: "1px solid #197a89" }} />
                <Legend />
                <Bar dataKey="forest_sqkm" name="Total Forest Area (sq.km)" fill="#22c55e" />
                <Bar dataKey="potential_fra_sqkm" name="Potential FRA (sq.km)" fill="#38bdf8" />
                <Bar dataKey="potential_cfr_sqkm" name="Potential CFR (sq.km)" fill="#f59e0b" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">Complete State-wise MoTA Monthly Progress Report (as on 31.07.2025)</span>
          <span className="badge badge-teal">{mprStates.length} rows</span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>State / UT</th>
                <th>IFR Received</th>
                <th>CR Received</th>
                <th>Total Received</th>
                <th>IFR Titles</th>
                <th>CR Titles</th>
                <th>Total Titles</th>
                <th>Forest Land (Ha)</th>
                <th>Rejected</th>
                <th>Disposed %</th>
                <th>Titles %</th>
              </tr>
            </thead>
            <tbody>
              {mprStates.map((r) => (
                <tr key={r.id} style={r.is_total_row ? { background: "rgba(0,214,181,0.12)", fontWeight: 700 } : undefined}>
                  <td>{r.serial_no ?? "—"}</td>
                  <td>
                    {r.state_name} {r.is_lwe_state && <span className="badge badge-amber">LWE</span>}
                  </td>
                  <td>{r.ifr_claims_received?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td>{r.cr_claims_received?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td>{r.total_claims_received?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td>{r.ifr_titles_distributed?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td>{r.cr_titles_distributed?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td style={{ color: "#10b981" }}>{r.total_titles_distributed?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td>{r.total_land_ha != null ? Math.round(r.total_land_ha).toLocaleString("en-IN") : "NA"}</td>
                  <td>{r.total_rejected?.toLocaleString("en-IN") ?? "NA"}</td>
                  <td>{r.pct_disposed != null ? `${r.pct_disposed.toFixed(2)}%` : "NA"}</td>
                  <td>{r.pct_titles_distributed != null ? `${r.pct_titles_distributed.toFixed(2)}%` : "NA"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
