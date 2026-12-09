import React, { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  BarChart3,
  Bell,
  BookOpen,
  CheckSquare,
  ChevronDown,
  Compass,
  FileSpreadsheet,
  FileText,
  Home,
  LogIn,
  LogOut,
  Map as MapIcon,
  MoreHorizontal,
  ScanText,
  ShieldCheck,
  Trees,
  Users,
} from "lucide-react";
import { SUPPORTED_LANGUAGES } from "../i18n";
import { useAuth } from "../contexts/AuthContext";
import { api } from "../services/api";

interface NotificationRow {
  id: number;
  title: string;
  message: string;
  category: string;
  is_read: boolean;
  created_at?: string | null;
}

interface TopBarProps {
  onOpenLogin: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({ onOpenLogin }) => {
  const { t, i18n } = useTranslation();
  const location = useLocation();
  const { user, logout } = useAuth();
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<NotificationRow[]>([]);
  const [showNotifs, setShowNotifs] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);

  const loadNotifications = async () => {
    try {
      const res = await api.get<{ items: NotificationRow[]; unread_count: number }>("/api/notifications", {
        params: { limit: 12 },
      });
      setNotifications(res.data.items || []);
      setUnreadCount(res.data.unread_count || 0);
    } catch {
      // Keep quiet on initial unauthenticated check
    }
  };

  useEffect(() => {
    loadNotifications();
  }, [user?.id]);

  const markRead = async (id: number) => {
    try {
      await api.post(`/api/notifications/${id}/read`);
      loadNotifications();
    } catch {
      // Ignore if readonly
    }
  };

  const handleLanguageChange = (lang: string) => {
    i18n.changeLanguage(lang);
    localStorage.setItem("fra_atlas_lang", lang);
  };

  const primaryNavItems = [
    { to: "/", label: t("nav.home"), icon: Home },
    { to: "/atlas", label: t("nav.atlas"), icon: MapIcon },
    { to: "/communities", label: t("nav.communities"), icon: Users },
    { to: "/claims", label: t("nav.claims"), icon: FileText },
    { to: "/forms", label: t("nav.forms"), icon: Compass },
    { to: "/digitization", label: t("nav.digitization"), icon: ScanText },
  ];

  const secondaryNavItems = [
    { to: "/guidance", label: t("nav.guidance"), icon: BookOpen },
    { to: "/analytics", label: t("nav.analytics"), icon: BarChart3 },
    { to: "/reports", label: t("nav.reports"), icon: FileSpreadsheet },
    { to: "/tasks", label: t("nav.tasks"), icon: CheckSquare },
  ];

  const isSecondaryActive = secondaryNavItems.some(
    (item) => location.pathname === item.to || location.pathname.startsWith(`${item.to}/`)
  );

  return (
    <header className="topbar">
      <NavLink to="/" className="brand-box">
        <div className="brand-icon" aria-hidden="true">
          <Trees size={19} />
        </div>
        <div>
          <div className="brand-title">{t("brand")}</div>
          <div className="brand-subtitle">{t("brandSub")}</div>
        </div>
      </NavLink>

      <nav className="nav-pills" aria-label="Main navigation">
        {primaryNavItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <Icon size={14} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}

        {/* Secondary Nav Items (visible inline on wide desktop) */}
        {secondaryNavItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `nav-link secondary-nav-item ${isActive ? "active" : ""}`
              }
            >
              <Icon size={14} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}

        {/* More dropdown for intermediate screens */}
        <div className="nav-more-wrapper">
          <button
            type="button"
            className={`nav-link ${isSecondaryActive ? "active" : ""}`}
            onClick={() => setMoreOpen((v) => !v)}
            style={{ cursor: "pointer", background: "none" }}
            aria-expanded={moreOpen}
            aria-label="More navigation links"
          >
            <MoreHorizontal size={14} />
            <span>More</span>
            <ChevronDown size={11} style={{ opacity: 0.7 }} />
          </button>

          {moreOpen && (
            <div
              className="panel"
              style={{
                position: "absolute",
                top: 36,
                right: 0,
                width: 190,
                zIndex: 60,
                display: "flex",
                flexDirection: "column",
                gap: 4,
                padding: 6,
                boxShadow: "0 10px 24px rgba(0,0,0,0.5)",
              }}
            >
              {secondaryNavItems.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMoreOpen(false)}
                    className={({ isActive }) =>
                      `nav-link ${isActive ? "active" : ""}`
                    }
                    style={{ width: "100%", justifyContent: "flex-start" }}
                  >
                    <Icon size={14} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          )}
        </div>
      </nav>

      <div className="topbar-right">
        <select
          className="lang-select"
          aria-label="Interface language"
          value={i18n.language}
          onChange={(e) => handleLanguageChange(e.target.value)}
        >
          {SUPPORTED_LANGUAGES.map((l) => (
            <option key={l.code} value={l.code}>
              {l.label}
            </option>
          ))}
        </select>

        <div style={{ position: "relative" }}>
          <button
            type="button"
            className="icon-btn"
            aria-label="Notifications"
            onClick={() => setShowNotifs((v) => !v)}
          >
            <Bell size={16} />
            {unreadCount > 0 && <span className="notif-badge">{unreadCount}</span>}
          </button>

          {showNotifs && (
            <div
              className="panel"
              style={{
                position: "absolute",
                right: 0,
                top: 42,
                width: 320,
                maxHeight: 360,
                overflowY: "auto",
                zIndex: 80,
                boxShadow: "0 12px 32px rgba(0,0,0,0.55)",
              }}
            >
              <div className="panel-header">
                <span className="panel-title">Notifications</span>
                <button type="button" className="btn btn-sm" onClick={() => setShowNotifs(false)}>
                  Close
                </button>
              </div>
              {notifications.length === 0 ? (
                <div style={{ color: "var(--text-secondary)", fontSize: 12 }}>No notifications.</div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      style={{
                        padding: 8,
                        borderRadius: 6,
                        background: n.is_read ? "rgba(0,0,0,0.2)" : "rgba(0,214,181,0.08)",
                        border: "1px solid var(--border-subtle)",
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", gap: 6 }}>
                        <strong style={{ fontSize: 12 }}>{n.title}</strong>
                        {!n.is_read && user && (
                          <button type="button" className="btn btn-sm" onClick={() => markRead(n.id)}>
                            Mark Read
                          </button>
                        )}
                      </div>
                      <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 3 }}>
                        {n.message}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {user ? (
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{ textAlign: "right", lineHeight: 1.2 }}>
              <div style={{ fontSize: 12, fontWeight: 700, display: "flex", alignItems: "center", gap: 4 }}>
                <ShieldCheck size={13} color="#00d6b5" />
                {user.full_name}
              </div>
              <div style={{ fontSize: 10, color: "var(--accent-teal)" }}>{user.role}</div>
            </div>
            <button type="button" className="btn btn-sm" onClick={logout} title={t("auth.logout")}>
              <LogOut size={13} />
              <span>{t("auth.logout")}</span>
            </button>
          </div>
        ) : (
          <button type="button" className="btn btn-primary btn-sm" onClick={onOpenLogin}>
            <LogIn size={13} />
            <span>{t("auth.login")}</span>
          </button>
        )}
      </div>
    </header>
  );
};
