# Challenge 09 — Firmware Upgrade, Engines Running

The input is `R-9` with `north` (4 legs) and `east` (3 legs). Both outputs must report `totalLegs: 7`.

Run the app under Dapr with app ID `advent-challenge-09` and Dapr 1.19+. First set `MODE=v1`, start `app.py serve`, and run `app.py start v1` from a second Dapr-enabled process. Keep the v1 instance waiting. Stop the server, set `MODE=v2`, and restart it. The v1 registration remains in the unchanged `v1.py`; v2 is registered alongside it. Start a new instance with `app.py start v2`, then use `app.py dispatch <id>` for each ID. Use `app.py status <id>` to capture both outputs. Both processes need `DAPR_GRPC_PORT` set to the sidecar's gRPC port.

For each instance, open the Dapr Dev Dashboard at http://localhost:9090 and capture its Event History. The v1 history must show `route-plan-v1` and `plan-region`; v2 must show `route-plan-v2`, `route-region-v2`, and `check-airspace`. The v2 airspace attempt counter lives in the Dapr `statestore` and its retry policy is declared in the SDK.

Verified local instances: v1 `a9e84c9d-cbb1-4eb5-9125-ad7487137c00` was waiting before the app restarted with v2; its `dispatch` was sent after the restart. V2 is `f2d43b05-779e-410a-9f80-6e92eaa55d4d`. Both completed with `totalLegs: 7`; outputs are in `evidence/local`.

The optional Diagrid run uses `STATESTORE=kvstore`, the managed KV component. The completed v2 instance is `challenge09-bonus-20261217b`; its [workflow graph](https://catalyst.diagrid.io/workflows/advent-challenge-09/challenge09-bonus-20261217b?project=advent-of-workflow) shows the child workflows and airspace check.
