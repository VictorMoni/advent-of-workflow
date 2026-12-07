# Challenge 01 — The Pneumatic Letter Tube

`process_letter` handles Ada's letter in three ordered Dapr Workflow activities: `extract_wishes`, `check_nice_list`, and `assign_gift`. The catalogue maps wishes to gift codes, and the nice-list score determines whether Ada receives a gift or coal.

For the input in `app.py`, the expected wishes are `BIK`, `CHM`, and `PUP`; Ada's score is `92`, so the output gift code is `GIFT-BIK-0042`.

From `challenge-01`, run with the shared Python environment in the repository root and Dapr 1.19+:

```powershell
dapr run --app-id advent-challenge-01 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py
```

The app prints the instance ID and output, then stays open for the Dapr Dev Dashboard. Stop it with Ctrl+C after inspecting the run.

`evidence/local/result.json` records the example input and output, while `evidence/local/Event History.png` shows the local workflow history. `evidence/diagrid/Diagrid Workflow.png` shows the optional Diagrid run.
