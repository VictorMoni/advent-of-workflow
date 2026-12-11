# Challenge 06 — Vacuum Tube Failure

`test-tube-bank` fans out six `test-tube` activities and waits for all results. Each attempt persists its count in the Dapr `statestore` under a key containing the workflow instance ID and tube ID. The SDK retry policy is declared on each activity call, with three maximum attempts, a one-second first interval, 2× backoff, and a five-second maximum interval. `order-replacement` runs once without a retry policy; the workflow catches its permanent `supplier closed` failure.

For the supplied input, the expected report is `totalAttempts: 11`, `wornCount: 3`, `wornTubes: ["T1", "T3", "T5"]`, and a failed replacement order with reason `supplier closed`.

From `challenge-06`, run locally with Dapr 1.19+ and the shared repository `.venv`:

```powershell
dapr run --app-id advent-challenge-06 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py
```

Keep the command running for the Dev Dashboard. Open the parent `test-tube-bank` instance under Workflows at `http://localhost:9090` and capture its Event History, including the parallel tube activities and completed status. Save the screenshot to `evidence/local`. The app writes `evidence/local/result.json`.

For the bonus, use the existing `advent-of-workflow` Diagrid project. Its managed KV store is named `kvstore`; create a Dapr state component named `statestore` for this app before the first run. This maps the same state API name used by the local Redis store to Diagrid's managed KV store:

```powershell
diagrid component create statestore --project advent-of-workflow --type state.diagrid --metadata state=kvstore --scopes advent-challenge-06 --wait --ignore-if-exists
```

Then run the app:

```powershell
$env:CHALLENGE06_EVIDENCE_DIR = "evidence/diagrid"
diagrid dev run --project advent-of-workflow --id advent-challenge-06 -- ..\.venv\Scripts\python.exe app.py
```

After completion, capture the workflow graph under Monitoring > Workflows in the Diagrid console. Save it to `evidence/diagrid`. Stop either command with Ctrl+C when finished.
