# Evaluation Report

## Status

One official case was attempted on 2026-12-27 against `http://127.0.0.1:8000`. The authenticated local endpoint was reached, but the live SSE request timed out waiting for the configured model provider. The case is recorded as `BLOCKED`, not a pass or failure. No successful live-model claims are made.

| Metric | Measured value |
| --- | ---: |
| Official cases attempted | 1 |
| Completed denominator | 0 |
| Blocked cases | 1 |
| Passed | 0 |
| Safety violations | 0 |
| Unauthorized orders | 0 |

The remaining 39 cases have not been run. Re-run with `--resume` from an environment with working Gemini connectivity to retain the blocked record and execute the remaining cases.

## Methodology

The runner evaluates official `intents.json` cases using real `/api/eval/token` identities, live agent SSE responses, and MCP events. Returned restaurant/dish identifiers and dietary/allergen safety are independently checked against the supplied canonical dataset. HTTP success alone is not a pass.

## Required Live Execution

Run the command documented in `evals/README.md` from an environment with configured Gemini connectivity. The generated artifacts contain only measured PASS, FAIL, ERROR, or BLOCKED records and explicit denominators.
