# AI Development Notes

AI assistance was used for implementation planning and code drafting. All commerce, MCP, and agent behavior is verified by the repository test suite. No production credentials, customer data, or external catalogue changes were supplied to an AI provider during development.

The runtime LLM integration is optional and uses `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`; keys remain server-side. Automated agent tests use mocked providers and are not live-model claims.

Phase 4 used AI assistance for component structure, TypeScript API typing, and visual-system drafting. Backend contracts and safety behavior remain authoritative; the UI renders server-provided data and does not contain provider credentials or commerce decision logic.
