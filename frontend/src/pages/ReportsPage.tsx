import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { API_ORIGIN, api } from "../services/api";
import { DistrictItem, StateItem } from "../types";

interface ReportCatalogItem {
  id: string;
  title: string;
  formats: string[];
}

export const ReportsPage: React.FC = () => {
  const [catalog, setCatalog] = useState<ReportCatalogItem[]>([]);
  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [reportType, setReportType] = useState("state_mpr");
  const [stateId, setStateId] = useState("");
  const [districtId, setDistrictId] = useState("");

  useEffect(() => {
    api.get<{ items: ReportCatalogItem[] }>("/api/reports/types").then((r) => setCatalog(r.data.items || []));
    api.get<{ items: StateItem[] }>("/api/states").then((r) => setStates(r.data.items || []));
    api.get<{ items: DistrictItem[] }>("/api/districts").then((r) => setDistricts(r.data.items || []));
  }, []);

  const triggerDownload = (type: string, fmt: "pdf" | "xlsx" | "csv") => {
    const params = new URLSearchParams({ report_type: type, format: fmt });
    if (stateId) params.set("state_id", stateId);
    if (districtId) params.set("district_id", districtId);
    window.open(`${API_ORIGIN}/api/reports/download?${params.toString()}`, "_blank");
  };

  return (
    <div className="page-container">
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <FileSpreadsheet size={18} color="#00d6b5" />
            <span>Official Statutory Reports & Data Exports (PDF, Excel, CSV)</span>
          </div>
          <span className="badge badge-teal">Live PostgreSQL Export</span>
        </div>

        <div className="form-grid" style={{ marginBottom: 14 }}>
          <div>
            <label className="field-label">Select Report Dataset</label>
            <select className="select-dark" value={reportType} onChange={(e) => setReportType(e.target.value)}>
              {catalog.map((c) => (
                <option key={c.id} value={c.id}>{c.title}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label">Filter by State (Optional)</label>
            <select className="select-dark" value={stateId} onChange={(e) => setStateId(e.target.value)}>
              <option value="">All States</option>
              {states.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label">Filter by District (Optional)</label>
            <select className="select-dark" value={districtId} onChange={(e) => setDistrictId(e.target.value)}>
              <option value="">All Districts</option>
              {districts.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-primary" onClick={() => triggerDownload(reportType, "pdf")}>
            <Download size={14} /> Download PDF Report
          </button>
          <button type="button" className="btn" onClick={() => triggerDownload(reportType, "xlsx")}>
            <FileSpreadsheet size={14} /> Download Excel (.xlsx)
          </button>
          <button type="button" className="btn" onClick={() => triggerDownload(reportType, "csv")}>
            <FileText size={14} /> Download CSV
          </button>
        </div>
      </div>

      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">Available Report Catalog</span>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 10 }}>
          {catalog.map((item) => (
            <div key={item.id} className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
              <strong style={{ color: "#fff" }}>{item.title}</strong>
              <div style={{ display: "flex", gap: 6, marginTop: 10 }}>
                {item.formats.map((fmt) => (
                  <button
                    key={fmt}
                    type="button"
                    className="btn btn-sm"
                    onClick={() => triggerDownload(item.id, fmt as "pdf" | "xlsx" | "csv")}
                  >
                    <Download size={11} /> {fmt.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
