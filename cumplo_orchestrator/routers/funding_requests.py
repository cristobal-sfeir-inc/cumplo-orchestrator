"""Distribution of the available funding requests."""

from http import HTTPStatus

from cumplo_common.database import firestore
from cumplo_common.integrations.cloud_pubsub import CloudPubSub
from cumplo_common.models import FundingRequest, PrivateEvent, User
from fastapi import APIRouter

from cumplo_orchestrator.business.distribution import distribute

router = APIRouter(prefix="/funding-requests")


def _publish(user: User, content: list[dict]) -> None:
    """Ask for the funding requests to be filtered for a user."""
    CloudPubSub.publish(content=content, topic=PrivateEvent.FUNDING_REQUEST_FILTER, id_user=str(user.id))


@router.post(path="/distribute", status_code=HTTPStatus.NO_CONTENT)
def _distribute_funding_requests(payload: list[FundingRequest]) -> None:
    """Offer the available funding requests to the users."""
    distribute(payload, firestore.client.users.list(), _publish)
