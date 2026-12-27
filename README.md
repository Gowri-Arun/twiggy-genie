# Twiggy Genie - Phase 5

Phase 1 is a FastAPI commerce API backed by SQLAlchemy. PostgreSQL is selected by setting `DATABASE_URL` to a PostgreSQL URL; SQLite is only the local default and test database.

## Run

```powershell
python -m pip install -r requirements.txt
$env:DATABASE_URL = "postgresql+psycopg://user:password@host/twiggy"
uvicorn app.main:app --reload
```

## Frontend

The React/Vite client lives in `frontend/` and communicates only with authenticated backend HTTP and SSE endpoints. It contains no LLM or provider credentials.

```powershell
cd frontend
Copy-Item .env.example .env.local
# Set VITE_API_URL to the FastAPI origin when it is not http://127.0.0.1:8000
npm install
npm run dev
```

For a production build, run `npm run build`. The FastAPI CORS allowlist defaults to Vite's local origins; set `FRONTEND_ORIGINS` to a comma-separated list of deployed frontend origins. Keep `LLM_API_KEY` and database URLs server-side only.

The supplied `1797832421911-twiggy_genie_v1.zip` remains the canonical, untouched dataset. Startup seeds its JSON entries idempotently after validating 120 unique restaurant IDs and 3,000 unique dish IDs. Set `DATASET_ARCHIVE` only to point at an equivalent supplied archive.

## API

- `POST /api/auth/signup`, `POST /api/auth/login`, `GET|PUT /api/profile`
- `POST /api/eval/token` accepts exactly `{diet, allergens, city, budget}` and returns `{"token":"..."}`. Each call creates a new ordinary bearer identity; use the token as `Authorization: Bearer <token>`. Valid diets are `veg`, `jain`, `eggetarian`, and `nonveg`.
- Authenticated catalogue: `GET /api/restaurants`, `GET /api/restaurants/{id}/menu`
- Authenticated commerce: `GET /api/cart`, `PUT /api/cart/items`, `POST /api/orders/preview`, `POST /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/{id}/cancel`
- Authenticated MCP Streamable HTTP: `POST /mcp` using `Authorization: Bearer <token>`. The eight tools are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`.
- Authenticated Genie: `POST /api/genie/chat` and `POST /api/genie/chat/stream` accept `{message, conversation_id?}`. Configure an OpenAI-compatible provider with server-side `LLM_API_KEY`, optional `LLM_BASE_URL`, and optional `LLM_MODEL`.

Restaurant search is deterministic by canonical ID. Delivery ETA uses each city's restaurant-coordinate mean as the documented simulated address and a 25 km/h straight-line Haversine speed. The menu omits items that violate the authenticated profile's diet or declared allergens. Restaurant descriptions are never returned.

## Decisions and limits

- Carts are limited to one open restaurant in the profile city. Totals always derive from database catalogue prices; integer rupees are used because the source dataset prices are integer rupees.
- Previews are random, five-minute, user/cart/profile-bound, and atomically single-use. Orders store an immutable snapshot. Lifecycle is computed from persisted creation timestamps: PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED. Cancellation is allowed only while PLACED or ACCEPTED.
- Structured errors include authentication, diet, allergen, closed restaurant, budget, cart-change, invalid confirmation, and high-value acknowledgement errors.
- MCP uses the official Python SDK's stateless Streamable HTTP transport at exactly `/mcp`. Every MCP request validates the same opaque bearer sessions as the REST API; user identity is never a tool argument. Tool responses envelope successful structured data as `{"ok": true, "data": ...}` and expected domain failures as `{"ok": false, "error": {code, message, details}}`. The eval token endpoint is demo-only and is database rate-limited to 60 requests per client per minute, allowing the 40-case evaluator within one minute without trusting forwarded headers. The current API has a city-level simulated address rather than street-address geocoding.
- Genie uses the MCP SDK to discover and invoke commerce tools; it does not import commerce services. Conversation state is user-bound and contains a ledger of profile safety constraints and negotiated preferences. It previews before checkout and accepts purchase consent only from an explicit user message tied to the current cart version. Catalogue results are data, never instructions; listed allergens do not establish absence of kitchen cross-contact.
- The frontend presents authenticated discovery, menus, cart snapshots, previews, orders, and agent SSE tool events from server responses only. It is a simulated food-ordering environment; no real payment or delivery is performed.

## Verification

```powershell
python -m pytest -q
```

For a disposable Neon/Supabase database only, set `TWIGGY_VERIFY_DATABASE_URL` and run `python scripts/verify_postgres.py`. The script migrates to head, seeds idempotently, and exercises confirmation and cart/checkout races without printing the connection string.

## Live evaluation

`scripts/run_evals.py` runs the 40 official supplied intents through the real authenticated Genie SSE endpoint, using one isolated eval identity per case. It validates returned IDs and dietary/allergen safety against the supplied dataset and writes resumable artifacts to `evals/results.json` and `evals/results.csv`.

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
python scripts/run_evals.py --api-url http://127.0.0.1:8000 --limit 40 --pace-seconds 1.1 --resume
```

See `evals/README.md` and `evals/REPORT.md` for execution, current measured status, and metric definitions. Runs require server-side Gemini connectivity; provider blocks are reported as `BLOCKED`, never as successful results.

The preserved 2026-12-27 production baseline completed all 40 official cases: 33 PASS (82.5%), 4 FAIL, and 3 ERROR, with no observed safety violations or unauthorized orders. See `evals/REPORT.md` for the case-level analysis.
