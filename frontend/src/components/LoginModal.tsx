import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, LucideIcon, Shield, UserCheck, Users, X } from "lucide-react";
import { PortalType, resolvePortalType, useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { extractApiError } from "../services/api";

interface LoginModalProps {
  open: boolean;
  onClose: () => void;
}

const PORTALS: Array<{
  key: PortalType;
  title: string;
  subtitle: string;
  icon: LucideIcon;
  hints: Array<{ username: string; label: string }>;
}> = [
  {
    key: "super_admin",
    title: "Super Admin",
    subtitle: "National oversight, officer assignments & full governance",
    icon: Shield,
    hints: [{ username: "admin", label: "Super Admin (admin)" }],
  },
  {
    key: "viewer_applicant",
    title: "Viewer / Applicant",
    subtitle: "Submit FRA claims, file grievances & track status",
    icon: Users,
    hints: [
      { username: "applicant_demo", label: "Applicant (applicant_demo)" },
      { username: "viewer", label: "Public Viewer (viewer)" },
    ],
  },
  {
    key: "block_officer",
    title: "Block Officer",
    subtitle: "Assigned-block claim review, field verification & village tracking",
    icon: Building2,
    hints: [
      { username: "block_talcher", label: "Talcher Officer (block_talcher)" },
      { username: "officer_araku", label: "Araku & Paderu Officer (officer_araku)" },
    ],
  },
];

export const PortalAuthCard: React.FC<{ onSuccess?: () => void; onClose?: () => void }> = ({
  onSuccess,
  onClose,
}) => {
  const { login, registerApplicant } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [selectedPortal, setSelectedPortal] = useState<PortalType>("super_admin");
  const [authMode, setAuthMode] = useState<"signin" | "register">("signin");
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [contactNumber, setContactNumber] = useState("");
  const [address, setAddress] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activePortal = PORTALS.find((p) => p.key === selectedPortal) || PORTALS[0];

  const handlePortalSelect = (portal: PortalType) => {
    setSelectedPortal(portal);
    setAuthMode("signin");
    setError(null);
    const found = PORTALS.find((p) => p.key === portal);
    if (found && found.hints[0]) {
      setUsername(found.hints[0].username);
    }
  };

  const navigateForPortal = (portal: PortalType) => {
    if (portal === "block_officer") navigate("/block-portal");
    else if (portal === "viewer_applicant") navigate("/portal");
    else navigate("/");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (selectedPortal === "viewer_applicant" && authMode === "register") {
        const user = await registerApplicant({
          username,
          email,
          full_name: fullName,
          password,
          contact_number: contactNumber || undefined,
          residential_address: address || undefined,
        });
        pushToast(`Applicant account created! Welcome, ${user.full_name}`, "success");
        onSuccess?.();
        navigateForPortal(resolvePortalType(user));
        return;
      }

      const user = await login(username, password);
      const actualPortal = resolvePortalType(user);
      if (actualPortal !== selectedPortal) {
        pushToast(`Signed in as ${user.full_name} — routed to ${actualPortal.replace("_", " ")} portal.`, "info");
      } else {
        pushToast(`Signed in to ${activePortal.title} Portal as ${user.full_name}`, "success");
      }
      onSuccess?.();
      navigateForPortal(actualPortal);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {/* Exactly Three Portal Options */}
      <div>
        <div style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 6, fontWeight: 600 }}>
          SELECT ACCESS PORTAL
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 8 }}>
          {PORTALS.map((portal) => {
            const Icon = portal.icon;
            const active = selectedPortal === portal.key;
            return (
              <button
                key={portal.key}
                type="button"
                onClick={() => handlePortalSelect(portal.key)}
                style={{
                  textAlign: "left",
                  padding: "10px 9px",
                  borderRadius: 8,
                  cursor: "pointer",
                  background: active ? "rgba(0, 214, 181, 0.14)" : "var(--bg-input)",
                  border: active ? "1.5px solid #00d6b5" : "1px solid var(--border-subtle)",
                  color: "var(--text-primary)",
                  display: "flex",
                  flexDirection: "column",
                  gap: 4,
                  transition: "all 0.15s ease",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700, fontSize: 12 }}>
                  <Icon size={15} color={active ? "#00d6b5" : "#8bb4bd"} />
                  <span>{portal.title}</span>
                </div>
                <div style={{ fontSize: 10, color: "var(--text-secondary)", lineHeight: 1.3 }}>
                  {portal.subtitle}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {selectedPortal === "viewer_applicant" && (
        <div className="segmented">
          <button
            type="button"
            className={`seg-btn ${authMode === "signin" ? "active" : ""}`}
            onClick={() => setAuthMode("signin")}
          >
            Sign In (Existing Viewer / Applicant)
          </button>
          <button
            type="button"
            className={`seg-btn ${authMode === "register" ? "active" : ""}`}
            onClick={() => {
              setAuthMode("register");
              setUsername("");
            }}
          >
            New Citizen Registration
          </button>
        </div>
      )}

      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {selectedPortal === "viewer_applicant" && authMode === "register" && (
          <>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              <div>
                <label className="field-label">Full Name *</label>
                <input
                  className="input-dark"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Applicant full name"
                />
              </div>
              <div>
                <label className="field-label">Email *</label>
                <input
                  className="input-dark"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="citizen@example.in"
                />
              </div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              <div>
                <label className="field-label">Contact Number</label>
                <input
                  className="input-dark"
                  value={contactNumber}
                  onChange={(e) => setContactNumber(e.target.value)}
                  placeholder="10-digit mobile"
                />
              </div>
              <div>
                <label className="field-label">Residential Address</label>
                <input
                  className="input-dark"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="Village / Hamlet / Block"
                />
              </div>
            </div>
          </>
        )}

        <div>
          <label className="field-label" htmlFor="login-username">
            Username
          </label>
          <input
            id="login-username"
            className="input-dark"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder={`Enter ${activePortal.title} username`}
            required
          />
        </div>

        <div>
          <label className="field-label" htmlFor="login-password">
            Password
          </label>
          <input
            id="login-password"
            type="password"
            className="input-dark"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter password"
            required
          />
        </div>

        {error && <div className="warn-banner">{error}</div>}

        <div style={{ display: "flex", gap: 8, marginTop: 2 }}>
          <button type="submit" className="btn btn-primary" style={{ flex: 1 }} disabled={submitting}>
            <UserCheck size={14} />
            {submitting
              ? "Authenticating..."
              : authMode === "register"
              ? "Create Applicant Account & Enter Portal"
              : `Sign In to ${activePortal.title} Portal`}
          </button>
          {onClose && (
            <button type="button" className="btn" onClick={onClose}>
              Cancel
            </button>
          )}
        </div>
      </form>

      {authMode === "signin" && (
        <div style={{ paddingTop: 10, borderTop: "1px solid var(--border-subtle)" }}>
          <div style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 6 }}>
            Quick Username Fill ({activePortal.title}):
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {activePortal.hints.map((item) => (
              <button
                key={item.username}
                type="button"
                className="btn btn-sm"
                onClick={() => setUsername(item.username)}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export const LoginModal: React.FC<LoginModalProps> = ({ open, onClose }) => {
  if (!open) return null;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="FRA Atlas 3-Portal Sign In">
      <div className="modal-card" style={{ maxWidth: 620, width: "95%" }}>
        <div className="panel-header">
          <div className="panel-title">
            <Shield size={16} color="#00d6b5" />
            <span>FRA Atlas — Portal Authentication</span>
          </div>
          <button type="button" className="btn btn-sm" onClick={onClose} aria-label="Close sign in dialog">
            <X size={14} />
          </button>
        </div>

        <PortalAuthCard onSuccess={onClose} onClose={onClose} />
      </div>
    </div>
  );
};
