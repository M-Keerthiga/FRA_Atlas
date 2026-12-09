import axios from "axios";

const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "http://127.0.0.1:8000";
// Normalize so paths like '/api/health' never double up to '/api/api/health'
export const API_ORIGIN = rawBase.replace(/\/+$/, "").replace(/\/api$/, "");

export const TOKEN_STORAGE_KEY = "fra_atlas_access_token";

export const api = axios.create({
  baseURL: API_ORIGIN,
  timeout: 25000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function extractApiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = (err.response?.data as { detail?: unknown } | undefined)?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d) => String(d?.msg || d)).join("; ");
    return err.message || "Request failed";
  }
  if (err instanceof Error) return err.message;
  return "Unexpected error";
}
