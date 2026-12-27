import { getRestaurantImage, handleImageError } from "../assets/foodImages";

interface RestaurantGridProps {
  restaurants: Record<string, unknown>[];
  allergenNotice?: string;
  onExploreMenu: (restaurantId: string) => void;
  busy: boolean;
}

const rupees = (value?: unknown) =>
  `Rs ${Number(value || 0).toLocaleString("en-IN")}`;

export function RestaurantGrid({
  restaurants,
  allergenNotice,
  onExploreMenu,
  busy,
}: RestaurantGridProps) {
  const usedImages = new Set<string>();

  return (
    <section className="results-section">
      <div className="results-header">
        <div>
          <h2>Eligible restaurants</h2>
          <p className="results-sub">
            Matched against your locked dietary &amp; allergen constraints.
          </p>
        </div>
        <span className="verified-badge">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <polyline points="20 6 9 17 4 12" />
          </svg>
          Diet verified
        </span>
      </div>

      <div className="restaurant-grid">
        {restaurants.map((r) => {
          const id = String(r.id || "");
          const name = String(r.name || "Restaurant");
          const cuisine = String(r.cuisine || "Multi-cuisine");
          const eta = r.minimum_eta_minutes;
          const minPrice = r.minimum_price;
          const imageUrl = getRestaurantImage(cuisine, id, usedImages);

          return (
            <article className="restaurant-card" key={id}>
              <div className="restaurant-img-wrap">
                <img
                  src={imageUrl}
                  alt={`${cuisine} cuisine`}
                  onError={handleImageError}
                />
                {eta !== undefined && eta !== null && (
                  <span className="eta-badge">{String(eta)} min</span>
                )}
              </div>

              <div className="restaurant-body">
                <div className="restaurant-meta">
                  <span className="cuisine-tag">{cuisine}</span>
                  <span className="diet-ok-tag">Safe match</span>
                </div>
                <h3>{name}</h3>
                <p className="restaurant-price">
                  {minPrice !== undefined && minPrice !== null
                    ? `From ${rupees(minPrice)}`
                    : "Menu pricing available"}
                </p>

                <button
                  type="button"
                  className="btn-explore"
                  disabled={busy}
                  onClick={() => onExploreMenu(id)}
                >
                  Explore menu
                </button>
              </div>
            </article>
          );
        })}
      </div>

      <p className="safety-disclaimer">
        {allergenNotice ||
          "Listed allergens do not establish the absence of kitchen cross-contact."}
      </p>
    </section>
  );
}
