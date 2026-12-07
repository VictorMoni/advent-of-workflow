# Challenge 02 — Assembly Bay Seven

`build_crate` validates the toy codes, schedules six `manufacture` activities together, and waits for all of them with `when_all`. It excludes defective toys from the built count and weight.

For crate `CR-7`, the expected result is six toys processed, five built, `YOYO` marked defective, and `totalWeightGrams: 5000`.

From `challenge-02`, run with the shared Python environment in the repository root and Dapr 1.19+:

```powershell
dapr run --app-id challenge-02 --resources-path "$env:USERPROFILE\.dapr\components" -- ..\.venv\Scripts\python.exe app.py
```

The app prints the instance ID and output, then stays open for the Dapr Dev Dashboard. Stop it with Ctrl+C after inspecting the run.

`evidence/local/result.json` records the input, instance ID, and output. `evidence/local/Event History.png` shows the six scheduled activities; `Event History.json` is a saved history export. `evidence/diagrid/Diagrid Workflow.png` shows the optional Diagrid run.
