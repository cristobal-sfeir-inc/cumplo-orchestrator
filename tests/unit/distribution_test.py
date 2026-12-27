import json
from base64 import b64encode
from unittest.mock import MagicMock

import pytest
from cumplo_common.database import firestore
from cumplo_common.integrations.cloud_pubsub import CloudPubSub
from cumplo_common.models import FundingRequest, User
from fastapi.testclient import TestClient

from cumplo_orchestrator.business.distribution import DistributionError, distribute
from cumplo_orchestrator.main import app
from tests.conftest import build_user


class TestDistribute:
    def test_only_users_with_an_enabled_channel(self, funding_request: FundingRequest) -> None:
        """Should skip whoever can't be notified."""
        nothing, disabled, mixed, enabled = (
            build_user(),
            build_user(disabled=1),
            build_user(enabled=1, disabled=1),
            build_user(enabled=1),
        )
        reached: list[User] = []
        distribute([funding_request], [nothing, disabled, mixed, enabled], lambda user, _: reached.append(user))
        assert reached == [mixed, enabled]

    def test_a_failure_does_not_affect_the_others(self, funding_request: FundingRequest) -> None:
        """Should reach everyone else, and then report who is missing."""
        first, broken, last = build_user(enabled=1), build_user(enabled=1), build_user(enabled=1)
        reached: list[User] = []

        def publish(user: User, _: list[dict]) -> None:
            if user is broken:
                raise RuntimeError("Down")
            reached.append(user)

        with pytest.raises(DistributionError, match=str(broken.id)):
            distribute([funding_request], [first, broken, last], publish)
        assert reached == [first, last]


class TestRoute:
    @pytest.fixture
    def publish(self, monkeypatch: pytest.MonkeyPatch) -> MagicMock:
        users = MagicMock()
        users.list.return_value = [build_user(enabled=1), build_user(enabled=1)]
        monkeypatch.setitem(firestore.client.__dict__, "users", users)
        mock = MagicMock()
        monkeypatch.setattr(CloudPubSub, "publish", mock)
        return mock

    @staticmethod
    def push(funding_request: FundingRequest) -> int:
        data = b64encode(json.dumps([funding_request.json()]).encode()).decode()
        body = {"message": {"data": data, "messageId": "1"}, "subscription": "x"}
        return TestClient(app).post("/funding-requests/distribute", json=body).status_code

    def test_publishes_for_each_user(self, publish: MagicMock, funding_request: FundingRequest) -> None:
        """Should keep the funding requests intact on their way to the filter."""
        assert self.push(funding_request) == 204
        assert publish.call_count == 2
        arguments = publish.call_args.kwargs
        assert arguments["topic"] == "funding_request.filter"
        assert [FundingRequest.model_validate(x) for x in arguments["content"]] == [funding_request]

    def test_failure_asks_for_a_retry(self, publish: MagicMock, funding_request: FundingRequest) -> None:
        """Should answer an error, so that Pub/Sub tries again."""
        publish.side_effect = [RuntimeError("Down"), "1"]
        assert self.push(funding_request) == 502
        assert publish.call_count == 2
