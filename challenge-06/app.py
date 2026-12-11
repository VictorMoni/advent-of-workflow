import argparse
import json
import os
import threading
from datetime import timedelta
from pathlib import Path

from dapr.clients import DaprClient
import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()
STATE_STORE = "statestore"
INPUT = {
    "bankId": "B-3",
    "tubes": [
        {"tubeId": "T1", "failFirst": 2},
        {"tubeId": "T2", "failFirst": 0},
        {"tubeId": "T3", "failFirst": 1},
        {"tubeId": "T4", "failFirst": 0},
        {"tubeId": "T5", "failFirst": 2},
        {"tubeId": "T6", "failFirst": 0},
    ],
    "supplier": "closed",
}
TUBE_RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


class SupplierClosedError(Exception):
    """An order failure that cannot be fixed by retrying."""


@runtime.activity(name="test-tube")
def test_tube(ctx, tube):
    # The workflow instance ID isolates counts from separate runs. Dapr state
    # makes each attempt durable across worker restarts.
    key = f"{ctx.workflow_id}:tube:{tube['tubeId']}"
    with DaprClient() as client:
        saved = client.get_state(STATE_STORE, key).data
        attempts = (int(saved) if saved else 0) + 1
        client.save_state(STATE_STORE, key, str(attempts))
    if attempts <= tube["failFirst"]:
        raise RuntimeError(f"{tube['tubeId']} flickered on attempt {attempts}")
    return {"tubeId": tube["tubeId"], "attempts": attempts}


@runtime.activity(name="order-replacement")
def order_replacement(ctx, request):
    if request["supplier"] == "closed":
        raise SupplierClosedError("supplier closed")
    return {"status": "ordered", "tubes": request["wornTubes"]}


@runtime.workflow(name="test-tube-bank")
def test_tube_bank(ctx: wf.DaprWorkflowContext, bank):
    # Fan out before the first yield; the SDK/runtime owns every retry.
    tasks = [
        ctx.call_activity(test_tube, input=tube, retry_policy=TUBE_RETRY)
        for tube in bank["tubes"]
    ]
    tested = yield wf.when_all(tasks)
    worn = [item["tubeId"] for item in tested if item["attempts"] > 1]

    try:
        # The supplier error is permanent: deliberately no retry_policy.
        order = yield ctx.call_activity(
            order_replacement, input={"wornTubes": worn, "supplier": bank["supplier"]}
        )
    except wf.TaskFailedError as error:
        order = {"status": "failed", "reason": error.details.message}

    return {
        "bankId": bank["bankId"],
        "tubes": tested,
        "totalAttempts": sum(item["attempts"] for item in tested),
        "wornTubes": worn,
        "wornCount": len(worn),
        "replacementOrder": order,
    }


def run_demo(evidence_dir):
    client = wf.DaprWorkflowClient()
    # Let the SDK generate a fresh instance ID, so old state keys cannot affect
    # this run's attempt counts.
    instance_id = client.schedule_new_workflow(workflow=test_tube_bank, input=INPUT)
    print(f"Instance ID: {instance_id}", flush=True)
    state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=180)
    if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
        raise RuntimeError(f"Workflow did not complete: {state}")
    output = json.loads(state.serialized_output)
    expected = {
        "bankId": "B-3",
        "tubes": [
            {"tubeId": "T1", "attempts": 3},
            {"tubeId": "T2", "attempts": 1},
            {"tubeId": "T3", "attempts": 2},
            {"tubeId": "T4", "attempts": 1},
            {"tubeId": "T5", "attempts": 3},
            {"tubeId": "T6", "attempts": 1},
        ],
        "totalAttempts": 11,
        "wornTubes": ["T1", "T3", "T5"],
        "wornCount": 3,
        "replacementOrder": {"status": "failed", "reason": "supplier closed"},
    }
    if output != expected:
        raise AssertionError(f"Unexpected output: {output}")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "result.json").write_text(
        json.dumps({"input": INPUT, "instanceId": instance_id, "output": output}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(output, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Challenge 06: Vacuum Tube Failure")
    parser.add_argument(
        "--evidence-dir", type=Path,
        default=Path(os.environ.get("CHALLENGE06_EVIDENCE_DIR", "evidence/local")),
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
