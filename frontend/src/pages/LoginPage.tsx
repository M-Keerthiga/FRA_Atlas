import React from "react";
import { Trees } from "lucide-react";
import { PortalAuthCard } from "../components/LoginModal";

export const LoginPage: React.FC = () => {
  return (
    <div
      className="page-container"
      style={{
        minHeight: "calc(100vh - 104px)",
        justifyContent: "center",
        alignItems: "center",
      }}
    >
      <div className="panel" style={{ maxWidth: 660, width: "100%", padding: 22 }}>
        <div className="panel-header" style={{ marginBottom: 14 }}>
          <div className="panel-title" style={{ fontSize: 16 }}>
            <Trees size={20} color="#00d6b5" />
            <span>FRA Atlas — Choose Your Access Portal</span>
          </div>
          <span className="badge badge-teal">RBAC Secured</span>
        </div>
        <PortalAuthCard />
      </div>
    </div>
  );
};

export default LoginPage;
