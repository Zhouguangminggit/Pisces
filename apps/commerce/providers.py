from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.crypto import constant_time_compare


@dataclass(frozen=True)
class PaymentIntent:
    payment_number: str
    amount: Decimal
    provider: str
    action_path: str


@dataclass(frozen=True)
class VerifiedCallback:
    event_id: str
    payment_number: str
    provider_transaction_id: str
    amount: Decimal
    succeeded: bool


class PaymentProvider(Protocol):
    def create_payment(
        self, *, payment_number: str, amount: Decimal
    ) -> PaymentIntent: ...

    def verify_callback(self, payload: dict[str, str]) -> VerifiedCallback: ...

    def refund(
        self, *, transaction_id: str, amount: Decimal, idempotency_key: str
    ) -> str: ...


class MockPaymentProvider:
    def __init__(self, provider: str):
        self.provider = provider

    def create_payment(self, *, payment_number: str, amount: Decimal) -> PaymentIntent:
        return PaymentIntent(
            payment_number=payment_number,
            amount=amount,
            provider=self.provider,
            action_path=f"/commerce/payments/{payment_number}/mock-confirm/",
        )

    def verify_callback(self, payload: dict[str, str]) -> VerifiedCallback:
        if not constant_time_compare(
            payload.get("token", ""), settings.MOCK_PAYMENT_CALLBACK_TOKEN
        ):
            raise ValidationError("模拟支付回调验证失败。")
        try:
            amount = Decimal(payload["amount"])
            event_id = payload["event_id"]
            payment_number = payload["payment_number"]
            transaction_id = payload["transaction_id"]
        except (KeyError, ArithmeticError) as exc:
            raise ValidationError("模拟支付回调参数不完整。") from exc
        if not event_id or not payment_number or not transaction_id:
            raise ValidationError("模拟支付回调参数不完整。")
        return VerifiedCallback(
            event_id=event_id,
            payment_number=payment_number,
            provider_transaction_id=transaction_id,
            amount=amount,
            succeeded=payload.get("status") == "succeeded",
        )

    def refund(
        self, *, transaction_id: str, amount: Decimal, idempotency_key: str
    ) -> str:
        if not transaction_id or amount <= 0 or not idempotency_key:
            raise ValidationError("退款参数无效。")
        return f"MOCK-REFUND-{idempotency_key}"


def get_payment_provider(provider: str) -> PaymentProvider:
    supported = {"mock_alipay", "mock_wechat"}
    if provider not in supported:
        raise ValidationError("当前支付方式不可用。")
    return MockPaymentProvider(provider)
