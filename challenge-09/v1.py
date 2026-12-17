"""Frozen v1 workflow: keep this registered while old instances finish."""
import dapr.ext.workflow as wf

LEGS = {"north": 4, "east": 3, "south": 5, "west": 2}


def register(runtime):
    @runtime.activity(name="plan-region")
    def plan_region(ctx, region):
        return {"region": region, "legs": LEGS[region]}

    @runtime.workflow(name="route-plan-v1")
    def route_plan_v1(ctx, route):
        yield ctx.wait_for_external_event("dispatch")
        planned = []
        for region in route["regions"]:
            planned.append((yield ctx.call_activity(plan_region, input=region)))
        return {"routeId": route["routeId"], "version": "v1",
                "regions": planned, "totalLegs": sum(item["legs"] for item in planned)}

    return plan_region, route_plan_v1
