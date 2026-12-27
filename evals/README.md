# Live Evaluation Harness

`scripts/run_evals.py` evaluates the 40 official supplied intents from the untouched dataset archive through the live authenticated Genie endpoint. It uses a fresh `/api/eval/token` identity for every case and parses actual SSE tool events.

## Run

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
python scripts/run_evals.py --api-url http://127.0.0.1:8000 --limit 40 --pace-seconds 1.1 --resume
```

Resume a partially completed run without re-executing completed case IDs. `BLOCKED` cases are retried, so the command can recover from a temporary provider outage:

```powershell
python scripts/run_evals.py --api-url http://127.0.0.1:8000 --limit 40 --pace-seconds 1.1 --resume
```

The runner is deliberately single-worker (bounded concurrency of one). It enforces at least one second between cases and retries `/api/eval/token` 429 responses up to three times using `Retry-After` when present. It does not print tokens, bearer sessions, confirmations, or credentials. `results.json` and `results.csv` contain only measured records. It validates returned IDs and dish safety against the supplied dataset archive, separately from HTTP/tool success.

`results.json` and `results.csv` are the preserved 40-case production baseline. Do not overwrite them; blocked or error cases are never counted as successful.

To preserve a production baseline while rerunning only failed official cases, write the rerun to a new directory:

```powershell
python scripts/run_evals.py --api-url https://twiggy-genie-api-g8zh.onrender.com --case-ids 7,8,11,18,25,32,39 --pace-seconds 1.1 --output-dir evals/reruns/failed-after-fix
```

For a complete post-deployment comparison run:

```powershell
python scripts/run_evals.py --api-url https://twiggy-genie-api-g8zh.onrender.com --limit 40 --pace-seconds 1.1 --output-dir evals/reruns/full-after-fix
```
