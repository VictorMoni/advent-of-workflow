"""Run with MODE=v1 for the old release, then MODE=v2 for the upgrade."""
import json
import os
import sys
import time
import uuid
from datetime import timedelta

import dapr.ext.workflow as wf
from dapr.clients import DaprClient
from v1 import register

runtime = wf.WorkflowRuntime()
plan_region, route_plan_v1 = register(runtime)
ROUTE = {"routeId": "R-9", "regions": ["north", "east"]}
RETRY = wf.RetryPolicy(max_number_of_attempts=3,
                       first_retry_interval=timedelta(seconds=1),
                       backoff_coefficient=1.0)

if os.getenv("MODE", "v2") == "v2":
    @runtime.activity(name="check-airspace")
    def check_airspace(ctx, instance_id):
        store = os.getenv("STATESTORE", "statestore")
        key = f"airspace-{instance_id}"
        with DaprClient() as dapr:
            saved = dapr.get_state(store, key).data
            attempt = int(json.loads(saved)) + 1 if saved else 1
            dapr.save_state(store, key, json.dumps(attempt))
        if attempt == 1:
            raise RuntimeError("airspace check transient failure")
        return "clear"

    @runtime.workflow(name="route-region-v2")
    def route_region_v2(ctx, region):
        return (yield ctx.call_activity(plan_region, input=region))

    @runtime.workflow(name="route-plan-v2")
    def route_plan_v2(ctx, route):
        yield ctx.wait_for_external_event("dispatch")
        planned = []
        for region in route["regions"]:
            planned.append((yield ctx.call_child_workflow(route_region_v2, input=region)))
        clearance = yield ctx.call_activity(check_airspace, input=ctx.instance_id,
                                            retry_policy=RETRY)
        return {"routeId": route["routeId"], "version": "v2",
                "regions": planned, "airspace": clearance,
                "totalLegs": sum(item["legs"] for item in planned)}


def main():
    runtime.start()
    client = wf.DaprWorkflowClient()
    command = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if command == "start":
        version = sys.argv[2] if len(sys.argv) > 2 else os.getenv("MODE", "v2")
        instance_id = str(uuid.uuid4())
        client.schedule_new_workflow(f"route-plan-{version}", input=ROUTE,
                                     instance_id=instance_id)
        print(json.dumps({"instanceId": instance_id, "version": version}), flush=True)
    elif command == "dispatch":
        client.raise_workflow_event(sys.argv[2], "dispatch", data={})
        print(json.dumps({"dispatched": sys.argv[2]}), flush=True)
    elif command == "status":
        state = client.get_workflow_state(sys.argv[2])
        print(json.dumps({"instanceId": sys.argv[2],
                          "status": state.runtime_status.name if state else "NOT_FOUND",
                          "output": json.loads(state.serialized_output)
                          if state and state.serialized_output else None}), flush=True)
    else:
        print(f"Serving MODE={os.getenv('MODE', 'v2')}", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    runtime.shutdown()


if __name__ == "__main__":
    main()
