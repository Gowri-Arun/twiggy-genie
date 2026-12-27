import type { Profile } from "../types";

interface GenieResolveCardsProps {
  alternatives: Record<string, unknown>[];
  profile: Profile;
  onReviewTradeoff: (dishId: string) => void;
  busy: boolean;
}

const rupees = (value?: unknown) =>
  `Rs ${Number(value || 0).toLocaleString("en-IN")}`;

export function GenieResolveCards({
  alternatives,
  profile,
  onReviewTradeoff,
  busy,
}: GenieResolveCardsProps) {
  return (
    <section className="resolve-section">
      <div className="resolve-header">
        <div className="resolve-badge-row">
          <span className="resolve-pill">Genie Resolve</span>
          <span className="locked-pill">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4">
              <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
              <path d="M7 11V7a5 5 0 0 1 10 0v4" />
            </svg>
            Safety constraints locked
          </span>
        </div>
        <h2>Resolve a preference trade-off</h2>
        <p className="results-sub">
          Your diet ({profile.diet}) and allergens (
          {profile.allergens.length ? profile.allergens.join(", ") : "none"}) are
          preserved. Review any flexible preference adjustment below before accepting.
        </p>
      </div>

      <div className="resolve-grid">
        {alternatives.map((option) => {
          const dish = (option.dish || {}) as Record<string, unknown>;
          const changes = (option.relaxations || {}) as Record<string, unknown>;
          const activeChanges = Object.entries(changes).filter(
            ([, value]) => Number(value) > 0
          );
          const dishId = String(dish.id || "");
          const reason = option.reason ? String(option.reason) : null;

          return (
            <article className="resolve-card" key={dishId}>
              <div className="resolve-card-top">
                <div>
                  <span className="resolve-eyebrow">Proposed alternative</span>
                  <h3>{String(dish.name || "Alternative dish")}</h3>
                </div>
                <div className="resolve-price-eta">
                  <strong>{rupees(dish.price)}</strong>
                  {option.eta_minutes !== undefined && (
                    <span>{String(option.eta_minutes)} min ETA</span>
                  )}
                </div>
              </div>

              <div className="resolve-comparison">
                <div className="compare-col locked">
                  <span className="compare-label">Preserved (Locked)</span>
                  <ul>
                    <li>Diet: {profile.diet}</li>
                    <li>
                      Allergens:{" "}
                      {profile.allergens.length
                        ? `Free of ${profile.allergens.join(", ")}`
                        : "None declared"}
                    </li>
                  </ul>
                </div>

                <div className="compare-col flexible">
                  <span className="compare-label">Flexible adjustment</span>
                  {activeChanges.length > 0 ? (
                    <ul>
                      {activeChanges.map(([key, value]) => (
                        <li key={key}>
                          {key.replaceAll("_", " ")}: <strong>+{String(value)}</strong>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="muted-sm">No preference relaxation listed</p>
                  )}
                </div>
              </div>

              {reason && <p className="resolve-reason">{reason}</p>}

              <button
                type="button"
                className="btn-resolve-review"
                disabled={busy}
                onClick={() => onReviewTradeoff(dishId)}
              >
                Review &amp; decide
              </button>
            </article>
          );
        })}
      </div>
    </section>
  );
}
