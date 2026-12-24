"""Print the events a Lab scenario recorded, even if the run crashes.

`nandatown run` writes no evidence bundle when the simulation raises,
so this replays the same scenario and prints the event log up to the crash.
Usage: python experiments/rubaurooj-auction-overbid/inspect_trace.py <scenario.yaml>
"""
import sys

from nandatown.sim.runner import build_engine, resolve_spec

engine = build_engine(resolve_spec(sys.argv[1]))
try:
    engine.run()
    print("run completed without an exception")
except Exception as exc:  # report the crash, then the trace that led to it
    print(f"run aborted: {type(exc).__name__}: {exc}")
print(f"events recorded before stop: {len(engine.events)}")
for e in engine.events:
    d = e.model_dump()
    if d["kind"] in {"account_opened", "bid_placed", "bid_rejected",
                     "task_awarded", "payment_rejected", "payment_settled",
                     "run_finished"}:
        print(d["event_id"], d["kind"], d["observer"], d["subject"],
              d["detail"])
