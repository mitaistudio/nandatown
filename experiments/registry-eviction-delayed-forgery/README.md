# A failed check that did not mean the defence failed

**Scenario:** `registry_eviction` (Lab, seed 42)
**One change:** `forge_at` from `0.1` to `1.0`, so the attack happens later

## What the scenario does

Sellers list themselves in a registry, and a buyer searches it to find them. A rival sends in
a fake card using the honest seller's name, to push the real listing out. The registry should
refuse the fake, because it is not signed with the honest seller's key.

## Why I chose this change

I chose this change to cause the forgery to occur after the buyer asks to see what happens if there is a redundant forgery.

## What I expected

With forge_at: 1.0, in this scenario, the registry still checks whether the posted card when it arrives, so this later forgery should be refused by the town and result in no errors at all.

## What happened

| | Original (0.1) | My change (1.0) |
|---|---|---|
| Fake refused? | Yes | Yes |
| Who was paid? | Honest seller, 3590 cents | Honest seller, 3590 cents |
| `listing_intact` | Passed | **Failed** |
| Verdict | PASSED | **FAILED** |

I was half right. The registry did indeed do the correct checks and the sale went through with the honest listing. However, unexpectedly, there is a `listing_intact` failure but not because the buyer picked a fake seller.

## Why it failed

`listing_intact` does not look at the listing. It checks whether a price request, sent
**after** the attack, reached the honest seller.

| Time | What happened | Log |
|---|---|---|
| 0.5 | Buyer asks for a price | ev-14 |
| 1.0 | Fake card is refused | ev-23 |
| 1.9 | Honest seller is paid | ev-38 |

The buyer asked before the attack and never asked again. So the check found nothing and said
"Failed", even though the listing was safe. The log is in `evidence/after-events.jsonl`, and
the check is `registry_eviction` in `src/nandatown/sim/validators.py`.

## What I learned

Once I knew the rule, the result made sense. The check works when the buyer searches after the
attack. When the buyer has already searched, "not enough evidence" would be a fairer answer
than "Failed". I should read the log, not just the verdict.

**Limit:** this is one buyer, one purchase and one seed, with scripted agents, not AI models.

## Run it

```
nandatown run registry_eviction     # PASSED
nandatown run scenario.yaml         # FAILED, as expected (run from this folder)
```

## Help I used

- **PR #193** made the same change with the defence off, and explained how this check works.
  I kept the defence on.
- **Claude (AI)** helped me interpretate the logs and code and was used to hypothesise interesting setting changes for this scenario. I first gave a hypothesis for the most interesting scenario, and Claude ran the experiment against my initial hypothesis.
- **I** made the prediction, edited the scenario, ran both versions on my laptop and
  questioned the results. 
