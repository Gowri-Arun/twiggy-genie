import { FormEvent } from "react";
import { CUISINE_SHORTCUTS, HERO_FOOD_IMAGE, handleImageError } from "../assets/foodImages";
import type { Profile } from "../types";

interface LandingHeroProps {
  profile: Profile;
  composer: string;
  setComposer: (value: string) => void;
  onSearch: (query: string) => void;
  busy: boolean;
}

const STARTER_CARDS = [
  {
    title: "Top safe picks nearby",
    subtitle: "Restaurants matching your diet & allergen profile",
    query: `Recommend ${"vegetarian"} restaurants in Bengaluru`,
    badge: "Catalogue search",
  },
  {
    title: "Quick dinner under budget",
    subtitle: "Filter by your saved budget and fastest ETA",
    query: "Find fast dinner options within my budget",
    badge: "Budget-aware",
  },
  {
    title: "Browse a popular menu",
    subtitle: "Inspect dishes, spice levels, and allergen tags",
    query: "Show menu for restaurant R001",
    badge: "Menu preview",
  },
];

export function LandingHero({
  profile,
  composer,
  setComposer,
  onSearch,
  busy,
}: LandingHeroProps) {
  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!composer.trim() || busy) return;
    onSearch(composer.trim());
  }

  const starterCards = STARTER_CARDS.map((card, index) =>
    index === 0
      ? {
          ...card,
          query: `Recommend ${profile.diet} restaurants in ${profile.city}`,
        }
      : card
  );

  return (
    <div className="landing-hero">
      <section className="hero-banner">
        <div className="hero-content">
          <div className="hero-pill-row">
            <span className="safety-pill">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
              {profile.diet.toUpperCase()} ·{" "}
              {profile.allergens.length
                ? `No ${profile.allergens.join(", ")}`
                : "No declared allergens"}
            </span>
            <span className="city-pill">{profile.city}</span>
          </div>

          <h1>
            Craving something delicious in {profile.city}?
          </h1>
          <p className="hero-sub">
            Ask Genie in plain English. Every restaurant and dish is checked against
            your locked dietary &amp; allergen rules.
          </p>

          <form className="hero-search-bar" onSubmit={handleSubmit}>
            <svg className="search-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" />
              <path d="m21 21-4.3-4.3" />
            </svg>
            <input
              type="text"
              value={composer}
              onChange={(e) => setComposer(e.target.value)}
              placeholder="What are you craving today?"
              disabled={busy}
            />
            <button type="submit" className="btn-primary" disabled={busy || !composer.trim()}>
              {busy ? "Searching..." : "Ask Genie"}
            </button>
          </form>
        </div>

        <div className="hero-image-card">
          <img
            src={HERO_FOOD_IMAGE}
            alt="Curated food spread"
            onError={handleImageError}
          />
          <div className="hero-image-caption">
            <strong>Genie Resolve</strong>
            <span>Transparent trade-offs, never silent compromises.</span>
          </div>
        </div>
      </section>

      <section className="cuisine-section">
        <div className="section-head">
          <h2>Explore by cuisine</h2>
          <span>Triggers a live catalogue search</span>
        </div>
        <div className="cuisine-strip">
          {CUISINE_SHORTCUTS.map((cuisine) => (
            <button
              key={cuisine.id}
              type="button"
              className="cuisine-chip"
              disabled={busy}
              onClick={() => onSearch(`${cuisine.query} in ${profile.city}`)}
            >
              <div className="cuisine-thumb">
                <img
                  src={cuisine.image}
                  alt={cuisine.label}
                  onError={handleImageError}
                />
              </div>
              <span>{cuisine.label}</span>
            </button>
          ))}
        </div>
      </section>

      <section className="starter-section">
        <div className="section-head">
          <h2>Quick ways to start</h2>
          <span>Tap a card to ask Genie</span>
        </div>
        <div className="starter-grid">
          {starterCards.map((card) => (
            <button
              key={card.title}
              type="button"
              className="starter-card"
              disabled={busy}
              onClick={() => onSearch(card.query)}
            >
              <span className="starter-badge">{card.badge}</span>
              <h3>{card.title}</h3>
              <p>{card.subtitle}</p>
              <span className="starter-arrow">Try this →</span>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
