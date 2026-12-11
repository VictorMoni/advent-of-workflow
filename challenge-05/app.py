import argparse
import json
import os
import threading
from pathlib import Path

import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()
INPUT = {
    "planId": "PLAN-24",
    "districts": [
        {"district": "north-ridge", "households": 120},
        {"district": "glacier-bay", "households": 75},
        {"district": "aurora-flats", "households": 210},
    ],
}


@runtime.activity(name="load-roster")
def load_roster(ctx, district):
    return {"district": district["district"], "households": district["households"]}


@runtime.activity(name="allocate-capacity")
def allocate_capacity(ctx, roster):
    return {**roster, "sleighLoads": (roster["households"] + 49) // 50}


@runtime.activity(name="seal-manifest")
def seal_manifest(ctx, capacity):
    return {**capacity, "manifestId": f"MAN-{capacity['district']}"}


@runtime.workflow(name="plan-district")
def plan_district(ctx: wf.DaprWorkflowContext, district):
    roster = yield ctx.call_activity(load_roster, input=district)
    capacity = yield ctx.call_activity(allocate_capacity, input=roster)
    return (yield ctx.call_activity(seal_manifest, input=capacity))


@runtime.workflow(name="plan-station")
def plan_station(ctx: wf.DaprWorkflowContext, plan):
    children = [
        ctx.call_child_workflow(plan_district, input=district)
        for district in plan["districts"]
    ]
    districts = yield wf.when_all(children)
    return {
        "planId": plan["planId"],
        "districts": districts,
        "totalHouseholds": sum(d["households"] for d in districts),
        "totalSleighLoads": sum(d["sleighLoads"] for d in districts),
    }


def run_demo(evidence_dir):
    client = wf.DaprWorkflowClient()
    instance_id = client.schedule_new_workflow(workflow=plan_station, input=INPUT)
    print(f"Instance ID: {instance_id}", flush=True)
    state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=120)
    if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
        raise RuntimeError(f"Workflow did not complete: {state}")
    output = json.loads(state.serialized_output)
    expected_districts = [
        {"district": "north-ridge", "households": 120, "sleighLoads": 3,
         "manifestId": "MAN-north-ridge"},
        {"district": "glacier-bay", "households": 75, "sleighLoads": 2,
         "manifestId": "MAN-glacier-bay"},
        {"district": "aurora-flats", "households": 210, "sleighLoads": 5,
         "manifestId": "MAN-aurora-flats"},
    ]
    expected = {"planId": "PLAN-24", "districts": expected_districts,
                "totalHouseholds": 405, "totalSleighLoads": 10}
    if output != expected:
        raise AssertionError(f"Unexpected output: {output}")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "result.json").write_text(
        json.dumps({"input": INPUT, "instanceId": instance_id, "output": output}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(output, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Challenge 05: The District Relay")
    parser.add_argument("--evidence-dir", type=Path,
                        default=Path(os.environ.get("CHALLENGE05_EVIDENCE_DIR", "evidence/local")))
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
