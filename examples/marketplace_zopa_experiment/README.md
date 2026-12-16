# Marketplace ZOPA Experiment

* **Choice:** I copied the `marketplace` scenario and lowered `buyer-1`'s maximum price (`cap_cents`) from `1900` to `1750`.
* **Hypothesis:** Lowering the buyer's budget cap would break the Zone of Possible Agreement (ZOPA) and stop a deal from completing.
* **Evidence:** The baseline run (`sim-35809062de06`) **PASSED**. My modified run (`sim-58227bc445f7`) **FAILED** at `logical_time: 1.7`, breaking first at `discovery` with `negotiation` inconclusive.
* **Investigation:** Checking the YAML showed `seller-a`'s minimum price (`floor_cents: 1800`) was now above `buyer-1`'s `1750` cap, while `seller-b` (`floor_cents: 1700`) left too narrow a margin to complete the two-round exchange.
* **Use of AI:** I used Google Gemini to double-check CLI commands and trace logs while designing and running the ZOPA experiment myself.
