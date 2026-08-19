import json

with open("./traces/my_experiment.jsonl") as f:
    for line in f:
        event = json.loads(line)
        if event.get("agent") == "buyer-6" or event.get("from") == "buyer-6" or event.get("to") == "buyer-6":
            print(json.dumps(event, indent=2))
