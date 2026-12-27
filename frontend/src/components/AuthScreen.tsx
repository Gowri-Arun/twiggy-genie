import { FormEvent, useState } from "react";
import { api } from "../api";
import { HERO_FOOD_IMAGE, handleImageError } from "../assets/foodImages";

interface AuthScreenProps {
  onToken: (token: string) => void;
}

export function AuthScreen({ onToken }: AuthScreenProps) {
  const [mode, setMode] = useState<"signup" | "login">("signup");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    try {
      const body = Object.fromEntries(form);
      const result =
        mode === "login"
          ? await api.login(body)
          : await api.signup({
              ...body,
              allergens: String(body.allergens || "")
                .split(",")
                .map((x) => x.trim())
                .filter(Boolean),
              budget: Number(body.budget),
            });
      localStorage.setItem("twiggy_token", result.access_token);
      onToken(result.access_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to authenticate");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-hero">
        <div className="auth-brand-pill">
          <span className="brand-dot" />
          <span>Twiggy Genie</span>
        </div>
        <h1>
          Your cravings.
          <br />
          <span>Your constraints.</span>
          <br />
          Resolved.
        </h1>
        <p className="auth-subtitle">
          A personal food-ordering concierge that locks in your dietary and allergen
          safety before you ever browse a menu.
        </p>

        <div className="auth-feature-grid">
          <div className="auth-feature">
            <span className="feature-badge green">Safety Locked</span>
            <p>Allergens &amp; diet preferences are enforced on every search.</p>
          </div>
          <div className="auth-feature">
            <span className="feature-badge orange">Genie Resolve</span>
            <p>Transparent trade-offs when your exact preference isn&apos;t available.</p>
          </div>
        </div>

        <div className="auth-image-frame">
          <img
            src={HERO_FOOD_IMAGE}
            alt="Freshly prepared meals"
            onError={handleImageError}
          />
        </div>
      </section>

      <section className="auth-form-wrap">
        <form className="auth-card" onSubmit={submit}>
          <div className="auth-card-header">
            <h2>{mode === "signup" ? "Create your food profile" : "Welcome back"}</h2>
            <p>
              {mode === "signup"
                ? "Set your dietary rules once. Genie remembers them everywhere."
                : "Sign in to continue ordering safely."}
            </p>
          </div>

          <div className="auth-switch" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "signup"}
              className={mode === "signup" ? "active" : ""}
              onClick={() => {
                setMode("signup");
                setError("");
              }}
            >
              Create account
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "login"}
              className={mode === "login" ? "active" : ""}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign in
            </button>
          </div>

          <div className="form-fields">
            <label>
              <span>Email address</span>
              <input required name="email" type="email" placeholder="you@example.com" />
            </label>
            <label>
              <span>Password</span>
              <input
                required
                name="password"
                type="password"
                minLength={8}
                placeholder="Minimum 8 characters"
              />
            </label>

            {mode === "signup" && (
              <>
                <div className="form-row-2">
                  <label>
                    <span>City</span>
                    <select name="city" defaultValue="Bengaluru">
                      <option>Bengaluru</option>
                      <option>Mumbai</option>
                      <option>Delhi</option>
                      <option>Hyderabad</option>
                      <option>Pune</option>
                      <option>Chennai</option>
                    </select>
                  </label>
                  <label>
                    <span>Dietary preference</span>
                    <select name="diet" defaultValue="veg">
                      <option value="veg">Vegetarian</option>
                      <option value="jain">Jain</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="nonveg">Non-vegetarian</option>
                    </select>
                  </label>
                </div>

                <div className="form-row-2">
                  <label>
                    <span>Allergens (optional)</span>
                    <input name="allergens" placeholder="dairy, peanut" />
                  </label>
                  <label>
                    <span>Default budget (Rs)</span>
                    <input required name="budget" type="number" min="1" defaultValue="2000" />
                  </label>
                </div>
              </>
            )}
          </div>

          {error && <div className="error-banner">{error}</div>}

          <button className="btn-primary btn-full" disabled={busy}>
            {busy
              ? "Connecting..."
              : mode === "signup"
              ? "Begin safely"
              : "Continue"}
          </button>
        </form>
      </section>
    </main>
  );
}
