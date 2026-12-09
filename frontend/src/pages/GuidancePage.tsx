import React, { useEffect, useState } from "react";
import { BookOpen, Scale, ShieldCheck } from "lucide-react";
import { api } from "../services/api";

interface GuidancePayload {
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
  active_schemes_count: number;
}

export const GuidancePage: React.FC = () => {
  const [data, setData] = useState<GuidancePayload | null>(null);

  useEffect(() => {
    api.get<GuidancePayload>("/api/guidance").then((r) => setData(r.data));
  }, []);

  return (
    <div className="page-container">
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <BookOpen size={18} color="#00d6b5" />
            <span>Statutory FRA Act 2006, Amendment Rules 2012 & DA-JGUA Operational Guidance</span>
          </div>
          <span className="badge badge-teal">{data?.rules.length || 0} Active Rules | {data?.active_schemes_count || 0} Schemes</span>
        </div>

        <div className="notice-banner" style={{ marginBottom: 14 }}>
          <ShieldCheck size={16} color="#00d6b5" />
          <span>
            Rule 12A & Rule 13 Statutory Compliance: Automated decision-support rules highlight verification gaps for officer follow-up;
            no automated rule may reject a claim on grounds of missing documents or protected identity attributes.
          </span>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: 12 }}>
          {(data?.statutes || []).map((st) => (
            <div key={st.code} className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
              <div style={{ fontWeight: 700, color: "#00d6b5", marginBottom: 6 }}>{st.title}</div>
              <ul style={{ margin: 0, paddingLeft: 18, color: "var(--text-primary)", fontSize: 12 }}>
                {st.key_provisions.map((p, idx) => (
                  <li key={idx} style={{ marginBottom: 5 }}>{p}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <Scale size={16} color="#00d6b5" />
            <span>Configured Advisory Rule Engine Definitions (PostgreSQL)</span>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Rule Code</th>
                <th>Section Ref</th>
                <th>Claim Type</th>
                <th>Title</th>
                <th>Legal Requirement</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              {(data?.rules || []).map((r) => (
                <tr key={r.id}>
                  <td><code>{r.rule_code}</code></td>
                  <td>{r.section_reference}</td>
                  <td><span className="badge badge-teal">{r.claim_type}</span></td>
                  <td><strong>{r.title}</strong></td>
                  <td>{r.is_legal_requirement ? <span className="badge badge-green">Statutory</span> : <span className="badge badge-slate">Advisory</span>}</td>
                  <td style={{ color: "var(--text-secondary)" }}>{r.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
