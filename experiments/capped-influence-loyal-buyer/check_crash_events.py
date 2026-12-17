"""Follow-up check for the rounds: 3 crash.

Question: when buyer-1 runs out of money on its third purchase, did the town
record the refusal before crashing, and what evidence existed at that moment?

This script builds the same engine `nandatown run` builds (runner.resolve_spec
and runner.build_engine), runs it, catches the PaymentError that `nandatown run`
lets escape, and prints what was held in memory. It does not modify Town and
writes no bundle.

Run from the repository root:
    .venv/Scripts/python experiments/capped-influence-loyal-buyer/check_crash_events.py
"""

import os

from nandatown.layers.payments import PaymentError
from nandatown.sim.runner import build_engine, resolve_spec

HERE = os.path.dirname(os.path.abspath(__file__))
spec = resolve_spec(os.path.join(HERE, "followup_rounds3.yaml"))
engine = build_engine(spec)

try:
    engine.run()
    print("run finished without an exception")
except PaymentError as exc:
    print(f"PaymentError caught: {exc}")
    print(f"logical time at crash: {engine.now:.1f}")

events = engine.events
print(f"events held in memory: {len(events)}")
print(f"run_finished recorded: {any(e.kind == 'run_finished' for e in events)}")
print()
print("payments, reputation moves and the refusal, as recorded in memory:")
for e in events:
    if e.kind in ("payment_settled", "payment_rejected", "reputation_updated"):
        d = e.detail
        keep = {k: d[k] for k in ("from", "to", "cents", "reason", "outcome",
                                  "delta", "score") if k in d}
        print(f"  {e.event_id:>6} t={e.at:.1f} {e.observer:<9} {e.kind:<18} {keep}")

ledger = engine.layers["payments"]
print()
print("balances at crash:", dict(ledger.balances))
