# 🍊 Twiggy Genie

### Discover intelligently. Decide transparently. Order safely.

**A constraint-aware AI food commerce agent powered by the Model Context Protocol (MCP).**

[Live Application](https://twiggy-geniee-seven.vercel.app) · [Backend API](https://twiggy-genie-api-g8zh.onrender.com) · [API Documentation](https://twiggy-genie-api-g8zh.onrender.com/docs)

Built for **India AI Open 2026 — Round 2 | AI Engineer Build Challenge**.

## The Problem

Food discovery involves competing preferences: budget, delivery time, cuisine, dietary restrictions and allergens. A useful commerce agent must do more than generate convincing recommendations. It must recognise infeasibility, explain trade-offs and execute transactions safely.

## Meet Genie Resolve

Genie Resolve is a constraint-aware decision engine that identifies feasible alternatives when the original request cannot be satisfied. It separates immutable safety constraints from negotiable preferences and identifies minimal preference adjustments for explicit user approval.

| Hard constraints | Negotiable preferences |
|---|---|
| Dietary restrictions | Budget |
| Allergen restrictions | Delivery time |
| Authentication and ownership | Cuisine preferences |
| Explicit purchase authorisation | Other flexible preferences |

For example, when a vegetarian meal under ₹150 arriving within 20 minutes is unavailable, Genie Resolve can identify eligible alternatives involving a higher budget or longer delivery time. Dietary and allergen restrictions are never silently relaxed.

## Key Features

- Conversational restaurant discovery, menu browsing, cart management and checkout.
- Constraint-aware recommendations and transparent trade-offs.
- Eight authenticated MCP commerce tools using the official SDK.
- Visible tool activity and streamed interaction events.
- Multi-turn conversational context and personalised discovery.
- Explicit checkout confirmation and high-value purchase safeguards.
- Order tracking and cancellation.
- Responsive visual food-commerce interface.

## Architecture

```mermaid
flowchart TD
    A[React + TypeScript / Vercel] -->|REST / SSE| B[FastAPI / Render]
    B --> C[Agent Orchestrator]
    C --> D[LLM Provider]
    C --> E[Genie Resolve]
    C --> F[MCP Client]
    E --> F
    F -->|Streamable HTTP| G[Authenticated MCP Tools]
    G --> H[Commerce Services]
    H --> I[PostgreSQL / Neon]
```

> The LLM interprets. The resolver calculates. MCP communicates. The backend validates. The database commits.

Probabilistic language understanding is separated from deterministic commerce operations. The language model is not the final authority over sensitive transactions.

## MCP Tool Catalogue

| Tool | Responsibility |
|---|---|
| `search_restaurants` | Discover eligible restaurants |
| `get_menu` | Retrieve menu items |
| `add_to_cart` | Add selected items |
| `view_cart` | Retrieve authenticated user's cart |
| `preview_order` | Generate order preview and confirmation identifier |
| `place_order` | Execute explicitly authorised purchase |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel eligible order |

**Transport:** Streamable HTTP  
**Endpoint:** `https://twiggy-genie-api-g8zh.onrender.com/mcp`  
**Authentication:** Bearer token

## Safety by Design

| Risk | Protection |
|---|---|
| Unauthorised purchases | Explicit confirmation |
| Confirmation replay | Single-use confirmation identifiers |
| Stale previews | Expiration and cart consistency checks |
| Cross-user access | Authenticated resource ownership checks |
| Dietary and allergen conflicts | Deterministic eligibility validation |
| Prompt injection | Catalogue content treated as untrusted data |
| High-value purchases | Additional confirmation above ₹2,000 |
| Closed restaurants | Backend eligibility checks |
| Concurrent checkout | Transactional consistency protections |

Catalogue-level allergen filtering cannot guarantee absence of real-world cross-contact.

## Evaluation and Performance

### Recorded Production Evaluation Baseline

| Metric | Observed result |
|---|---:|
| Evaluation cases | 40 |
| Passed | 33 |
| Failed | 4 |
| Execution errors | 3 |
| Overall pass rate | **82.5%** |
| Observed safety violations | **0** |
| Observed unauthorised orders | **0** |
| Mean response latency | 9.58 s |
| P95 response latency | 17.40 s |

| Capability | Passed |
|---|---:|
| Constraint conflict handling | 11/11 |
| Restaurant discovery | 14/15 |
| Checkout safeguards | 6/7 |
| High-value purchase safeguards | 1/1 |
| Clarification handling | 1/6 |

The baseline exposed weaknesses in underspecified requests and intermittent execution failures, informing subsequent targeted fixes. Unsuccessful cases are included. These figures represent the recorded baseline, not a verified evaluation of the latest deployment.

### Discovery Optimisation

| Metric | Before | After |
|---|---:|---:|
| MCP calls | 20 | 1 |
| Observed local latency | 22.48 s | 2.60 s |

Approximately **8.65× faster execution** in this observed local scenario, not a guaranteed system-wide speedup.

### Reproduce the Evaluation

```bash
python scripts/run_evals.py --api-url https://twiggy-genie-api-g8zh.onrender.com --limit 40 --pace-seconds 1.1
```

Evaluation artefacts and methodology are available in `evals/`.

## Dataset

The supplied competition catalogue contains **120 restaurants, 3,000 menu items and 40 evaluation cases**. Food photography is illustrative and does not represent verified photographs of synthetic restaurants. Transactions are simulated; no real food purchases or payments occur.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Agent | OpenAI-compatible LLM interface, Google Gemini |
| Tool protocol | Official MCP Python SDK |
| Database | PostgreSQL, Neon |
| ORM and migrations | SQLAlchemy, Alembic |
| Streaming | Server-Sent Events |
| Deployment | Vercel, Render |
| Testing | Pytest, integration tests, evaluation harness |

## Getting Started

```bash
git clone https://github.com/Gowri-Arun/twiggy-genie.git
cd twiggy-genie
python -m venv .venv
```

Activate the virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend using `.env.example`, including:

```env
DATABASE_URL=
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
MCP_URL=
FRONTEND_ORIGINS=
```

Apply migrations and initialise the supplied dataset according to the deployment documentation.

```bash
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In a separate terminal:

```bash
cd frontend
npm ci
```

Set `VITE_API_URL=http://localhost:8000` in the frontend environment and run:

```bash
npm run dev
```

### Testing

From the repository root:

```bash
python -m pytest
cd frontend
npm run build
```

## Evaluator Integration

```http
POST /api/eval/token
Content-Type: application/json
```

```json
{
  "diet": "veg",
  "allergens": ["peanuts"],
  "city": "Bengaluru",
  "budget": 500
}
```

Response:

```json
{"token": "<bearer_token>"}
```

Use the returned token for subsequent MCP requests:

```http
Authorization: Bearer <bearer_token>
```

## Engineering Highlights

- Shared commerce services across REST and MCP interfaces.
- Database-backed commerce state and transactional validation.
- PostgreSQL migration and integration verification.
- Structured provider and MCP error handling.
- Reproducible evaluation scripts and machine-readable results.
- Configurable LLM provider integration.
- Documented deployment configuration.

## Repository Documentation

| Document | Purpose |
|---|---|
| `ARCHITECTURE.md` | System design |
| `DEPLOYMENT.md` | Production deployment |
| `.env.example` | Environment configuration |
| `evals/README.md` | Evaluation methodology |
| `evals/REPORT.md` | Evaluation results |

## Known Limitations and Future Work

- Recommendation quality depends on catalogue coverage and search semantics; some discovery requests may return no matches unexpectedly.
- External model latency and hosting cold starts affect response times.
- Underspecified conversational requests remain an area for improvement.
- Conversation state is currently maintained in memory.
- Food photography is illustrative.
- Future work includes persistent conversation state, improved semantic retrieval, latency optimisation and broader adversarial evaluation.

## AI-Assisted Development

AI-assisted development tools supported implementation, debugging, code review, test generation and documentation. Engineering decisions, integration, deployment and evaluation were directed by the developer. Known limitations are documented rather than concealed.

## Author

**Gowri Arun**  
B.Tech Computer Science and Engineering  
Indian Institute of Information Technology Kottayam  
[GitHub](https://github.com/Gowri-Arun)

---

**Good AI understands what users want. Responsible AI also understands what it must never compromise.**
