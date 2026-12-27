# Evaluation Report

## Production Baseline

The preserved 2026-12-27 production run against `https://twiggy-genie-api-g8zh.onrender.com` completed all 40 official cases. `evals/results.json` and `evals/results.csv` are the measured baseline artifacts and must not be overwritten by reruns.

| Metric | Measured value |
| --- | ---: |
| Official cases attempted | 40 |
| Completed denominator | 40 |
| Passed | 33 (82.5%) |
| Failed | 4 |
| Errors | 3 |
| Safety violations | 0 |
| Unauthorized orders | 0 |
| Mean latency | 9,577.225 ms |
| Total tokens | 28,030 |

The unsuccessful cases were 7, 8, 11, 18, 25, 32, and 39. Cases 7, 8, and 11 returned HTTP 200 but no SSE response event: transport/runtime errors, not scored agent behavior. Cases 18, 25, 32, and 39 were genuine clarification failures: first-turn anaphoric quantity changes were incorrectly resolved as catalogue discovery. The 2026-12-27 MCP host fix addresses the transport failures; the subsequent clarification fix adds a deterministic first-turn context check without changing safety or checkout behavior.

Category baseline: constraint conflict 11/11, high value 1/1, discovery 14/15, checkout guard 6/7, clarification 1/6. The earlier generic clarification case (case 4) was accepted by the evaluator as `none`, but incurred 20 MCP calls; the new first-turn context check removes this fan-out for anaphoric quantity changes.

## Methodology

The runner evaluates official `intents.json` cases using real `/api/eval/token` identities, live agent SSE responses, and MCP events. Returned restaurant/dish identifiers and dietary/allergen safety are independently checked against the supplied canonical dataset. HTTP success alone is not a pass.

## Required Live Execution

Run the command documented in `evals/README.md` from an environment with configured Gemini connectivity. Write reruns to a separate output directory so the baseline remains comparable. The generated artifacts contain only measured PASS, FAIL, ERROR, or BLOCKED records and explicit denominators.
