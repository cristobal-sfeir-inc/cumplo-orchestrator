"""Shared test configuration."""

import os

# NOTE: Must be set before the application is imported
os.environ |= {"IS_TESTING": "1", "CUMPLO_BASE_URL": "https://example.com/simulador"}

import pytest
import ulid
from cumplo_common.models import FundingRequest, User


def build_user(enabled: int = 0, disabled: int = 0) -> User:
    """Build a user with the given number of enabled and disabled channels."""
    states = [True] * enabled + [False] * disabled
    ids = [str(ulid.new()) for _ in states]
    channels = {
        id_: {"id": id_, "type_": "WHATSAPP", "phone_number": "+56900000000", "enabled": value}
        for id_, value in zip(ids, states, strict=True)
    }
    data = {"id": str(ulid.new()), "api_key": "key", "email": "user@example.com", "name": "User", "channels": channels}
    return User.model_validate(data)


@pytest.fixture
def funding_request() -> FundingRequest:
    """Provide a funding request."""
    groups = ("on_time", "cured", "active", "overdue", "delinquent")
    installment = {"amount": 1, "capital": 1, "exit_fee": 0, "interest": 0, "date": "2027-01-01T00:00:00Z"}
    return FundingRequest.model_validate({
        "id": 123,
        "amount": 1000,
        "irr": "18.44",
        "due_date": "2027-01-01",
        "raised_amount": 0,
        "maximum_investment": 1000,
        "investors": 0,
        "raised_percentage": 0,
        "credit_type": "FACTORING",
        "currency": "CLP",
        "duration": {"unit": "DAY", "value": 45},
        "simulation": {"exit_fee": 0, "upfront_fee": 0, "net_returns": 0, "installments": [installment]},
        "borrower": {"name": "Example", "portfolio": {x: {"count": 1, "amount": 1} for x in groups}},
    })
