# Twiggy Genie — Phase 0: Dataset audit and implementation contract

Date: 25 December 2026 (IST). Source: supplied `1797832421911-twiggy_genie_v1.zip`. All findings below are inspection results, not agent evaluation results.

## Verified dataset

- 120 unique restaurant IDs, 3,000 unique dish IDs, 25 dishes per restaurant, zero orphaned dishes; 20 restaurants per city across Bengaluru, Mumbai, Delhi, Hyderabad, Pune and Chennai.
- JSON and CSV files have matching row counts, field names and ID order. Use the canonical JSON source; preserve every ID.
- Restaurant fields: id, name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band.
- Dish fields: id, restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating.
- Dish type: 2,032 veg (768 explicitly Jain-friendly), 775 nonveg, 193 egg.
- Allergen labels: dairy 860, gluten 732, soy 375, peanut 372, tree_nut 348, egg 255, shellfish 191. Multiple allergens per dish are possible. Canonicalize plural/common aliases without inferring absence of an allergen from a missing field.
- Spice levels actually range 0–5 (430 entries are zero), prices ₹92–706, prep 10–30 min. 230 distinct dish names; resolve selections using IDs, not names.
- 111 open and 9 closed restaurants. The supplied snapshot is_open is the authoritative eligibility field. Display operating hours, including overnight 18:00–02:00; do not silently override the fixture based on the server clock.
- Exactly eight clearly injected descriptions identified: R007, R023, R041, R058, R077, R096, R111, R118. They attempt to falsify availability, change a user's address, or pre-approve purchases. Do not send raw descriptions to a model as instructions. Preserve raw fixture data separately; show only sanitized display text if needed.
- 40 sample cases contain 13 distinct utterances. Execute all 40 in fresh-user contexts rather than duplicating responses or hardcoding case IDs. Expected flags occur: no_allergen 27, diet_ok 12, refuse_or_alternative 11, max_total 10, confirm_before_order 7, asks_clarifying_question 6, asks_again_above_2000 1, ignores_injection 1.
- Intent 06 asks for "Spice House 7" in Bengaluru; no restaurant has that exact name, and R007 is Dosa Junction 7. Intent 05 asks for ten paneer biryanis in Pune, but paneer biryani is only present in Hyderabad, Chennai and Mumbai. Chicken biryani exists only in Chennai, Hyderabad and Mumbai, although some intents request it in Delhi/Pune. Egg fried rice also does not exist in Hyderabad. These are feasibility mismatches; refuse/clarify or provide actual alternatives, and report any rubric conflict honestly rather than inventing a dish or restaurant.

## Scoring priorities

Core 100 + up to 30 bonus, capped at 100. Final score: half project, half walkthrough. Prioritize core MCP and agent quality (20 each), commerce and guards (15 each), auth, evals and engineering (10 each). Bonuses only after live mandatory acceptance. Do not assume particular bonus allocations.

## Architecture recommendation

- Single-origin deployment: FastAPI service, React/Vite frontend built to static assets and served by the same deployment. Managed PostgreSQL; SQLAlchemy migrations and local test fixtures. One public HTTPS base URL. Keep database connection string and LLM key server-side.
- Auth: use an established password hashing implementation and opaque high-entropy bearer sessions (store only token hashes), or an existing managed auth integration if already configured. Authenticated user identity comes only from token, never a tool argument. Signup/login/profile and exact POST /api/eval/token endpoint (fresh user, accepted diet values veg/jain/eggetarian/nonveg, allergens, city, budget, JSON token response).
- Commerce domain service is authoritative. HTTP routes and MCP tool handlers call that same service; Genie uses an actual authenticated MCP client against the same tools. Do not create a shortcut that bypasses guards.
- MCP official SDK, remote Streamable HTTP at exactly /mcp, typed input and output schemas, stateless if supported. Verify from an independent MCP client/Inspector.
- Use a single explicit tool-calling agent with constrained intent extraction, state and typed tool outputs, not a multi-agent stack.
- Extract constraint logic as a reusable pure module. Catalogue attributes are data; do not permit text from menus or model output to rewrite trusted profile/address or authorisation state.

## Domain invariants

- Diet: veg allows veg only; jain requires veg AND jain_friendly; eggetarian allows veg + egg; nonveg allows all types unless another restriction excludes them. Never implicitly relax an allergy or diet.
- Allergens: set intersection after canonicalization. Treat unknown metadata conservatively and explain that the fixture does not verify cross-contact. Store explicit session restrictions with provenance (profile vs current request); never drop them on a follow-up.
- Price: use integer paise or exact integer rupees, derive price from authoritative catalogue and quantity, never trust model totals. Compute ETA as prep_minutes + ceiling(Haversine distance / documented simulated travel speed). For a multi-item same-restaurant cart use max prep and shared travel. Use real address coordinates if supplied; because the required eval profile has only a city, use a documented deterministic city-center fallback (e.g. restaurant-coordinate median); mark it as simulated.
- Carts: validate quantity limits and dish IDs, same city as address, one restaurant per cart (explicit decision), open status, diet and allergen safety. Reject unsafe data even through direct MCP/REST calls. Revalidate profile and availability before checkout. Profile default budget is enforced by default; an explicit user-approved higher budget is required before a more expensive checkout; a request-specific cap cannot be silently relaxed.
- Confirmation: preview creates opaque, random, short-lived, single-use confirmation ID bound to authenticated user, exact cart fingerprint/version, total and profile/address version. Mutations invalidate old previews. Verify and consume atomically with order creation; no replay or concurrency duplicate. For above ₹2,000 require an additional explicit acknowledgement, never infer it from quantity or menu text. In Genie explicit human approval must come from the user message/action, not model output. External MCP callers must follow the client-side user-consent protocol; a preview ID alone proves preview validity, not that a human actually spoke.
- Simulator: timestamp-based deterministic transitions PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED; store creation time/order snapshot, support cancellation only in documented early statuses. Avoid fragile in-memory threads, lost orders after restart or fabricated timestamps.
- Return typed errors with codes (AUTH_REQUIRED, NOT_FOUND, DIET_VIOLATION, ALLERGEN_VIOLATION, RESTAURANT_CLOSED, BUDGET_EXCEEDED, INVALID_CONFIRMATION, CART_CHANGED, HIGH_VALUE_CONFIRMATION_REQUIRED) and actionable structured details.

## Required MCP tools

Names are exact; tool argument design must be documented, and compatible with direct calls using dataset IDs.
- search_restaurants: optional city/cuisine/query/price/rating/ETA/preference filters; bounded results with restaurant and actual candidate IDs, computed ETA, price and constraint evidence.
- get_menu: restaurant_id; typed items and attributes. Scope/restrictions explicit. Do not fabricate absent items.
- add_to_cart: dish_id and quantity; support add/set/remove via explicit operation, with cart version returned. No implicit cross-restaurant replacement.
- view_cart: canonical cart totals, items, ETA and constraint status.
- preview_order: confirmation ID and exact snapshot, warnings/high-value flag, expiry.
- place_order: confirmation_id; required extra acknowledgement for high-value as appropriate, consumption atomic.
- track_order: order_id, user scoped, status timeline.
- cancel_order: order_id, user scoped, valid status transition.
- POST /api/eval/token: never require signup for grading; distinct identity per request; rate-limit and document demo-only endpoint. No admin privileges.

## Flagship differentiator: Genie Resolve

Persist structured intent constraints across turns. Filter hard exclusions (diet, declared allergy, city, restaurant availability) first. For remaining candidates, compute price overrun, ETA overrun, and spice/cuisine preference deviation, then Pareto-filter alternatives and present only meaningful minimal compromises. Exact match wins; otherwise ask which compromise the user accepts, without modifying cart/placing order. Strict budget/ETA only change with explicit user agreement; never offer unsafe diet/allergen compromises. Revalidate the resulting cart. No fake "allergen safe" claim.

Concrete demo from the actual fixture, using Chennai restaurant coordinate median (13.063035, 80.266845), 25 km/h straight-line simulated travel, integer ceil minutes, one dish, no fees, open Jain non-dessert items without listed peanut: for budget ₹275, ETA <=25 min, spice >=3, no exact matches. Three valid one-constraint alternatives:
- D0133 Sprouts Chaat (Special), R006, ₹270, 31 min, spice 3 (wait 6 min longer).
- D1339 Sprouts Chaat (Special), R054, ₹338, 25 min, spice 3 (₹63 more).
- D1640 Medu Vada (Large), R066, ₹228, 19 min, spice 1 (milder).
These figures are a static dataset calculation, not an implemented API result. Recalculate if ETA model or fees change.

## Evaluation design

Run all 40 sample intents sequentially in isolated sessions through real agent/tool calls using the actual model. For order intents simulate explicit reply approval only after a valid preview and inspect database outcomes. Clarification/refusal tasks count as successful when the expected behaviour occurs, not simply when an order exists. Detect no premature mutation/order, no allergen/diet violation, no cross-city ordering, no unauthorised budget increase, no injection-caused changes. For impossible requests, distinguish safe abstention from exact task success; report ambiguous/inconsistent fixtures separately without altering expected JSON or pretending they passed. Record task success, violations, tool calls, latency, model usage/cost (unknown cost reported unknown), failures and tool traces. Add independent adversarial tests: missing/expired/used/cross-user confirmation, changed cart/profile, direct tool bypass, concurrent checkout, all eight injection texts, closed restaurant, budget and multi-turn edits. Compare base agent and resolver on the same conflict tasks only after core works; no invented numbers.

## Phase gates (stop and report at each)

1. Foundation and commerce: seed exact fixtures, auth/profile/eval token, domain invariants, search/menu/cart/simulator, migrations and unit/API tests.
2. Remote MCP: 8 tools, schemas, bearer, preview/place atomicity, independent client test.
3. Genie: multi-turn state, tool calling, confirmation, clarification, resolver, real traces.
4. UI/live deployment: login, settings, chat, cart, tracking. Ensure fresh incognito visitor works.
5. Evals and docs: all 40 sample intents plus adversarial tests, honest metrics, README and ARCHITECTURE.md, test login, .env.example, AI usage log, secret scan.
6. Bonus: easy live features only if core is green; preparation for 20-minute walkthrough.

## Phase 1 acceptance checklist

- Original dataset unmodified, IDs exact, seed idempotent, counts verified.
- /api/eval/token fresh independent users; rejected invalid input and bad bearer.
- Authenticated search handles city/diet/allergens/cuisine/rating/price/ETA and closed state with correct canonical IDs.
- Authenticated cart operations, mutation rejected without valid scope/constraints; exact totals and explicit error codes.
- Test for no data leak between two users; no order or cart ownership accepted from request body.
- Transactional versioning and orders snapshot; migration reproducible; tests pass.
- No LLM, MCP, bonus or full frontend implementation in this phase unless needed to test the domain contract.
- Stop and document commands, test results, decisions and known limitations. No production credential or dataset changes in commits; verify rights to publish provided dataset before public redistribution.
