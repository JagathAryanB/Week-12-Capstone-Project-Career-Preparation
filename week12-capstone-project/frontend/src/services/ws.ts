export function connectProjectSocket(
  projectId: number,
  onMessage: (payload: Record<string, unknown>) => void
): WebSocket | null {
  try {
    const token = localStorage.getItem("taskflow_access_token");
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const url = `${proto}//${host}/ws/projects/${projectId}${token ? `?token=${encodeURIComponent(token)}` : ""}`;
    const ws = new WebSocket(url);
    ws.onmessage = (event) => {
      try {
        onMessage(JSON.parse(event.data));
      } catch {
        // ignore malformed frames
      }
    };
    return ws;
  } catch {
    return null;
  }
}

