import { getCuisineImage, getDishImage, handleImageError } from "../assets/foodImages";

interface MenuViewProps {
  restaurant?: Record<string, unknown>;
  items: Record<string, unknown>[];
  onAddDish: (dishId: string) => void;
  busy: boolean;
}

const rupees = (value?: unknown) =>
  `Rs ${Number(value || 0).toLocaleString("en-IN")}`;

function VegIndicator({ vegType }: { vegType: string }) {
  const normalized = vegType.toLowerCase();
  const isVeg = normalized === "veg" || normalized === "jain";
  const isEgg = normalized === "eggetarian" || normalized === "egg";
  const colorClass = isVeg ? "veg" : isEgg ? "egg" : "nonveg";

  return (
    <span className={`veg-indicator ${colorClass}`} title={vegType}>
      <span className="veg-dot" />
    </span>
  );
}

export function MenuView({ restaurant, items, onAddDish, busy }: MenuViewProps) {
  const restName = String(restaurant?.name || "Restaurant Menu");
  const cuisine = String(restaurant?.cuisine || "Cuisine");
  const eta = restaurant?.minimum_eta_minutes;

  const seenIds = new Set<string>();
  const uniqueItems = items.filter((item) => {
    const id = String(item.id || "");
    if (!id) return true;
    if (seenIds.has(id)) return false;
    seenIds.add(id);
    return true;
  });

  return (
    <section className="menu-section">
      <div className="menu-hero-header">
        <img
          src={getCuisineImage(cuisine)}
          alt={cuisine}
          className="menu-hero-img"
          onError={handleImageError}
        />
        <div className="menu-hero-overlay">
          <span className="cuisine-tag light">{cuisine}</span>
          <h2>{restName}</h2>
          {eta !== undefined && eta !== null && (
            <p className="menu-eta">Estimated delivery: {String(eta)} mins</p>
          )}
        </div>
      </div>

      <div className="dish-grid">
        {uniqueItems.map((item) => {
          const id = String(item.id || "");
          const name = String(item.name || "Dish");
          const vegType = String(item.veg_type || "veg");
          const spice = item.spice_level;
          const allergens = Array.isArray(item.allergens)
            ? (item.allergens as string[])
            : [];

          return (
            <article className="dish-card" key={id}>
              <div className="dish-card-top">
                <div className="dish-info">
                  <div className="dish-badges">
                    <VegIndicator vegType={vegType} />
                    <span className="veg-label">{vegType}</span>
                    {spice !== undefined && spice !== null && (
                      <span className="spice-tag">Spice {String(spice)}</span>
                    )}
                  </div>
                  <h3>{name}</h3>
                  <p className="dish-price">{rupees(item.price)}</p>
                  <p className="dish-allergens">
                    {allergens.length > 0
                      ? `Contains: ${allergens.join(", ")}`
                      : "No listed allergens"}
                  </p>
                </div>

                <div className="dish-thumb-col">
                  <div className="dish-thumb-wrap">
                    <img
                      src={getDishImage(name, cuisine, id)}
                      alt={name}
                      onError={handleImageError}
                    />
                  </div>
                  <button
                    type="button"
                    className="btn-add-dish"
                    disabled={busy}
                    onClick={() => onAddDish(id)}
                  >
                    ADD +
                  </button>
                </div>
              </div>
            </article>
          );
        })}
      </div>

      <p className="safety-disclaimer">
        Listed allergens do not establish the absence of kitchen cross-contact.
      </p>
    </section>
  );
}
