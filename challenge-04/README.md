# Challenge 04 — Reindeer Telemetry Array

`monitor-reindeer` reads one telemetry row per workflow generation, records alerts, waits on a durable timer, and calls the Dapr SDK's `continue_as_new` with the next cycle and accumulated alerts. It stops on `flightReady` before checking the cycle budget.

The supplied Comet data produces `cyclesRun: 4`, `alertCount: 2`, and `status: flight-ready`. Alerts are heart rate 91 on cycle 2 and harness tension 455 on cycle 3.

From `challenge-04`, use the shared `.venv` in the repository root with Dapr 1.19+:

```powershell
dapr run --app-id advent-challenge-04 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py --exit-after-run
```

For the optional Diagrid run, use the existing `advent-of-workflow` project and set `CHALLENGE04_EVIDENCE_DIR=evidence/diagrid` before running `diagrid dev run --project advent-of-workflow --id advent-challenge-04 -- ..\.venv\Scripts\python.exe app.py`. The local run writes to `evidence/local` by default.

The local `Event History.png` shows the final generation's short history with one `read-telemetry` activity. `Diagrid Workflow.png` shows the completed graph of the same workflow's final generation. Each `result.json` records the corresponding input, instance ID, and final output.
