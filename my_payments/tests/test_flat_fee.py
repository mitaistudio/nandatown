import pytest
from nest_sdk import AgentId, Money, PaymentRef, PaymentStatus, ServiceRef
from my_payments.plugin import FlatFeePayments

@pytest.mark.asyncio
async def test_quote_uses_configured_fee() -> None:
    p = FlatFeePayments(AgentId("a"), fee=42)
    quote = await p.quote(ServiceRef("svc"))
    assert quote.price.amount == 42

@pytest.mark.asyncio
async def test_pay_then_verify() -> None:
    p = FlatFeePayments(AgentId("alice"))
    ref = PaymentRef("r1")
    await p.pay(AgentId("bob"), Money(amount=10), ref)
    assert await p.verify_payment(ref) == PaymentStatus.CONFIRMED
