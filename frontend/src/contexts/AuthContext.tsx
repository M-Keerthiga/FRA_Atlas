import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, TOKEN_STORAGE_KEY } from "../services/api";
import { AuthUser } from "../types";

export type PortalType = "super_admin" | "block_officer" | "viewer_applicant";

interface ApplicantRegisterInput {
  username: string;
  email: string;
  full_name: string;
  password: string;
  contact_number?: string;
  residential_address?: string;
  preferred_language?: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  portalType: PortalType;
  login: (username: string, password: string) => Promise<AuthUser>;
  registerApplicant: (payload: ApplicantRegisterInput) => Promise<AuthUser>;
  refreshMe: () => Promise<void>;
  logout: () => void;
  canWrite: boolean;
  canDecide: boolean;
  isAdmin: boolean;
  isBlockOfficer: boolean;
  isViewerApplicant: boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const WRITE_ROLES = new Set([
  "super_admin",
  "system_admin",
  "state_admin",
  "state_officer",
  "district_officer",
  "block_officer",
  "gram_sabha_user",
]);

const DECISION_ROLES = new Set([
  "super_admin",
  "system_admin",
  "state_admin",
  "state_officer",
  "district_officer",
]);

const ADMIN_ROLES = new Set(["super_admin", "system_admin", "state_admin", "state_officer"]);
const BLOCK_ROLES = new Set(["block_officer", "gram_sabha_user"]);

export function resolvePortalType(user: AuthUser | null): PortalType {
  if (!user) return "viewer_applicant";
  if (user.portal_type) return user.portal_type;
  if (ADMIN_ROLES.has(user.role) || user.role === "district_officer") return "super_admin";
  if (BLOCK_ROLES.has(user.role)) return "block_officer";
  return "viewer_applicant";
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [loading, setLoading] = useState<boolean>(Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)));

  const refreshMe = useCallback(async () => {
    const t = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!t) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<AuthUser>("/api/auth/me");
      setUser(res.data);
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  const login = async (username: string, password: string): Promise<AuthUser> => {
    const res = await api.post<{ access_token: string; user: AuthUser }>("/api/auth/login", {
      username,
      password,
    });
    localStorage.setItem(TOKEN_STORAGE_KEY, res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const registerApplicant = async (payload: ApplicantRegisterInput): Promise<AuthUser> => {
    const res = await api.post<{ access_token: string; user: AuthUser }>("/api/auth/register-applicant", payload);
    localStorage.setItem(TOKEN_STORAGE_KEY, res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
  };

  const role = user?.role || "readonly_user";
  const portalType = resolvePortalType(user);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        portalType,
        login,
        registerApplicant,
        refreshMe,
        logout,
        canWrite: Boolean(user && WRITE_ROLES.has(role)),
        canDecide: Boolean(user && DECISION_ROLES.has(role)),
        isAdmin: Boolean(user && ADMIN_ROLES.has(role)),
        isBlockOfficer: Boolean(user && BLOCK_ROLES.has(role)),
        isViewerApplicant: !user || portalType === "viewer_applicant",
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
