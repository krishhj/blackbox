import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import type { State } from "../types";
export function useRoom(page: string, code: string) {
  const go = useNavigate();
  const [s, state] = useState<State>(),
    [err, error] = useState(""),
    [busy, pending] = useState(false);
  const socket = useRef<WebSocket | null>(null),
    retry = useRef(0),
    delay = useRef(500),
    waiting = useRef(""),
    active = useRef(false);
  const last: { code: string; name: string; token: string } | null = JSON.parse(
    localStorage.blackBoxLast || "null",
  );
  function send(type: string, payload = {}) {
    const ws = socket.current;
    if (!ws || ws.readyState !== 1 || (waiting.current && type !== "PING"))
      return;
    const request_id =
      crypto.randomUUID?.() ??
      Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-");
    if (type !== "PING") {
      waiting.current = request_id;
      pending(true);
      error("");
    }
    ws.send(
      JSON.stringify({
        type,
        payload,
        request_id,
        round_id: s?.round_id ?? null,
      }),
    );
  }
  function connect(room: string, nickname?: string) {
    if (!/^[A-Z2-9]{6}$/.test(room)) {
      error("No room with that code. Check the letters and try again.");
      pending(false);
      return;
    }
    clearTimeout(retry.current);
    waiting.current = "";
    pending(true);
    const ws = new WebSocket(
      (location.protocol === "https:" ? "wss" : "ws") +
        "://" +
        location.host +
        "/ws/" +
        room,
    );
    socket.current?.close();
    socket.current = ws;
    let fatal = false;
    ws.onopen = () => {
      if (ws === socket.current)
        send(
          nickname ? "JOIN_ROOM" : "RECONNECT",
          nickname ? { nickname } : { token: sessionStorage.getItem(room) },
        );
    };
    ws.onmessage = (e) => {
      if (ws !== socket.current) return;
      const m = JSON.parse(e.data);
      if (m.type === "PONG") return;
      if (m.request_id === waiting.current || m.token || m.type === "ERROR") {
        waiting.current = "";
        pending(false);
      }
      if (m.type === "ERROR") {
        fatal = [
          "GONE",
          "REMOVED",
          "INVALID",
          "STARTED",
          "FULL",
          "DUPLICATE",
        ].includes(m.code);
        if (
          ["GONE", "REMOVED"].includes(m.code) &&
          JSON.parse(localStorage.blackBoxLast || "null")?.code === room
        )
          localStorage.removeItem("blackBoxLast");
        if (fatal) {
          active.current = false;
          state(undefined);
        }
        error(m.message);
        return;
      }
      if (m.state) {
        state(m.state);
        if (m.token) {
          delay.current = 500;
          active.current = true;
          error("");
          sessionStorage.setItem(room, m.token);
          localStorage.blackBoxLast = JSON.stringify({
            code: room,
            token: m.token,
            name: m.state.players.find(
              (p: { id: string }) => p.id === m.state.me,
            ).name,
          });
          go("/room/" + room, { replace: true });
        }
      }
    };
    ws.onclose = (e) => {
      if (socket.current !== ws) return;
      pending(false);
      waiting.current = "";
      if (fatal) return;
      if (e.code === 4003 || e.code === 4001) {
        active.current = false;
        state(undefined);
        error(
          e.code === 4003
            ? "You were removed by the host."
            : "Session opened in another tab.",
        );
        return;
      }
      if (active.current || !nickname) {
        error("Connection lost. Reconnecting…");
        retry.current = window.setTimeout(() => connect(room), delay.current);
        delay.current = Math.min(10000, delay.current * 2);
      } else error("Could not connect. Please try again.");
    };
  }
  useEffect(() => {
    error("");
    if (page === "room") {
      active.current = true;
      if (!socket.current) connect(code);
      let lock: WakeLockSentinel | undefined;
      async function wake() {
        if (document.hidden || !active.current) return;
        if (socket.current?.readyState === WebSocket.CLOSED) connect(code);
        else if (socket.current?.readyState === WebSocket.OPEN) send("PING");
        try {
          lock = await navigator.wakeLock?.request("screen");
        } catch {}
      }
      wake();
      document.addEventListener("visibilitychange", wake);
      window.addEventListener("online", wake);
      const i = setInterval(() => send("PING"), 20000);
      return () => {
        clearInterval(i);
        lock?.release();
        document.removeEventListener("visibilitychange", wake);
        window.removeEventListener("online", wake);
      };
    }
    active.current = false;
    clearTimeout(retry.current);
    waiting.current = "";
    socket.current?.close();
    socket.current = null;
    state(undefined);
    pending(false);
  }, [page, code]);
  return { s, err, busy, pending, error, connect, send, last };
}
