import { FormEvent, useEffect, useState } from "react";
import { ApiError, api, streamChat } from "./api";
import type { AgentResponse, Cart, Profile, ToolEvent } from "./types";
import { AuthScreen } from "./components/AuthScreen";
import { LandingHero } from "./components/LandingHero";
import { RestaurantGrid } from "./components/RestaurantGrid";
import { MenuView } from "./components/MenuView";
import { GenieResolveCards } from "./components/GenieResolveCards";
import { CartSidebar } from "./components/CartSidebar";
import { HowGenieWorksDrawer } from "./components/HowGenieWorksDrawer";

const rupees = (value?: unknown) =>
  `Rs ${Number(value || 0).toLocaleString("en-IN")}`;
const list = (value: unknown) =>
  Array.isArray(value) ? (value as Record<string, unknown>[]) : [];

function LoadingSkeleton() {
  return (
    <div className="skeleton-wrap" aria-label="Genie is thinking">
      <div className="skeleton-bar short" />
      <div className="skeleton-grid">
        <div className="skeleton-card" />
        <div className="skeleton-card" />
      </div>
    </div>
  );
}

function AnswerView({
  response,
  profile,
  send,
  setComposer,
  busy,
}: {
  response: AgentResponse;
  profile: Profile;
  send: (message: string) => void;
  setComposer: (message: string) => void;
  busy: boolean;
}) {
  const answer = response.answer;
  const status = String(answer.status || "response");

  if (status === "exact") {
    const restaurants = list(answer.restaurants);
    if (restaurants.length === 0) {
      return (
        <section className="assistant-bubble">
          <h3>No matching options found</h3>
          <p>
            We couldn&apos;t find an option matching your current preferences.
            Try adjusting your budget, cuisine or delivery time. Your dietary
            and allergen restrictions remain protected.
          </p>
        </section>
      );
    }
    return (
      <RestaurantGrid
        restaurants={restaurants}
        allergenNotice={
          answer.allergen_notice ? String(answer.allergen_notice) : undefined
        }
        onExploreMenu={(id) => send(`Show menu for restaurant ${id}`)}
        busy={busy}
      />
    );
  }

  if (status === "menu") {
    const data =
      ((answer.result as Record<string, unknown>)?.data as Record<
        string,
        unknown
      >) || {};
    return (
      <MenuView
        restaurant={data.restaurant as Record<string, unknown> | undefined}
        items={list(data.items)}
        onAddDish={(id) => send(`Add dish ${id} to my cart`)}
        busy={busy}
      />
    );
  }

  if (status === "alternatives") {
    const alternatives = list(answer.alternatives);
    if (alternatives.length > 0) {
      return (
        <GenieResolveCards
          alternatives={alternatives}
          profile={profile}
          onReviewTradeoff={(dishId) =>
            setComposer(`I want to review the trade-off for dish ${dishId}`)
          }
          busy={busy}
        />
      );
    }
  }

  if (status === "none" || status === "alternatives") {
    return (
      <section className="assistant-bubble">
        <h3>No matching options found</h3>
        <p>
          We couldn&apos;t find an option matching your current preferences.
          Try adjusting your budget, cuisine or delivery time. Your dietary and
          allergen restrictions remain protected.
        </p>
      </section>
    );
  }

  if (
    status === "clarification" ||
    status === "clarify" ||
    status === "needs_clarification"
  ) {
    return (
      <section className="assistant-bubble">
        <h3>Quick question</h3>
        <p>
          {String(
            answer.question ||
              answer.message ||
              "Could you clarify your preference?"
          )}
        </p>
      </section>
    );
  }

  if (status === "error" || status === "failed") {
    return (
      <section className="error-banner">
        <span>
          {String(
            answer.message ||
              "Something went wrong while checking the catalogue. Please try again."
          )}
        </span>
      </section>
    );
  }

  if (status === "awaiting_confirmation") {
    const preview = answer.preview as Record<string, unknown>;
    const snapshot = preview.snapshot as Record<string, unknown>;
    const highValue = Boolean(preview.high_value_confirmation_required);

    return (
      <section className="confirmation-card">
        <span className="confirm-eyebrow">Order Preview</span>
        <h2>{rupees(snapshot?.total)} · Ready for your decision</h2>
        <p className="confirm-sub">
          This preview expires {String(preview.expires_at)}. Nothing is ordered
          until you confirm.
        </p>
        {highValue && (
          <div className="high-value-alert">
            <strong>High-value safeguard:</strong> This order exceeds Rs 2,000
            and requires explicit acknowledgement.
          </div>
        )}
        <button
          type="button"
          className="btn-primary"
          disabled={busy}
          onClick={() => send(highValue ? "confirm high value" : "confirm")}
        >
          {highValue ? "Acknowledge & confirm order" : "Confirm this order"}
        </button>
      </section>
    );
  }

  if (status === "ordered") {
    const order = ((answer.result as Record<string, unknown>)?.data ||
      {}) as Record<string, unknown>;
    return (
      <section className="confirmation-card success">
        <span className="confirm-eyebrow">Order Confirmed</span>
        <h2>Order {String(order.id)}</h2>
        <p className="confirm-sub">
          {rupees(order.total)} · Status: {String(order.status)}
        </p>
      </section>
    );
  }

  if (status === "high_value_ack_required") {
    return (
      <section className="confirmation-card">
        <span className="confirm-eyebrow">Safeguard Check</span>
        <h2>One more acknowledgement</h2>
        <p className="confirm-sub">{String(answer.message)}</p>
        <button
          type="button"
          className="btn-primary"
          disabled={busy}
          onClick={() => send("confirm high value")}
        >
          Acknowledge and confirm
        </button>
      </section>
    );
  }

  return (
    <section className="assistant-bubble">
      <h3>{status.replaceAll("_", " ")}</h3>
      <p>{String(answer.message || "No action was completed.")}</p>
    </section>
  );
}

function Workspace({
  token,
  profile,
  logout,
}: {
  token: string;
  profile: Profile;
  logout: () => void;
}) {
  const [cart, setCart] = useState<Cart | null>(null);
  const [conversation, setConversation] = useState<string | null>(null);
  const [response, setResponse] = useState<AgentResponse | null>(null);
  const [lastUserMessage, setLastUserMessage] = useState<string | null>(null);
  const [events, setEvents] = useState<ToolEvent[]>([]);
  const [composer, setComposer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [order, setOrder] = useState<Record<string, unknown> | null>(null);

  const refreshCart = () => api.cart(token).then(setCart).catch(() => undefined);
  useEffect(() => {
    refreshCart();
  }, []);

  async function send(message = composer) {
    if (!message.trim() || busy) return;
    setBusy(true);
    setError("");
    setEvents([]);
    setLastUserMessage(message.trim());
    try {
      const result = await streamChat(token, message, conversation, (event) =>
        setEvents((previous) => [...previous, event])
      );
      setConversation(result.conversation_id);
      setResponse(result);
      setEvents(result.events);
      if (
        ["cart_updated", "ordered", "awaiting_confirmation", "cart"].includes(
          String(result.answer.status)
        )
      ) {
        refreshCart();
      }
      if (result.answer.status === "ordered") {
        setOrder(
          ((result.answer.result as Record<string, unknown>)?.data ||
            null) as Record<string, unknown> | null
        );
      }
      setComposer("");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        logout();
        return;
      }
      setError(err instanceof Error ? err.message : "Chat failed");
    } finally {
      setBusy(false);
    }
  }

  async function cancelOrder() {
    if (!order?.id) return;
    try {
      setOrder(await api.cancel(token, String(order.id)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancellation failed");
    }
  }

  function handleComposerSubmit(event: FormEvent) {
    event.preventDefault();
    send();
  }

  return (
    <div className="app-shell">
      <header className="top-nav">
        <div className="nav-brand" onClick={() => setResponse(null)} role="button" tabIndex={0}>
          <span className="brand-dot" />
          <span className="brand-name">
            twiggy <strong>genie</strong>
          </span>
          <span className="brand-tagline">Your cravings. Your constraints. Resolved.</span>
        </div>

        <div className="nav-right">
          <div className="nav-profile-pill" title="Locked dietary & allergen profile">
            <span className="pill-dot" />
            <span>
              {profile.diet} · {profile.city} · {rupees(profile.budget)}
            </span>
          </div>
          <button
            type="button"
            className="btn-ghost"
            onClick={() => {
              localStorage.removeItem("twiggy_token");
              logout();
            }}
          >
            Sign out
          </button>
        </div>
      </header>

      <main className="workspace-grid">
        <div className="main-column">
          {!response && !busy ? (
            <LandingHero
              profile={profile}
              composer={composer}
              setComposer={setComposer}
              onSearch={send}
              busy={busy}
            />
          ) : (
            <div className="conversation-area">
              {lastUserMessage && (
                <div className="user-bubble-row">
                  <div className="user-bubble">{lastUserMessage}</div>
                </div>
              )}

              {error && (
                <div className="error-banner">
                  <span>{error}</span>
                  {lastUserMessage && (
                    <button
                      type="button"
                      className="btn-retry"
                      onClick={() => send(lastUserMessage)}
                    >
                      Retry
                    </button>
                  )}
                </div>
              )}

              {busy ? (
                <LoadingSkeleton />
              ) : (
                response && (
                  <AnswerView
                    response={response}
                    profile={profile}
                    send={send}
                    setComposer={setComposer}
                    busy={busy}
                  />
                )
              )}

              <div className="quick-chips-row">
                <button
                  type="button"
                  className="quick-chip"
                  disabled={busy}
                  onClick={() => setResponse(null)}
                >
                  ← Back to discovery
                </button>
                <button
                  type="button"
                  className="quick-chip"
                  disabled={busy}
                  onClick={() => send("What is in my cart?")}
                >
                  View cart
                </button>
                <button
                  type="button"
                  className="quick-chip"
                  disabled={busy}
                  onClick={() => send("Create an order preview")}
                >
                  Order preview
                </button>
              </div>
            </div>
          )}

          <HowGenieWorksDrawer
            events={events}
            total={response?.instrumentation.tool_count || events.length}
          />

          <form className="persistent-composer" onSubmit={handleComposerSubmit}>
            <input
              type="text"
              value={composer}
              onChange={(e) => setComposer(e.target.value)}
              placeholder="Ask Genie about food, menus, trade-offs, or your cart..."
              disabled={busy}
            />
            <button
              type="submit"
              className="btn-primary"
              disabled={busy || !composer.trim()}
            >
              {busy ? "Working..." : "Send"}
            </button>
          </form>
        </div>

        <CartSidebar
          cart={cart}
          order={order}
          busy={busy}
          onReviewOrder={() => send("Create an order preview")}
          onCancelOrder={cancelOrder}
        />
      </main>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("twiggy_token"));
  const [profile, setProfile] = useState<Profile | null>(null);

  const logout = () => {
    localStorage.removeItem("twiggy_token");
    setToken(null);
    setProfile(null);
  };

  useEffect(() => {
    if (token) api.profile(token).then(setProfile).catch(logout);
  }, [token]);

  return !token || !profile ? (
    <AuthScreen onToken={setToken} />
  ) : (
    <Workspace token={token} profile={profile} logout={logout} />
  );
}
