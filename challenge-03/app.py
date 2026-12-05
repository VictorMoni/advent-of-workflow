import argparse
import json
import threading
from datetime import timedelta
from pathlib import Path

import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()
VERDICT_TIMEOUT = timedelta(seconds=30)
CHILD = {
    "childId": "C-104",
    "child": "Bo",
    "deeds": [
        {"deed": "shared sledge", "points": 20},
        {"deed": "fed reindeer", "points": 15},
        {"deed": "snowball at elf", "points": -10},
        {"deed": "tidied workshop", "points": 25},
    ],
}


@runtime.activity(name="score_conduct")
def score_conduct(ctx, child):
    return sum(deed["points"] for deed in child["deeds"])


@runtime.workflow(name="review_conduct")
def review_conduct(ctx: wf.DaprWorkflowContext, child):
    score = yield ctx.call_activity(score_conduct, input=child)
    if score < 40:
        band, verdict, decider = "naughty", "naughty", "score"
    elif score > 60:
        band, verdict, decider = "nice", "nice", "score"
    else:
        band = "grey"
        operator_event = ctx.wait_for_external_event("verdict")
        deadline = ctx.create_timer(VERDICT_TIMEOUT)
        ctx.set_custom_status("Waiting for verdict or timeout")
        winner = yield wf.when_any([operator_event, deadline])
        if winner == operator_event:
            payload = operator_event.get_result()
            verdict = payload["verdict"]
            if verdict not in ("nice", "naughty"):
                raise ValueError("verdict must be nice or naughty")
            decider = "operator"
        else:
            verdict, decider = "nice", "timeout"

    ctx.set_custom_status("Decision complete")
    return {
        "childId": child["childId"],
        "child": child["child"],
        "score": score,
        "band": band,
        "verdict": verdict,
        "decider": decider,
        "giftBudget": 100 if verdict == "nice" else 0,
    }


def run_demo(evidence_dir):
    client = wf.DaprWorkflowClient()
    instances = {
        name: client.schedule_new_workflow(workflow=review_conduct, input=CHILD)
        for name in ("A", "B")
    }
    for name, instance_id in instances.items():
        print(f"Run {name} ID: {instance_id}", flush=True)

    # The client sends the external event, outside the workflow.
    # Dapr buffers it if score_conduct has not finished yet.
    client.wait_for_workflow_start(instances["A"], timeout_in_seconds=60)
    client.raise_workflow_event(
        instances["A"], "verdict", data={"verdict": "naughty"}
    )
    # No event is sent to B: its durable timer determines the verdict.
    evidence = {"input": CHILD, "timeoutSeconds": 30, "runs": {}}
    for name, instance_id in instances.items():
        state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=90)
        if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
            raise RuntimeError(f"Run {name} did not complete successfully: {state}")
        output = json.loads(state.serialized_output)
        evidence["runs"][name] = {
            "instanceId": instance_id,
            "status": "COMPLETED",
            "output": output,
        }
        print(f"Run {name}:\n{json.dumps(output, indent=2)}", flush=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "Input and Output.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description="Challenge 03: operator event vs durable timer")
    parser.add_argument("--evidence-dir", type=Path, default=Path("evidence/local"))
    parser.add_argument("--exit-after-run", action="store_true")
    args = parser.parse_args()
    runtime.start()
    try:
        run_demo(args.evidence_dir)
        if not args.exit_after_run:
            print("Both runs completed. Keep this terminal open for the dashboard. Ctrl+C to stop.", flush=True)
            threading.Event().wait()
    except KeyboardInterrupt:
        print("Stopping workflow worker.")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
