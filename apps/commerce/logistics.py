from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class TrackingEvent:
    status: str
    description: str
    location: str
    occurred_at: datetime


class LogisticsProvider(Protocol):
    def track(self, *, carrier: str, tracking_number: str) -> list[TrackingEvent]: ...


class MockLogisticsProvider:
    def track(self, *, carrier: str, tracking_number: str) -> list[TrackingEvent]:
        return []


def get_logistics_provider() -> LogisticsProvider:
    return MockLogisticsProvider()
