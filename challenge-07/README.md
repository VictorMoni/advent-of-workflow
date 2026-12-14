# Challenge 07 — Sleigh Bay Rollback

`book-sleigh-run` reserves stock, a wrapping line, a sleigh bay, and a pilot in sequence. Each reservation has an SDK retry policy with three attempts. The unavailable pilot exhausts its retries, then the workflow releases only the three completed reservations in reverse order and completes with `status: compensated` and `compensationsRun: 3`.

From `challenge-07`, run locally with Dapr 1.19+ and the shared repository `.venv`:

```powershell
dapr run --app-id advent-challenge-07 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py
```

Keep the command running for the Dev Dashboard. Open the `book-sleigh-run` instance under Workflows at `http://localhost:9090` and capture its Event History, including the three release activities. Save screenshots to `evidence/local`. The app writes `evidence/local/result.json`.

For the optional Diagrid run, use the existing `advent-of-workflow` project:

```powershell
$env:CHALLENGE07_EVIDENCE_DIR = "evidence/diagrid"
diagrid dev run --project advent-of-workflow --id advent-challenge-07 -- ..\.venv\Scripts\python.exe app.py
```

Capture the workflow graph under Monitoring > Workflows in the Diagrid console and save it to `evidence/diagrid`. Stop either command with Ctrl+C when finished.
