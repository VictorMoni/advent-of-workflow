"""Deck Four batch assembly workflow."""
import json
import os
import sys
import time
import uuid
from datetime import timedelta

import dapr.ext.workflow as wf
from dapr.clients import DaprClient


APP_ID = "advent-challenge-10"
STORE = os.getenv("STATESTORE", "statestore")
WEIGHTS = {"TRAIN": 1200, "DOLL": 450, "KITE": 300, "ROBOT": 2100,
           "DRUM": 950, "BLOCKS": 600, "PUZZLE": 350}
BATCH = {"batchId": "BATCH-19", "crates": [
    {"crateId": "C1", "toys": ["TRAIN", "DOLL", "KITE", "ROBOT"]},
    {"crateId": "C2", "toys": ["DRUM", "BLOCKS", "PUZZLE", "DOLL"]},
    {"crateId": "C3", "toys": ["ROBOT", "TRAIN", "BLOCKS", "KITE"]},
]}
RETRY = wf.RetryPolicy(max_number_of_attempts=3,
                       first_retry_interval=timedelta(seconds=1),
                       backoff_coefficient=1.0)
runtime = wf.WorkflowRuntime()


@runtime.activity(name="assemble")
def assemble(ctx, item):
    toy = item["toy"]
    key = f"assembly-{item['crateInstanceId']}-{toy}"
    with DaprClient() as dapr:
        saved = dapr.get_state(STORE, key).data
        attempt = int(json.loads(saved)) + 1 if saved else 1
        dapr.save_state(STORE, key, json.dumps(attempt))
    if toy == "ROBOT" and attempt == 1:
        raise RuntimeError(f"Transient assembly fault for {toy}")
    return {"toy": toy, "weightGrams": WEIGHTS[toy]}


@runtime.workflow(name="assemble-crate")
def assemble_crate(ctx, crate):
    tasks = [ctx.call_activity(assemble,
                               input={"toy": toy, "crateInstanceId": ctx.instance_id},
                               retry_policy=RETRY)
             for toy in crate["toys"]]
    items = yield wf.when_all(tasks)
    return {"crateId": crate["crateId"], "itemCount": len(items),
            "totalWeightGrams": sum(item["weightGrams"] for item in items)}


@runtime.workflow(name="assemble-batch")
def assemble_batch(ctx, batch):
    tasks = [ctx.call_child_workflow(assemble_crate, input=crate)
             for crate in batch["crates"]]
    crates = yield wf.when_all(tasks)
    return {"batchId": batch["batchId"], "crates": crates,
            "totalItems": sum(crate["itemCount"] for crate in crates),
            "totalWeightGrams": sum(crate["totalWeightGrams"] for crate in crates)}


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if command == "serve":
        runtime.start()
        print(f"Serving {APP_ID}; state store {STORE}", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            runtime.shutdown()
    elif command == "start":
        instance_id = sys.argv[2] if len(sys.argv) > 2 else str(uuid.uuid4())
        client = wf.DaprWorkflowClient()
        try:
            client.schedule_new_workflow(assemble_batch, input=BATCH,
                                         instance_id=instance_id)
        finally:
            client.close()
        print(json.dumps({"instanceId": instance_id}), flush=True)
    elif command == "status":
        client = wf.DaprWorkflowClient()
        try:
            state = client.get_workflow_state(sys.argv[2])
        finally:
            client.close()
        print(json.dumps({"instanceId": sys.argv[2],
                          "status": state.runtime_status.name if state else "NOT_FOUND",
                          "output": json.loads(state.serialized_output)
                          if state and state.serialized_output else None}), flush=True)
    else:
        raise SystemExit("Usage: app.py [serve|start [instance-id]|status instance-id]")


if __name__ == "__main__":
    main()
