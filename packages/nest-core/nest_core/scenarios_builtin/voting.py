# SPDX-License-Identifier: Apache-2.0
"""Voting/consensus scenario — agents vote on proposals and reach agreement.

A proposer broadcasts proposals, voters cast votes,
and a coordinator tallies results.

Example::

    agents = voting_factory(config, plugins)
"""

from __future__ import annotations

from typing import Any

from nest_core.scenario import ScenarioConfig
from nest_core.sim.agent import AgentContext, StateMachineAgent
from nest_core.types import AgentId


class ProposerAgent(StateMachineAgent):
    """Broadcasts proposals to all voters."""

    def __init__(self, agent_id: AgentId, num_voters: int, rounds: int = 3) -> None:
        self._id = agent_id
        self._num_voters = num_voters
        self._rounds = rounds
        self._round = 0

    async def on_start(self, ctx: AgentContext) -> None:
        self._round = 1
        for i in range(self._num_voters):
            voter = AgentId(f"voter-{i}")
            await ctx.send(voter, f"propose:{self._round}:increase-budget".encode())

    async def on_message(self, ctx: AgentContext, sender: AgentId, payload: bytes) -> None:
        msg = payload.decode("utf-8", errors="replace")

        if msg.startswith("result:"):
            self._round += 1
            if self._round <= self._rounds:
                topic = ctx.rng.choice(["increase-budget", "new-policy", "elect-leader"])
                for i in range(self._num_voters):
                    voter = AgentId(f"voter-{i}")
                    await ctx.send(voter, f"propose:{self._round}:{topic}".encode())


class VoterAgent(StateMachineAgent):
    """Votes on proposals based on random preference."""

    def __init__(self, agent_id: AgentId, coordinator: AgentId) -> None:
        self._id = agent_id
        self._coordinator = coordinator

    async def on_message(self, ctx: AgentContext, sender: AgentId, payload: bytes) -> None:
        msg = payload.decode("utf-8", errors="replace")

        if msg.startswith("propose:"):
            parts = msg.split(":")
            if len(parts) >= 3:
                round_num = parts[1]
                vote = "yes" if ctx.rng.random() > 0.3 else "no"
                await ctx.send(
                    self._coordinator,
                    f"vote:{round_num}:{vote}:{self._id}".encode(),
                )


class CoordinatorAgent(StateMachineAgent):
    """Tallies votes and announces results.

    ``quorum_fraction`` is the fraction of voters that must respond before
    a round is tallied at all (default ``1.0`` -- every voter, the original
    behavior, which never times out). This is distinct from ``threshold``,
    which decides pass/reject among the votes already received.

    When ``quorum_fraction`` is below ``1.0``, deciding the instant quorum
    is first reached silently drops any vote that arrives a moment later --
    so instead this coordinator opens a ``quorum_timeout_ticks``-long window
    on the first vote of a round, decides immediately only if literally
    everyone has voted (no need to wait), and otherwise waits out the window
    to let stragglers land before tallying whoever has voted by then. That
    window is announced via ``ctx.schedule``, which is *not* protected from
    ``failures.message_drop`` -- the simulator applies the same drop
    probability to a coordinator's self-timer as to any other message -- so
    the timer is sent ``timeout_redundancy`` times; the round only fails to
    resolve at all if every copy is independently dropped, which is unlikely
    but not impossible.
    """

    def __init__(
        self,
        agent_id: AgentId,
        proposer: AgentId,
        num_voters: int,
        threshold: float = 0.5,
        quorum_fraction: float = 1.0,
        quorum_timeout_ticks: float = 5.0,
        timeout_redundancy: int = 3,
    ) -> None:
        self._id = agent_id
        self._proposer = proposer
        self._num_voters = num_voters
        self._threshold = threshold
        self._quorum_fraction = quorum_fraction
        self._quorum_timeout_ticks = quorum_timeout_ticks
        self._timeout_redundancy = timeout_redundancy
        self._votes: dict[str, list[str]] = {}
        self._decided: set[str] = set()

    async def on_message(self, ctx: AgentContext, sender: AgentId, payload: bytes) -> None:
        msg = payload.decode("utf-8", errors="replace")

        if msg.startswith("vote:"):
            parts = msg.split(":")
            if len(parts) < 4:
                return
            round_num = parts[1]
            vote = parts[2]

            first_vote_this_round = round_num not in self._votes
            self._votes.setdefault(round_num, []).append(vote)

            if first_vote_this_round and self._quorum_fraction < 1.0:
                for _ in range(self._timeout_redundancy):
                    await ctx.schedule(self._quorum_timeout_ticks, f"timeout:{round_num}".encode())

            if round_num not in self._decided and len(self._votes[round_num]) >= self._num_voters:
                # Everyone has voted -- nothing left to wait for.
                await self._announce(ctx, round_num)

        elif msg.startswith("timeout:"):
            round_num = msg.split(":", 1)[1]
            if round_num in self._decided or round_num not in self._votes:
                return

            # timeout_redundancy copies were scheduled purely so that at
            # least one survives message_drop -- any single arrival is
            # sufficient to act on. Waiting for every copy to arrive would
            # defeat the purpose of sending redundant copies in the first
            # place (and can itself stall forever if enough copies are lost).
            quorum_size = self._num_voters * self._quorum_fraction
            quorum_met = len(self._votes[round_num]) >= quorum_size
            await self._announce(ctx, round_num, forced=not quorum_met)

    async def _announce(self, ctx: AgentContext, round_num: str, forced: bool = False) -> None:
        self._decided.add(round_num)
        votes = self._votes[round_num]
        yes_count = sum(1 for v in votes if v == "yes")
        total = len(votes)

        if forced:
            result = "no_quorum"
        else:
            result = "passed" if yes_count / total >= self._threshold else "rejected"

        await ctx.send(
            self._proposer,
            f"result:{round_num}:{result}:{yes_count}/{total}".encode(),
        )


def voting_factory(
    config: ScenarioConfig,
    plugins: dict[str, Any],
) -> dict[AgentId, StateMachineAgent]:
    """Create proposer, voter, and coordinator agents.

    Example::

        agents = voting_factory(config, plugins)
    """
    task_config = config.task.config
    rounds = task_config.get("rounds", 3)
    threshold = task_config.get("threshold", 0.5)
    quorum_fraction = task_config.get("quorum_fraction", 1.0)
    quorum_timeout_ticks = task_config.get("quorum_timeout_ticks", 5.0)
    timeout_redundancy = task_config.get("timeout_redundancy", 3)

    agents: dict[AgentId, StateMachineAgent] = {}

    if config.agents.roles:
        voter_count = 0
        for role in config.agents.roles:
            if role.name == "voter":
                voter_count = role.count
        if voter_count == 0:
            voter_count = max(1, config.agents.count - 2)
    else:
        voter_count = max(1, config.agents.count - 2)

    proposer_id = AgentId("proposer-0")
    coordinator_id = AgentId("coordinator-0")

    agents[proposer_id] = ProposerAgent(proposer_id, num_voters=voter_count, rounds=rounds)
    agents[coordinator_id] = CoordinatorAgent(
        coordinator_id,
        proposer=proposer_id,
        num_voters=voter_count,
        threshold=threshold,
        quorum_fraction=quorum_fraction,
        quorum_timeout_ticks=quorum_timeout_ticks,
        timeout_redundancy=timeout_redundancy,
    )

    for i in range(voter_count):
        aid = AgentId(f"voter-{i}")
        agents[aid] = VoterAgent(aid, coordinator=coordinator_id)

    return agents
