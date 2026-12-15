# Challenge 08 — Mission Control

The `launch-sequence` parent runs `launch-stage` child workflows for `fuel`, `align-gyros`, and `warm-engines`, with a durable 30-second timer between stages. It waits for `go-no-go`; `go` runs `ignite` as a child workflow and returns `launched` with `stagesCompleted: 4`.

## Run locally

Start Docker Desktop and the Dapr services, then run the app with Dapr 1.19+ under app ID `advent-challenge-08`. The HTTP API listens on `http://localhost:8080`; the Dev Dashboard is `http://localhost:9090`.

API endpoints: `POST /launches` (start), `GET /launches/{id}` (status), `POST /launches/{id}/pause`, `/resume`, `/terminate`, `/decision` with `{"decision":"go"}` or `{"decision":"no-go"}`, `/rerun` with `{"eventId":6}`, and `DELETE /launches/{id}/purge`. The start and rerun responses include an instance ID and status URL. A rerun event ID must refer to a scheduled activity, created timer, or created child workflow in a completed instance's history.

## Verified calls and evidence

The local API sequence was: start `acda2c72a49a488b978ebd62bd13c738`; get status; pause; resume; raise `go-no-go` with `go`; get completed status; rerun from child-workflow event `6` as `f929bc8a-0a29-4fed-973f-b76fb02b4c85`; get rerun completed status; capture both Event Histories; purge the original instance. The purge endpoint returned success and a later status request returned 404. Both completed runs returned `launched` with `stagesCompleted: 4`.

To exercise `terminate` without interrupting the required completed launch, a separate instance `2608c3d655b94daa8f4337b47082defc` was started and terminated through the API; its status was `TERMINATED`.

`evidence/local/result.json` records the original run; `rerun-result.json` records the rerun. The four `event-history-launch-sequence-*.png` files cover the original and rerun Event Histories. `evidence/diagrid/result.json` and `diagrid-workflow-graph.png` record the optional Diagrid run. The Diagrid instance is `7fced2bebf484afc88370c9930876152`.
