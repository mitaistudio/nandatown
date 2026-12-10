# Byzantine Agents in the Marketplace

## Scenario

I ran the built-in `marketplace` scenario with 100 agents: 50 buyers and 50 sellers.

## Change

I changed only one experimental setting:

```yaml
failures:
  message_drop: 0.0
  byzantine_agents: 0.10
