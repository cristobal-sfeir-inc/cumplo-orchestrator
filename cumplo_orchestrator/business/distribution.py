"""Business logic for offering the available funding requests to each user."""

from collections.abc import Callable, Iterable
from logging import getLogger

from cumplo_common.models import FundingRequest, User

logger = getLogger(__name__)

type Publisher = Callable[[User, list[dict]], None]


class DistributionError(Exception):
    """Raised when the funding requests couldn't be offered to some user."""


def distribute(funding_requests: list[FundingRequest], users: Iterable[User], publish: Publisher) -> None:
    """
    Offer the funding requests to every user who has a channel to be notified through.

    Args:
        funding_requests (list[FundingRequest]): The available funding requests
        users (Iterable[User]): The users of the system
        publish (Publisher): Function that sends the funding requests to be filtered for a user

    Raises:
        DistributionError: When some user failed. The others are not affected

    """
    content = [funding_request.json() for funding_request in funding_requests]
    reached, failed = 0, []

    for user in users:
        if not any(channel.enabled for channel in user.channels.values()):
            continue
        try:
            publish(user, content)
            reached += 1
        except Exception:
            logger.exception(f"Couldn't offer the funding requests to user {user.id}")
            failed.append(str(user.id))

    logger.info(f"Offered {len(content)} funding requests to {reached} users")
    if failed:
        raise DistributionError(f"Couldn't offer the funding requests to users {', '.join(failed)}")
