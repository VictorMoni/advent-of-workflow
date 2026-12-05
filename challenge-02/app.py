import json
import threading

import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()

CATALOGUE = {
    "TRAIN": (1200, False),
    "DOLL": (450, False),
    "KITE": (300, False),
    "ROBOT": (2100, False),
    "DRUM": (950, False),
    "BLOCKS": (600, False),
    "PUZZLE": (350, False),
    "YOYO": (80, True),
}


@runtime.activity(name="manufacture")
def manufacture(ctx, toy):
    # O workflow valida os códigos antes de agendar as atividades.
    weight, defective = CATALOGUE[toy]
    return {"toy": toy, "weightGrams": weight, "defective": defective}


@runtime.workflow(name="build_crate")
def build_crate(ctx: wf.DaprWorkflowContext, crate):
    unknown = [toy for toy in crate["toys"] if toy not in CATALOGUE]
    if unknown:
        raise ValueError(f"Brinquedos fora do catálogo: {unknown}")

    # Fan-out: agenda todos antes do primeiro yield.
    tasks = [
        ctx.call_activity(manufacture, input=toy)
        for toy in crate["toys"]
    ]
    # Fan-in: aguarda o conjunto; os resultados mantêm a ordem da entrada.
    results = yield wf.when_all(tasks)

    built = [result for result in results if not result["defective"]]
    return {
        "crateId": crate["crateId"],
        "totalToys": len(results),
        "builtToys": len(built),
        "defectiveToys": [
            result["toy"] for result in results if result["defective"]
        ],
        "totalWeightGrams": sum(result["weightGrams"] for result in built),
    }


def main():
    crate = {
        "crateId": "CR-7",
        "toys": ["TRAIN", "DOLL", "KITE", "ROBOT", "YOYO", "DRUM"],
    }
    runtime.start()
    try:
        client = wf.DaprWorkflowClient()
        instance_id = client.schedule_new_workflow(
            workflow=build_crate, input=crate
        )
        print(f"\nWorkflow ID: {instance_id}", flush=True)
        state = client.wait_for_workflow_completion(
            instance_id, timeout_in_seconds=60
        )
        print(f"Status: {state.runtime_status}", flush=True)
        output = state.serialized_output
        if output:
            output = json.dumps(json.loads(output), indent=2, ensure_ascii=False)
        print(f"Resultado:\n{output}", flush=True)
        print(
            "\nAbra Workflows no dashboard e selecione esse ID."
            "\nCapture o Event History com as seis atividades agendadas."
            "\nMantenha este terminal aberto. Use Ctrl+C quando terminar.",
            flush=True,
        )
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nEncerrando aplicação...")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
