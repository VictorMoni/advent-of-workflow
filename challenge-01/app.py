import json
import threading

import dapr.ext.workflow as wf


runtime = wf.WorkflowRuntime()

CATALOGUE = [
    ("bicycle", "BIK"),
    ("chemistry set", "CHM"),
    ("kite", "KIT"),
    ("puppy", "PUP"),
]

NICE_LIST = {"Ada": 92, "Bo": 50, "Cy": 31}


@runtime.activity(name="extract_wishes")
def extract_wishes(ctx, letter):
    text = letter["text"].lower()
    wishes = [
        code
        for keyword, code in CATALOGUE
        if keyword in text
    ]

    return {
        "letterId": letter["letterId"],
        "child": letter["child"],
        "wishes": wishes,
    }


@runtime.activity(name="check_nice_list")
def check_nice_list(ctx, data):
    score = NICE_LIST[data["child"]]
    return {**data, "niceScore": score}


@runtime.activity(name="assign_gift")
def assign_gift(ctx, data):
    digits = "".join(
        char for char in data["letterId"] if char.isdigit()
    )

    if data["niceScore"] >= 70:
        if not data["wishes"]:
            raise ValueError("A carta precisa ter um desejo do catálogo.")
        gift_code = f"GIFT-{data['wishes'][0]}-{digits}"
    else:
        gift_code = f"COAL-{digits}"

    return {**data, "giftCode": gift_code}


@runtime.workflow(name="process_letter")
def process_letter(ctx: wf.DaprWorkflowContext, letter):
    wishes = yield ctx.call_activity(
        extract_wishes, input=letter
    )
    scored_wishes = yield ctx.call_activity(
        check_nice_list, input=wishes
    )
    assignment = yield ctx.call_activity(
        assign_gift, input=scored_wishes
    )
    return assignment


def main():
    letter = {
        "letterId": "L-0042",
        "child": "Ada",
        "text": (
            "Dear Santa, I would like a Bicycle, "
            "a Chemistry Set and a puppy. Love, Ada"
        ),
    }

    runtime.start()

    try:
        client = wf.DaprWorkflowClient()
        instance_id = client.schedule_new_workflow(
            workflow=process_letter,
            input=letter,
        )
        print(f"\nWorkflow ID: {instance_id}", flush=True)

        state = client.wait_for_workflow_completion(
            instance_id,
            timeout_in_seconds=60,
        )

        print(f"Status: {state.runtime_status}", flush=True)
        print(
            f"Resultado:\n{state.serialized_output}",
            flush=True,
        )

        print(
            "\nAbra Workflows no dashboard e selecione esse ID."
            "\nMantenha este terminal aberto para ver o histórico."
            "\nUse Ctrl+C quando terminar.",
            flush=True,
        )
        threading.Event().wait()

    except KeyboardInterrupt:
        print("\nEncerrando aplicação...")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
