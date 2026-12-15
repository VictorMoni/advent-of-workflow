"""Mission Control: HTTP management API over a Dapr launch workflow."""
import json
import os
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import dapr.ext.workflow as wf

runtime = wf.WorkflowRuntime()
client = None
DEFAULT_MISSION = {"missionId": "XMAS-26", "stages": ["fuel", "align-gyros", "warm-engines"], "holdSeconds": 30}


@runtime.workflow(name="launch-stage")
def launch_stage(ctx, stage):
    return {"stage": stage, "status": "complete"}


@runtime.workflow(name="launch-sequence")
def launch_sequence(ctx, mission):
    completed = []
    stages = mission["stages"]
    for index, stage in enumerate(stages):
        completed.append((yield ctx.call_child_workflow(launch_stage, input=stage)))
        if index < len(stages) - 1:
            yield ctx.create_timer(timedelta(seconds=mission["holdSeconds"]))
    decision = yield ctx.wait_for_external_event("go-no-go")
    if decision["decision"] == "go":
        completed.append((yield ctx.call_child_workflow(launch_stage, input="ignite")))
        status = "launched"
    else:
        status = "scrubbed"
    return {"missionId": mission["missionId"], "status": status,
            "stages": completed, "stagesCompleted": len(completed)}


def state_json(state):
    return {"instanceId": state.instance_id, "runtimeStatus": state.runtime_status.name,
            "output": json.loads(state.serialized_output) if state.serialized_output else None}


class Handler(BaseHTTPRequestHandler):
    def respond(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        size = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(size)) if size else {}

    def route(self):
        parts = [part for part in urlparse(self.path).path.split("/") if part]
        if self.command == "POST" and parts == ["launches"]:
            mission = self.body() or DEFAULT_MISSION
            if not isinstance(mission.get("stages"), list) or not mission["stages"] or mission.get("holdSeconds", -1) < 0:
                return self.respond(400, {"error": "invalid mission"})
            instance_id = client.schedule_new_workflow(launch_sequence, input=mission)
            return self.respond(202, {"instanceId": instance_id, "statusUrl": f"/launches/{instance_id}"})
        if len(parts) < 2 or parts[0] != "launches":
            return self.respond(404, {"error": "unknown endpoint"})
        instance_id = parts[1]
        state = client.get_workflow_state(instance_id)
        if state is None:
            return self.respond(404, {"error": "instance not found"})
        if self.command == "GET" and len(parts) == 2:
            return self.respond(200, state_json(state))
        if len(parts) != 3:
            return self.respond(404, {"error": "unknown endpoint"})
        action = parts[2]
        if self.command == "POST" and action == "pause":
            client.pause_workflow(instance_id)
        elif self.command == "POST" and action == "resume":
            client.resume_workflow(instance_id)
        elif self.command == "POST" and action == "terminate":
            client.terminate_workflow(instance_id)
        elif self.command == "POST" and action == "decision":
            decision = self.body().get("decision")
            if decision not in ("go", "no-go"):
                return self.respond(400, {"error": "decision must be go or no-go"})
            client.raise_workflow_event(instance_id, "go-no-go", data={"decision": decision})
        elif self.command == "POST" and action == "rerun":
            if state.runtime_status not in (wf.WorkflowStatus.COMPLETED, wf.WorkflowStatus.FAILED, wf.WorkflowStatus.TERMINATED):
                return self.respond(409, {"error": "source instance must be finished"})
            event_id = self.body().get("eventId")
            if not isinstance(event_id, int):
                return self.respond(400, {"error": "eventId must be an integer"})
            events = client.get_workflow_history(instance_id)
            if event_id not in [event.event_id for event in events if event.is_rerunnable]:
                return self.respond(404, {"error": "rerun event not found"})
            new_id = client.rerun_workflow_from_event(instance_id, event_id)
            return self.respond(202, {"instanceId": new_id, "statusUrl": f"/launches/{new_id}"})
        elif self.command == "DELETE" and action == "purge":
            if state.runtime_status not in (wf.WorkflowStatus.COMPLETED, wf.WorkflowStatus.FAILED, wf.WorkflowStatus.TERMINATED):
                return self.respond(409, {"error": "instance must be finished"})
            client.purge_workflow(instance_id)
            return self.respond(200, {"purged": instance_id})
        else:
            return self.respond(404, {"error": "unknown endpoint"})
        return self.respond(202, {"instanceId": instance_id, "action": action})

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def do_DELETE(self):
        self.handle_request()

    def handle_request(self):
        try:
            self.route()
        except Exception as exc:
            self.respond(500, {"error": str(exc)})


if __name__ == "__main__":
    runtime.start()
    client = wf.DaprWorkflowClient()
    server = ThreadingHTTPServer(("127.0.0.1", int(os.getenv("PORT", "8080"))), Handler)
    try:
        print("Mission Control listening on http://localhost:8080", flush=True)
        server.serve_forever()
    finally:
        server.server_close()
        runtime.shutdown()
