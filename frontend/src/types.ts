export type Profile = { diet: string; allergens: string[]; city: string; budget: number; version: number };
export type Cart = { items: Dish[]; total: number; restaurant_id: string | null; eta_minutes: number | null; version: number };
export type Dish = { id: string; name: string; price: number; quantity?: number; line_total?: number; allergens: string[]; spice_level: number; veg_type: string };
export type ToolEvent = { type: "tool_call"; tool: string; latency_ms: number; ok: boolean };
export type AgentResponse = { conversation_id: string; answer: Record<string, unknown>; events: ToolEvent[]; instrumentation: { model?: string; latency_ms?: number; tool_count?: number; usage?: Record<string, number> } };
