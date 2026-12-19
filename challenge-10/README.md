# Challenge 10 — Power Rationing on Deck Four

The `assemble-batch` parent starts one `assemble-crate` child per crate. Each child schedules all four `assemble` activities before waiting for them together. The SDK retry policy retries transient failures; each crate's `ROBOT` fails once. Attempt counters live in the Dapr state store and use the child's instance ID. [`config.yaml`](config.yaml) caps `assemble` at three concurrent executions across the application.

Expected output: C1 = 4 items / 4050 g; C2 = 4 items / 2350 g; C3 = 4 items / 4200 g; total = **12 items / 10600 g**.

Verified Dapr OSS instance: `73edb400-485d-42d3-9de9-98e10833303e`. Its [Event History screenshot](evidence/local/event-history.png) shows the three child workflows and completion. The two `ROBOT` first attempts failed, then succeeded under the retry policy. The completed output is in [`evidence/local/result.json`](evidence/local/result.json).

Verified Diagrid instance: [`challenge10-bonus-20261219`](https://catalyst.diagrid.io/workflows/advent-challenge-10/challenge10-bonus-20261219?project=advent-of-workflow). Its [workflow graph screenshot](evidence/diagrid/diagrid-workflow-graph.png) shows the three `assemble-crate` children. The completed output is in [`evidence/diagrid/result.json`](evidence/diagrid/result.json). The Diagrid app loads the `advent-challenge-10` Configuration with the same three-at-once limit.

## Dapr OSS run

Use Dapr 1.19+, initialized with the default `statestore`. In one terminal at the repository root:

```powershell
dapr run --app-id advent-challenge-10 --dapr-grpc-port 50010 --config ./challenge-10/config.yaml -- ./.venv/Scripts/python.exe ./challenge-10/app.py serve
```

In another terminal, set the sidecar gRPC port and start a fresh instance:

```powershell
$env:DAPR_GRPC_PORT = '50010'
./.venv/Scripts/python.exe ./challenge-10/app.py start
./.venv/Scripts/python.exe ./challenge-10/app.py status <instance-id>
```

For the required screenshot, open the [Dapr Dev Dashboard](http://localhost:9090), select `advent-challenge-10`, then the parent `assemble-batch` instance or any `assemble-crate` child, and capture Event History. Paste the completed output into the submission issue.

## Diagrid bonus

Use the same code with `STATESTORE=kvstore`, the project's managed KV component. Configure the Diagrid app's Dapr Configuration with the same `activityConcurrencyLimits` entry in [`config.yaml`](config.yaml), then run `app.py serve` via `diagrid dev run` and start a fresh instance. In [Diagrid Monitoring → Workflows](https://catalyst.diagrid.io/workflows), select the `advent-challenge-10` parent instance and capture its workflow graph showing the three child workflows.
