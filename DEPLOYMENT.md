# Production Deployment

Twiggy Genie deploys as a Vercel static frontend and a single Render Python web service connected to Neon PostgreSQL. No secrets belong in source control, Vercel client variables, or rendered logs.

## Repository Assets

`1797832421911-twiggy_genie_v1.zip` is a tracked deployment asset. The backend reads it from the repository root by default, validates 120 restaurants and 3,000 dishes, and idempotently seeds absent IDs during startup. Do not set `DATASET_ARCHIVE` in production unless it points to an equivalent mounted file.

## Render

Create a Blueprint from this repository, or create a Python Web Service with these exact settings:

| Setting | Value |
| --- | --- |
| Build command | `pip install -r requirements.txt` |
| Start command | `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/health` |
| Region | Singapore |

Set these backend environment variables in Render:

| Variable | Required value |
| --- | --- |
| `DATABASE_URL` | Existing Neon SQLAlchemy URL, e.g. `postgresql+psycopg://...` |
| `LLM_API_KEY` | Existing Gemini/OpenAI-compatible provider key |
| `LLM_BASE_URL` | Gemini OpenAI-compatible API base URL, without a trailing slash |
| `LLM_MODEL` | Working Gemini model name |
| `MCP_URL` | `https://YOUR-RENDER-SERVICE.onrender.com/mcp` |
| `MCP_ALLOWED_HOSTS` | Exact Render host only, e.g. `twiggy-genie-api-g8zh.onrender.com` |
| `FRONTEND_ORIGINS` | Exact Vercel production origin, e.g. `https://twiggy-genie.vercel.app` |
| `LLM_TIMEOUT_SECONDS` | `45` |
| `DATASET_ARCHIVE` | Leave unset to use the tracked root archive; optional absolute path to an equivalent mounted archive |

Do not configure `DATASET_ARCHIVE`, `LLM_API_KEY`, or database credentials in the repository. Use the Render secret environment-variable UI. `MCP_URL` must use the public Render HTTPS origin because the agent uses the MCP Streamable HTTP endpoint as a real client. `MCP_ALLOWED_HOSTS` preserves MCP DNS-rebinding protection while allowing that public Render Host header.

The start command applies Alembic migrations before the FastAPI lifespan runs. Startup then validates and idempotently seeds the official catalogue before the service becomes healthy. `/api/eval/token` is intentionally public and rate-limited; `/mcp` requires `Authorization: Bearer <token>`.

## Vercel

Import the same Git repository and configure:

| Setting | Value |
| --- | --- |
| Framework preset | Vite |
| Root directory | `frontend` |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output directory | `dist` |

Set `VITE_API_URL` for Production to the Render public origin, without a trailing slash, for example `https://twiggy-genie-api.onrender.com`. This value is public client configuration, not a secret. After Vercel assigns the final production domain, set Render `FRONTEND_ORIGINS` to that exact `https://` origin and redeploy Render. Add preview origins only when needed, as explicit comma-separated origins.

`frontend/vercel.json` provides SPA navigation fallback. Browser API and SSE calls are direct cross-origin HTTPS requests to Render; the backend only permits origins in `FRONTEND_ORIGINS` and does not use cookie credentials.

## Deploy Order

1. Push this commit, including the tracked official archive.
2. Create/configure the Render service and set all backend variables except the final `FRONTEND_ORIGINS` if the Vercel domain is not known yet.
3. Deploy Render. Confirm `GET /health` returns `{"status":"ok"}`. Migrations and seed run in its start command.
4. Create/configure the Vercel project with the settings above and set `VITE_API_URL` to the Render URL.
5. Deploy Vercel, copy its production origin into Render `FRONTEND_ORIGINS`, then redeploy Render.
6. Set Render `MCP_URL` to its own HTTPS `/mcp` URL and redeploy if it was not set before initial deploy.
7. Run the smoke tests below from a trusted terminal. Never paste the returned bearer token into source control or issue trackers.

## Smoke Tests

Replace `https://API.example.com` with the Render URL:

```powershell
$api = "https://API.example.com"
Invoke-RestMethod "$api/health"
$token = (Invoke-RestMethod -Method Post "$api/api/eval/token" -ContentType "application/json" -Body '{"diet":"veg","allergens":["peanut"],"city":"Mumbai","budget":1000}').token
Invoke-RestMethod "$api/api/profile" -Headers @{ Authorization = "Bearer $token" }
Invoke-WebRequest -Method Post "$api/mcp" -Headers @{ Authorization = "Bearer $token"; Accept = "application/json, text/event-stream" } -ContentType "application/json" -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}'
Invoke-WebRequest -Method Post "$api/api/genie/chat/stream" -Headers @{ Authorization = "Bearer $token"; Accept = "text/event-stream" } -ContentType "application/json" -Body '{"message":"show vegetarian food under 500"}'
```

For the browser check, open the Vercel URL, create an account, browse a menu, add a safe item, preview an order, and verify the Genie UI receives SSE tool and response events. Do not place an order unless intentionally exercising the confirmation safeguard.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Render never becomes healthy | Inspect deploy logs for Alembic/Neon connectivity or missing dataset archive. Confirm `DATABASE_URL` uses `postgresql+psycopg://`. |
| `LLM_UNAVAILABLE` | Verify `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, and Render outbound access. Keep keys server-side. |
| Agent MCP errors | Set `MCP_URL` to the Render service's exact public HTTPS `/mcp` URL, not localhost or the Vercel URL. |
| Browser CORS failure | Set `FRONTEND_ORIGINS` to the exact Vercel `https://` origin, with no path or trailing slash, and redeploy Render. |
| SSE buffers or disconnects | Confirm the frontend uses the HTTPS Render URL and inspect Render logs. The endpoint sets `text/event-stream`, `Cache-Control: no-cache`, and `X-Accel-Buffering: no`. |
| Empty catalogue | Ensure the tracked archive is in the deployed commit. Startup verifies and seeds it idempotently after migrations. |
| MCP returns 401 | Obtain a fresh token from login, signup, or public `/api/eval/token`, then send it in the `Authorization: Bearer` header. |
