from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.deps import get_db
from app.core.exceptions.custom_exceptions import NotFoundException
from app.profile.schemas.internal_user_schemas import InternalUserResponse
from app.profile.services.user_repository_service import UserRepository


class InternalUserService:
    """
    Service for retrieving user information for trusted internal requests.

    This service exposes only the minimal user data required by downstream
    microservices and should not be used for public API responses.
    """

    def __init__(self, repository: UserRepository, db: AsyncSession) -> None:
        self._repository = repository
        self._db = db

    async def get_by_cognito_sub(
        self,
        cognito_sub: str,
    ) -> InternalUserResponse:
        """
        Retrieve minimal user information by Cognito subject.

        Used by trusted internal services after the authenticated user has been
        resolved from a Cognito access token.
        """
        user = await self._repository.find_by_cognito_sub(
            self._db,
            cognito_sub,
        )

        if user is None:
            raise NotFoundException()

        return InternalUserResponse.model_validate(user)

    async def get_by_id(
        self,
        user_id: UUID,
    ) -> InternalUserResponse:
        """
        Retrieve minimal user information by internal user identifier.

        Used by trusted internal endpoints to provide downstream services with
        the data required for business logic.
        """
        user = await self._repository.find_by_id(
            self._db,
            user_id,
        )

        if user is None:
            raise NotFoundException()

        return InternalUserResponse.model_validate(user)


def get_internal_user_service(
    db: AsyncSession = Depends(get_db),
) -> InternalUserService:
    """Get InternalUserService instance."""
    repo = UserRepository()
    return InternalUserService(repo, db)
