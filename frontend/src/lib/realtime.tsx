"use client";

import { useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { getToken, onTokenChange } from "./api";

/** Realtime notifications over WebSocket (auth via first message, never in the URL), with reconnect + backoff. */
type Status = "offline" | "connecting" | "live";
const Ctx = createContext<Status>("offline");

function wsUrl() {
  if (process.env.NEXT_PUBLIC_WS_URL) return process.env.NEXT_PUBLIC_WS_URL;
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  // Docker images are built with NEXT_PUBLIC_WS_SAME_ORIGIN=1: the reverse proxy in front of the app routes /api/*
  // (websocket upgrades included) straight to the API, so the socket uses the page's own origin.
  if (process.env.NEXT_PUBLIC_WS_SAME_ORIGIN === "1") return `${proto}://${window.location.host}/api/ws`;
  // In development the Next dev server does not proxy websockets, so talk to the API port directly.
  const port = process.env.NEXT_PUBLIC_API_PORT || "8491";
  return `${proto}://${window.location.hostname}:${port}/api/ws`;
}

export function RealtimeProvider({ children }: { children: React.ReactNode }) {
  const qc = useQueryClient();
  const [status, setStatus] = useState<Status>("offline");
  const [token, setTok] = useState<string | null>(getToken());
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const off = onTokenChange(setTok);
    return () => {
      off();
    };
  }, []);

  const hasToken = !!token;
  useEffect(() => {
    if (!hasToken) return;
    let stopped = false;
    let attempt = 0;
    let ping: ReturnType<typeof setInterval> | undefined;
    let retry: ReturnType<typeof setTimeout> | undefined;

    const connect = () => {
      if (stopped) return;
      setStatus("connecting");
      const ws = new WebSocket(wsUrl());
      wsRef.current = ws;
      ws.onopen = () => ws.send(JSON.stringify({ type: "auth", token: getToken() }));
      ws.onmessage = (ev) => {
        let msg: any;
        try {
          msg = JSON.parse(ev.data);
        } catch {
          return;
        }
        if (msg.type === "ready") {
          attempt = 0;
          setStatus("live");
          ping = setInterval(() => ws.readyState === WebSocket.OPEN && ws.send("ping"), 25000);
        } else if (msg.type === "notification") {
          const n = msg.notification || msg;
          // The event is published inside the server transaction; give the commit a moment before refetching.
          setTimeout(() => {
            // Mark everything stale, but only refetch what's on screen now — whatever the notification is about.
            qc.invalidateQueries({ refetchType: "active" });
          }, 600);
          toast(n.title, { description: n.body?.slice(0, 160) });
          if (typeof Notification !== "undefined" && Notification.permission === "granted" && document.hidden) {
            try {
              new Notification(n.title, { body: n.body?.slice(0, 200), tag: n.id });
            } catch {
              /* some browsers only allow notifications from a service worker */
            }
          }
        }
      };
      ws.onclose = (ev) => {
        clearInterval(ping);
        setStatus("offline");
        if (stopped || ev.code === 4401) return;
        attempt += 1;
        retry = setTimeout(connect, Math.min(30000, 1000 * 2 ** attempt));
      };
    };
    connect();
    return () => {
      stopped = true;
      clearInterval(ping);
      clearTimeout(retry);
      wsRef.current?.close();
    };
  }, [hasToken, qc]);

  return <Ctx.Provider value={status}>{children}</Ctx.Provider>;
}

export const useRealtimeStatus = () => useContext(Ctx);
