# Challenge 03 — The Nice List Terminal

`review_conduct` scores Bo's deeds and handles the grey band with a race between an external `verdict` event and a 30-second durable timer. The demo starts two instances: run A receives an operator verdict of `naughty`; run B receives no event and defaults to `nice` when the timer fires.

Both runs score `50`. Run A ends with `decider: operator` and `giftBudget: 0`; run B ends with `decider: timeout` and `giftBudget: 100`.

From `challenge-03`, run with the shared Python environment in the repository root and Dapr 1.19+:

```powershell
dapr run --app-id challenge-03 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py --exit-after-run
```

The app writes `evidence/local/result.json` after both instances finish. Omit `--exit-after-run` to keep it open for the Dapr Dev Dashboard. Use `--evidence-dir` to write the result to another directory.

`evidence/local/Run A Event History.png` and `Run B Event History.png` show the two paths; their matching `Run A History.json` and `Run B History.json` files are saved history exports. `evidence/diagrid/result.json` and `Diagrid Workflow.png` record the optional Diagrid runs.
