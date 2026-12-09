import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import { API_ORIGIN, TOKEN_STORAGE_KEY } from "../services/api";
import { useAuth } from "./AuthContext";
import { useToast } from "./ToastContext";

interface RealtimeContextValue {
  connected: boolean;
  claimsVersion: number;
  complaintsVersion: number;
  tasksVersion: number;
  adminVersion: number;
  lastEvent: Record<string, unknown> | null;
}

const RealtimeContext = createContext<RealtimeContextValue>({
  connected: false,
  claimsVersion: 0,
  complaintsVersion: 0,
  tasksVersion: 0,
  adminVersion: 0,
  lastEvent: null,
});

export const RealtimeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, token } = useAuth();
  const { pushToast } = useToast();
  const [connected, setConnected] = useState(false);
  const [claimsVersion, setClaimsVersion] = useState(0);
  const [complaintsVersion, setComplaintsVersion] = useState(0);
  const [tasksVersion, setTasksVersion] = useState(0);
  const [adminVersion, setAdminVersion] = useState(0);
  const [lastEvent, setLastEvent] = useState<Record<string, unknown> | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const activeToken = token || localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!user || !activeToken) {
      setConnected(false);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      return;
    }

    let cancelled = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;

    const connect = () => {
      if (cancelled) return;
      const wsBase = API_ORIGIN.replace(/^http:/i, "ws:").replace(/^https:/i, "wss:");
      const ws = new WebSocket(`${wsBase}/api/ws/events?token=${encodeURIComponent(activeToken)}`);
      wsRef.current = ws;

      ws.onopen = () => {
        if (cancelled) return;
        setConnected(true);
        pingTimer = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 25000);
      };

      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data) as Record<string, unknown>;
          const evName = String(msg.event || "");
          if (evName === "pong" || evName === "connected") return;

          setLastEvent(msg);
          if (evName === "claim_created" || evName === "claim_updated") {
            setClaimsVersion((v) => v + 1);
            setAdminVersion((v) => v + 1);
            if (msg.message) pushToast(String(msg.message), "info");
          } else if (evName === "complaint_created" || evName === "complaint_updated") {
            setComplaintsVersion((v) => v + 1);
            setAdminVersion((v) => v + 1);
            if (msg.message) pushToast(String(msg.message), "info");
          } else if (evName === "task_updated") {
            setTasksVersion((v) => v + 1);
            setAdminVersion((v) => v + 1);
          } else if (evName === "officer_assigned") {
            setAdminVersion((v) => v + 1);
            if (msg.message) pushToast(String(msg.message), "info");
          }
        } catch {
          // ignore malformed messages
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (pingTimer) {
          clearInterval(pingTimer);
          pingTimer = null;
        }
        if (!cancelled) {
          reconnectTimer = setTimeout(connect, 5000);
        }
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (pingTimer) clearInterval(pingTimer);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [user, token, pushToast]);

  return (
    <RealtimeContext.Provider
      value={{
        connected,
        claimsVersion,
        complaintsVersion,
        tasksVersion,
        adminVersion,
        lastEvent,
      }}
    >
      {children}
    </RealtimeContext.Provider>
  );
};

export function useRealtime(): RealtimeContextValue {
  return useContext(RealtimeContext);
}
