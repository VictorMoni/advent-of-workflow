import argparse
import json
import os
import threading
from datetime import timedelta
from pathlib import Path

import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()
BOOKING = {
    "bookingId": "BK-12",
    "toy": "TRAIN",
    "quantity": 40,
    "wrappingLine": "WL-2",
    "sleighBay": "BAY-4",
    "pilot": "Rudolph",
    "pilotAvailable": False,
}
RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


@runtime.activity(name="reserve-stock")
def reserve_stock(ctx, booking):
    return {"toy": booking["toy"], "quantity": booking["quantity"]}


@runtime.activity(name="reserve-wrapping-line")
def reserve_wrapping_line(ctx, booking):
    return {"wrappingLine": booking["wrappingLine"]}


@runtime.activity(name="reserve-sleigh-bay")
def reserve_sleigh_bay(ctx, booking):
    return {"sleighBay": booking["sleighBay"]}


@runtime.activity(name="assign-pilot")
def assign_pilot(ctx, booking):
    if not booking["pilotAvailable"]:
        raise RuntimeError(f"pilot {booking['pilot']} unavailable")
    return {"pilot": booking["pilot"]}


@runtime.activity(name="release-stock")
def release_stock(ctx, reservation):
    return {"released": "reserve-stock", "reservation": reservation}


@runtime.activity(name="release-wrapping-line")
def release_wrapping_line(ctx, reservation):
    return {"released": "reserve-wrapping-line", "reservation": reservation}


@runtime.activity(name="release-sleigh-bay")
def release_sleigh_bay(ctx, reservation):
    return {"released": "reserve-sleigh-bay", "reservation": reservation}


@runtime.workflow(name="book-sleigh-run")
def book_sleigh_run(ctx: wf.DaprWorkflowContext, booking):
    completed = []
    reservations = (
        ("reserve-stock", reserve_stock, release_stock),
        ("reserve-wrapping-line", reserve_wrapping_line, release_wrapping_line),
        ("reserve-sleigh-bay", reserve_sleigh_bay, release_sleigh_bay),
        ("assign-pilot", assign_pilot, None),
    )
    for name, reserve, release in reservations:
        try:
            result = yield ctx.call_activity(reserve, input=booking, retry_policy=RETRY)
        except wf.TaskFailedError as error:
            compensated = []
            for previous_name, previous_result, previous_release in reversed(completed):
                yield ctx.call_activity(previous_release, input=previous_result)
                compensated.append(previous_release.__name__.replace("_", "-"))
            return {
                "bookingId": booking["bookingId"],
                "status": "compensated",
                "failedStep": name,
                "reason": error.details.message,
                "completedSteps": [step for step, _, _ in completed],
                "compensations": compensated,
                "compensationsRun": len(compensated),
            }
        completed.append((name, result, release))
    return {
        "bookingId": booking["bookingId"],
        "status": "booked",
        "completedSteps": [step for step, _, _ in completed],
        "compensations": [],
        "compensationsRun": 0,
    }


def run_demo(evidence_dir):
    client = wf.DaprWorkflowClient()
    instance_id = client.schedule_new_workflow(workflow=book_sleigh_run, input=BOOKING)
    print(f"Instance ID: {instance_id}", flush=True)
    state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=180)
    if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
        raise RuntimeError(f"Workflow did not complete: {state}")
    output = json.loads(state.serialized_output)
    assert output["status"] == "compensated", output
    assert output["failedStep"] == "assign-pilot", output
    assert output["completedSteps"] == [
        "reserve-stock", "reserve-wrapping-line", "reserve-sleigh-bay"
    ], output
    assert output["compensations"] == [
        "release-sleigh-bay", "release-wrapping-line", "release-stock"
    ], output
    assert output["compensationsRun"] == 3, output
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "result.json").write_text(
        json.dumps({"input": BOOKING, "instanceId": instance_id, "output": output}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(output, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Challenge 07: Sleigh Bay Rollback")
    parser.add_argument(
        "--evidence-dir", type=Path,
        default=Path(os.environ.get("CHALLENGE07_EVIDENCE_DIR", "evidence/local")),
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
