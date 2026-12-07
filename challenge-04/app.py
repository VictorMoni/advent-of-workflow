import argparse
import json
import os
import threading
from datetime import timedelta
from pathlib import Path

import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()
INPUT = {"reindeer": "Comet", "cycle": 1, "cycleBudget": 6, "alerts": []}
TELEMETRY = {
    1: {"heartRate": 62, "harnessTension": 310, "flightReady": False},
    2: {"heartRate": 91, "harnessTension": 320, "flightReady": False},
    3: {"heartRate": 70, "harnessTension": 455, "flightReady": False},
    4: {"heartRate": 66, "harnessTension": 300, "flightReady": True},
}
INTERVAL = timedelta(seconds=3)


@runtime.activity(name="read-telemetry")
def read_telemetry(ctx, request):
    if request["reindeer"] != "Comet":
        raise ValueError("Only Comet's telemetry is provided")
    cycle = request["cycle"]
    return {"reindeer": "Comet", "cycle": cycle, **TELEMETRY[cycle]}


@runtime.workflow(name="monitor-reindeer")
def monitor_reindeer(ctx: wf.DaprWorkflowContext, state):
    cycle = state["cycle"]
    reading = yield ctx.call_activity(
        read_telemetry, input={"reindeer": state["reindeer"], "cycle": cycle}
    )
    alerts = list(state["alerts"])
    for metric, threshold in (("heartRate", 85), ("harnessTension", 400)):
        if reading[metric] > threshold:
            alerts.append({"cycle": cycle, "metric": metric, "value": reading[metric]})

    if reading["flightReady"]:
        status = "flight-ready"
    elif cycle == state["cycleBudget"]:
        status = "budget-exhausted"
    else:
        yield ctx.create_timer(INTERVAL)
        ctx.continue_as_new(
            {"reindeer": state["reindeer"], "cycle": cycle + 1,
             "cycleBudget": state["cycleBudget"], "alerts": alerts}
        )
        return

    return {"reindeer": state["reindeer"], "cyclesRun": cycle,
            "alerts": alerts, "alertCount": len(alerts), "status": status}


def run_demo(evidence_dir):
    client = wf.DaprWorkflowClient()
    instance_id = client.schedule_new_workflow(workflow=monitor_reindeer, input=INPUT)
    print(f"Instance ID: {instance_id}", flush=True)
    state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=120)
    if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
        raise RuntimeError(f"Workflow did not complete: {state}")
    output = json.loads(state.serialized_output)
    expected = {"reindeer": "Comet", "cyclesRun": 4, "alerts": [
        {"cycle": 2, "metric": "heartRate", "value": 91},
        {"cycle": 3, "metric": "harnessTension", "value": 455},
    ], "alertCount": 2, "status": "flight-ready"}
    if output != expected:
        raise AssertionError(f"Unexpected output: {output}")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "result.json").write_text(
        json.dumps({"input": INPUT, "instanceId": instance_id, "output": output}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(output, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Challenge 04: Reindeer Telemetry Array")
    parser.add_argument(
        "--evidence-dir", type=Path,
        default=Path(os.environ.get("CHALLENGE04_EVIDENCE_DIR", "evidence/local")),
    )
    parser.add_argument("--exit-after-run", action="store_true")
    args = parser.parse_args()
    runtime.start()
    try:
        run_demo(args.evidence_dir)
        if not args.exit_after_run:
            print("Run complete. Keep this terminal open for the dashboard. Ctrl+C to stop.", flush=True)
            threading.Event().wait()
    except KeyboardInterrupt:
        print("Stopping workflow worker.")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
