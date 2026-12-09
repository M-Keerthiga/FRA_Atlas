import React, { useState } from "react";
import { Shield, X } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { extractApiError } from "../services/api";

interface LoginModalProps {
  open: boolean;
  onClose: () => void;
}

const ROLE_QUICK_HINTS = [
  { username: "admin", label: "System Admin" },
  { username: "state_odisha", label: "Odisha State Officer" },
  { username: "district_angul", label: "Angul District Officer" },
  { username: "block_talcher", label: "Talcher Block Officer" },
  { username: "gramsabha_user", label: "Gram Sabha FRC" },
  { username: "viewer", label: "Read-Only Viewer" },
];

export const LoginModal: React.FC<LoginModalProps> = ({ open, onClose }) => {
  const { login } = useAuth();
  const { pushToast } = useToast();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const user = await login(username, password);
      pushToast(`Signed in as ${user.full_name} (${user.role})`, "success");
      onClose();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Officer Sign In">
      <div className="modal-card">
        <div className="panel-header">
          <div className="panel-title">
            <Shield size={16} color="#00d6b5" />
            <span>Officer & Committee RBAC Sign In</span>
          </div>
          <button type="button" className="btn btn-sm" onClick={onClose}>
            <X size={14} />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div>
            <label className="field-label" htmlFor="login-username">
              Username
            </label>
            <input
              id="login-username"
              className="input-dark"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter officer username (e.g. admin)"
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

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Verifying credentials..." : "Sign In to FRA Atlas"}
          </button>
        </form>

        <div style={{ marginTop: 14, paddingTop: 10, borderTop: "1px solid var(--border-subtle)" }}>
          <div style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 6 }}>
            Seeded RBAC Accounts (click username to populate):
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {ROLE_QUICK_HINTS.map((item) => (
              <button
                key={item.username}
                type="button"
                className="btn btn-sm"
                onClick={() => setUsername(item.username)}
              >
                {item.label} ({item.username})
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
