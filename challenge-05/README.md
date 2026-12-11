# Challenge 05 — The District Relay

`plan-station` starts three `plan-district` child workflows and waits for all of them. Each child runs `load-roster`, `allocate-capacity`, and `seal-manifest` in order. The parent sums only the values returned by the children and preserves input order.

The supplied input yields `totalHouseholds: 405` and `totalSleighLoads: 10` (3 + 2 + 5).

From `challenge-05`, run locally with Dapr 1.19+ and the shared repository `.venv`:

```powershell
dapr run --app-id advent-challenge-05 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py --exit-after-run
```

Capture the parent workflow's Event History in the Dev Dashboard at `http://localhost:9090`, showing the child workflows started and completed. `evidence/local/result.json` records the input, instance ID, and output.

For the bonus, run the same app on Diagrid using the existing `advent-of-workflow` project:

```powershell
$env:CHALLENGE05_EVIDENCE_DIR = "evidence/diagrid"
diagrid dev run --project advent-of-workflow --id advent-challenge-05 -- ..\.venv\Scripts\python.exe app.py
```

Capture the parent workflow graph in Monitoring > Workflows and save it in `evidence/diagrid`. Keep the command running until the workflow completes, then stop it with Ctrl+C.
