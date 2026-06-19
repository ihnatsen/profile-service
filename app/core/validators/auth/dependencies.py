from app.services.auth.cognito_service import CognitoService
from app.services.profile.profile_create_service import ProfileService
from app.core.config import settings


def get_cognito_service() -> CognitoService:
    return CognitoService(
        user_pool_id=settings.aws.user_pool_id,
        client_id=settings.aws.user_pool_client_id,
        client_secret=settings.aws.user_pool_client_secret,
        region=settings.aws.region,
    )


def get_profile_service() -> ProfileService:
    """
    Dependency injector for ProfileService.
    """
    return ProfileService()
