# Twiggy Genie — Architecture

## Overview

Twiggy Genie is an AI-assisted food-ordering application that uses an agent and Model Context Protocol (MCP) tools to interpret user requests and interact with food-ordering services. The application separates the user interface, authentication, agent orchestration and tool execution.

## System design

```mermaid
flowchart TD
    U[User] --> F[Web frontend — Vercel]
    F -->|Bearer token and chat request| A[FastAPI backend — Render]
    A --> V[Authentication and user context]
    V --> G[Agent orchestration]
    G --> L[LLM provider]
    G -->|Authenticated MCP requests| M[MCP server]
    M --> S[Food-ordering services]
    S --> D[(PostgreSQL)]
    M --> G
    G -->|Response or structured error| A
    A -->|SSE stream or JSON| F
```

## Components

| Component | Responsibility |
|---|---|
| Frontend | Chat interface, session handling, authenticated requests and streaming response display. |
| FastAPI backend | API routing, authentication, user context and chat endpoints. |
| Agent | Interprets requests, selects tools, processes tool results and generates responses. |
| MCP server | Exposes food-ordering capabilities through a structured tool interface. |
| LLM provider | Natural-language interpretation and response generation. |
| PostgreSQL | Persistent application data. |
| Evaluation harness | Exercises authenticated chat and MCP event flows and records results. |

## Request lifecycle

1. The frontend sends a chat request with a bearer token.
2. The backend validates the session and obtains relevant user context, such as dietary preferences, allergens, city and budget.
3. The agent interprets the request and determines whether an MCP tool is needed.
4. When needed, the agent invokes the authenticated MCP endpoint and receives structured results.
5. The agent uses those results to construct a response.
6. The backend returns the response through JSON or Server-Sent Events (SSE). Transport failures are represented as structured errors rather than silently producing an empty stream.

## API interfaces

- `/api/profile` — authenticated profile access.
- `/api/genie/chat` — non-streaming chat.
- `/api/genie/chat/stream` — streaming chat.
- `/mcp` — MCP endpoint.
- `/api/eval/token` — evaluation-token endpoint.

## Security and failure handling

- Bearer authentication protects authenticated application requests.
- Explicit MCP host allowlisting retains DNS-rebinding protection while permitting the configured deployment host.
- MCP transport failures are converted into `MCP_UNAVAILABLE` agent errors.
- The frontend clears invalid or expired stored sessions when streaming requests return HTTP 401.
- Credentials and deployment configuration should be supplied through environment variables, not committed to the repository.

## Deployment

The frontend is deployed through Vercel and the backend through Render. The backend requires a reachable MCP endpoint and an explicit allowed host.

```env
MCP_URL=https://twiggy-genie-api-g8zh.onrender.com/mcp
MCP_ALLOWED_HOSTS=twiggy-genie-api-g8zh.onrender.com
```

## Testing and limitations

The project includes automated regression tests and an evaluation harness for authenticated streaming and MCP workflows. A recorded implementation checkpoint reported 24 passing tests and a successful frontend production build. Live provider timeouts and deployment configuration can affect end-to-end availability; local test success does not establish production readiness. The latest deployed revision and live evaluation outcomes should be verified separately.

## Design rationale

Separating the agent from MCP tools keeps natural-language interpretation distinct from service operations. Structured tool results provide a basis for grounded responses, while explicit authentication, host validation and error handling improve the reliability of the request lifecycle.
