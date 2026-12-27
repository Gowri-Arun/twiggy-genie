import type { AgentResponse, Cart, Profile, ToolEvent } from "./types";

const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
export const auth = (token: string) => ({ Authorization: `Bearer ${token}` });

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const response = await fetch(`${API}${path}`, { ...options, headers: { "Content-Type": "application/json", ...(token ? auth(token) : {}), ...options.headers } });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new ApiError(body?.error?.message || `Request failed (${response.status})`, response.status);
  return body;
}

export const api = {
  signup: (body: Record<string, unknown>) => request<{ access_token: string }>("/api/auth/signup", { method: "POST", body: JSON.stringify(body) }),
  login: (body: Record<string, unknown>) => request<{ access_token: string }>("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
  profile: (token: string) => request<Profile>("/api/profile", {}, token),
  updateProfile: (token: string, body: Record<string, unknown>) => request<Profile>("/api/profile", { method: "PUT", body: JSON.stringify(body) }, token),
  cart: (token: string) => request<Cart>("/api/cart", {}, token),
  track: (token: string, id: string) => request<Record<string, unknown>>(`/api/orders/${id}`, {}, token),
  cancel: (token: string, id: string) => request<Record<string, unknown>>(`/api/orders/${id}/cancel`, { method: "POST" }, token),
};

export async function streamChat(token: string, message: string, conversationId: string | null, onTool: (event: ToolEvent) => void): Promise<AgentResponse> {
  const response = await fetch(`${API}/api/genie/chat/stream`, { method: "POST", headers: { ...auth(token), "Content-Type": "application/json", Accept: "text/event-stream" }, body: JSON.stringify({ message, conversation_id: conversationId }) });
  if (!response.ok || !response.body) throw new ApiError(`Chat unavailable (${response.status})`, response.status);
  const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = ""; let current = "";
  while (true) {
    const { value, done } = await reader.read(); if (done) break;
    buffer += decoder.decode(value, { stream: true }); const frames = buffer.split("\n\n"); buffer = frames.pop() || "";
    for (const frame of frames) {
      for (const line of frame.split("\n")) {
        if (line.startsWith("event: ")) current = line.slice(7);
        if (line.startsWith("data: ")) { const data = JSON.parse(line.slice(6)); if (current === "tool_call") onTool(data); if (current === "response") return data; }
      }
    }
  }
  throw new Error("Agent stream ended without a response");
}
