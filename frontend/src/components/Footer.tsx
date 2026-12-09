import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { HealthStatus } from "../types";

interface FooterProps {
  breadcrumb?: string;
}

export const Footer: React.FC<FooterProps> = ({ breadcrumb }) => {
  const [health, setHealth] = useState<HealthStatus | null>(null);

  useEffect(() => {
    api
      .get<HealthStatus>("/api/health")
      .then((res) => setHealth(res.data))
      .catch(() => setHealth(null));
  }, []);

  return (
    <footer className="footer-bar">
      <div>
        <strong style={{ color: "#ffffff" }}>FRA Atlas</strong>
        <span> | AI-Powered Geospatial Decision Support System for Forest Rights Implementation</span>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
        {breadcrumb && <span className="badge badge-teal">{breadcrumb}</span>}
        {health ? (
          <span className={`badge ${health.database_connected ? "badge-green" : "badge-red"}`}>
            DB: {health.database_connected ? "PostGIS Connected" : "Disconnected"} | AI:{" "}
            {health.ollama_connected ? health.ollama_model : "Deterministic Fallback"}
          </span>
        ) : (
          <span className="badge badge-amber">API Status: Checking...</span>
        )}
        <span style={{ color: "var(--accent-teal)" }}>For People • For Forests • For Sustainable Future</span>
      </div>
    </footer>
  );
};
