# SPDX-License-Identifier: Apache-2.0
"""Deterministic bilateral streaming-payments scenario.

Five buyers stream payments to five sellers. A buyer only advances a stream
after receiving a service tick from its paired seller. This makes the scenario
safe under network partitions: if the seller cannot deliver a service tick,
the buyer does not debit the stream.
"""

from __future__ import annotations

import json
from typing import Any

from nest_core.scenario import ScenarioConfig
from nest_core.sim.agent import AgentContext, StateMachineAgent
from nest_core.types import AgentId, PaymentRef


def _json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


async def _audit(ctx: AgentContext, data: dict[str, Any]) -> None:
    """Emit a structured streaming audit event into the simulator trace."""
    event = {"type": "streaming_audit", "tick": int(ctx.time), **data}
    await ctx.send(ctx.agent_id, _json(event))


class BuyerAgent(StateMachineAgent):
    """Buyer that pays only for service ticks actually received."""

    def __init__(
        self,
        agent_id: AgentId,
        seller: AgentId,
        ref: PaymentRef,
        rate_per_tick: int,
        max_total: int,
        close_after: int,
    ) -> None:
        self._seller = seller
        self._ref = ref
        self._rate = rate_per_tick
        self._max_total = max_total
        self._close_after = close_after
        self._ticks_received = 0
        self._closed = False

    async def on_start(self, ctx: AgentContext) -> None:
        payments = ctx.plugins["payments"]

        await payments.open_stream(
            to=self._seller,
            rate_per_tick=self._rate,
            max_total=self._max_total,
            ref=self._ref,
        )

        await _audit(
            ctx,
            {
                "event_type": "stream_opened",
                "stream_ref": str(self._ref),
                "agent": str(ctx.agent_id),
                "to": str(self._seller),
            },
        )

        await ctx.send(
            self._seller,
            _json(
                {
                    "type": "stream_ready",
                    "stream_ref": str(self._ref),
                }
            ),
        )

    async def on_message(
        self,
        ctx: AgentContext,
        sender: AgentId,
        payload: bytes,
    ) -> None:
        try:
            data = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return

        if data.get("type") != "service_tick":
            return

        if sender != self._seller or self._closed:
            return

        payments = ctx.plugins["payments"]

        self._ticks_received += 1

        before = payments.balance(ctx.agent_id)
        still_open = await payments.tick_stream(self._ref, int(ctx.time))
        after = payments.balance(ctx.agent_id)

        debited = before - after

        if debited > 0:
            await _audit(
                ctx,
                {
                    "kind": "payment_debited",
                    "agent": str(ctx.agent_id),
                    "amount": debited,
                    "stream_ref": str(self._ref),
                },
            )
            await _audit(
                ctx,
                {
                    "kind": "payment_credited",
                    "agent": str(self._seller),
                    "amount": debited,
                    "stream_ref": str(self._ref),
                },
            )

        if not still_open or self._ticks_received >= self._close_after:
            receipt = await payments.close_stream(
                self._ref,
                current_tick=int(ctx.time),
            )
            self._closed = True

            await _audit(
                ctx,
                {
                    "event_type": "stream_closed",
                    "stream_ref": str(self._ref),
                    "agent": str(ctx.agent_id),
                    "to": str(self._seller),
                    "amount": receipt.amount.amount,
                },
            )

            await ctx.send(
                self._seller,
                _json(
                    {
                        "type": "stream_close",
                        "stream_ref": str(self._ref),
                    }
                ),
            )


class SellerAgent(StateMachineAgent):
    """Seller that emits service ticks only while its stream is active."""

    def __init__(
        self,
        agent_id: AgentId,
        buyer: AgentId,
        ref: PaymentRef,
        rounds: int,
    ) -> None:
        self._buyer = buyer
        self._ref = ref
        self._rounds = rounds
        self._sent = 0
        self._closed = False

    async def on_start(self, ctx: AgentContext) -> None:
        # The first service tick is triggered after the buyer confirms
        # that its stream has been opened.
        return

    async def on_message(
        self,
        ctx: AgentContext,
        sender: AgentId,
        payload: bytes,
    ) -> None:
        try:
            data = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return

        kind = data.get("type")

        if kind == "stream_ready" and sender == self._buyer:
            await ctx.schedule(1.0, _json({"type": "service_tick"}))
            return

        if kind == "stream_close" and sender == self._buyer:
            self._closed = True
            return

        if kind != "service_tick" or self._closed:
            return

        if self._sent >= self._rounds:
            return

        self._sent += 1

        await ctx.send(
            self._buyer,
            _json(
                {
                    "type": "service_tick",
                    "stream_ref": str(self._ref),
                    "round": self._sent,
                }
            ),
        )

        if self._sent < self._rounds:
            await ctx.schedule(1.0, _json({"type": "service_tick"}))


def streaming_payments_factory(
    config: ScenarioConfig,
    plugins: dict[str, Any],
) -> dict[AgentId, StateMachineAgent]:
    """Build five buyer/seller pairs sharing one payment ledger."""

    payments_cls = plugins["payments"]

    agents: dict[AgentId, StateMachineAgent] = {}
    overrides: dict[AgentId, dict[str, Any]] = {}

    shared_balances: dict[AgentId, int] = {}
    shared_payments: dict[PaymentRef, Any] = {}
    shared_streams: dict[PaymentRef, Any] = {}

    buyer_config = next(
        (role.config for role in config.agents.roles if role.name == "buyer"),
        {},
    )
    seller_config = next(
        (role.config for role in config.agents.roles if role.name == "seller"),
        {},
    )

    buyer_initial = int(buyer_config.get("initial_balance", 5000))
    seller_initial = int(seller_config.get("initial_balance", 100))

    rounds = int(config.task.config.get("rounds", 100))

    for index in range(5):
        buyer = AgentId(f"buyer-{index}")
        seller = AgentId(f"seller-{index}")
        ref = PaymentRef(f"stream-{index}")

        agents[buyer] = BuyerAgent(
            buyer,
            seller=seller,
            ref=ref,
            rate_per_tick=10,
            max_total=1000,
            close_after=min(rounds, 10 + index),
        )

        agents[seller] = SellerAgent(
            seller,
            buyer=buyer,
            ref=ref,
            rounds=rounds,
        )

        shared_balances.setdefault(buyer, buyer_initial)
        shared_balances.setdefault(seller, seller_initial)

        for agent_id in (buyer, seller):
            overrides[agent_id] = {
                "payments": payments_cls(
                    agent_id,
                    initial_balance=(
                        buyer_initial if agent_id == buyer else seller_initial
                    ),
                    balances=shared_balances,
                    payments=shared_payments,
                    streams=shared_streams,
                )
            }

    plugins["_agent_plugins"] = overrides
    return agents
