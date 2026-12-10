# SPDX-License-Identifier: Apache-2.0
"""Flat-fee payments plugin — charges a constant per-service fee."""

from __future__ import annotations

from nest_sdk import (
    AgentId,
    Money,
    PaymentRef,
    PaymentStatus,
    Quote,
    Receipt,
    ServiceRef,
)


class FlatFeePayments:
    """Charges a constant fee for any service. In-memory ledger."""

    def __init__(self, agent_id: AgentId, fee: int = 10, initial_balance: int = 1000, **kwargs) -> None:
        self._me = agent_id
        self._fee = fee
        self._balances: dict[AgentId, int] = {}
        self._balances.setdefault(agent_id, initial_balance)
        self._receipts: dict[PaymentRef, Receipt] = {}

    def balance(self, agent: AgentId) -> int:
        return self._balances.get(agent, 0)

    async def quote(self, service: ServiceRef) -> Quote:
        return Quote(service=service, price=Money(amount=self._fee))

    async def pay(self, to: AgentId, amount: Money, ref: PaymentRef) -> Receipt:
        payer_balance = self._balances.get(self._me, 0)
        if payer_balance < amount.amount:
            raise ValueError(f"Insufficient balance: {payer_balance} < {amount.amount}")
        self._balances[self._me] = payer_balance - amount.amount
        self._balances[to] = self._balances.get(to, 0) + amount.amount
        receipt = Receipt(ref=ref, payer=self._me, payee=to, amount=amount)
        self._receipts[ref] = receipt
        return receipt

    async def verify_payment(self, ref: PaymentRef) -> PaymentStatus:
        return PaymentStatus.CONFIRMED if ref in self._receipts else PaymentStatus.FAILED

    async def refund(self, ref: PaymentRef) -> None:
        receipt = self._receipts.get(ref)
        if receipt is None:
            raise ValueError(f"Payment not found: {ref}")
        payee_balance = self._balances.get(receipt.payee, 0)
        self._balances[receipt.payee] = payee_balance - receipt.amount.amount
        self._balances[receipt.payer] = self._balances.get(receipt.payer, 0) + receipt.amount.amount
        del self._receipts[ref]
