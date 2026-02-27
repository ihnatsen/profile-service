from starlette import status
from app.core.config import settings
from app.core.utils.user_utils import generate_secret_hash
from app.api.user.schemas.user import AuthResult
from app.api.user.schemas.response import (
    SetPasswordResponse,
    SendTemporaryPasswordResponse,
    InitiateAuthResponse,
)
from app.infrastructure.aws.cognito_client import get_cognito_client
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import EmailStr
from app.enums.user_enums import (
    MessageAction,
    ChallengeName,
    AuthFlow,
)


client = get_cognito_client()
user_pool_id = settings.aws.user_pool_id
clientId = settings.aws.user_pool_client_id
client_secret = settings.aws.user_pool_client_secret


def admin_create_user(password: str, email: EmailStr) -> SendTemporaryPasswordResponse:
    response = client.admin_create_user(
        MessageAction=MessageAction.SUPPRESS,
        UserPoolId=user_pool_id,
        Username=email,
        UserAttributes=[{"Name": "email", "Value": email}],
        TemporaryPassword=password,
    )

    # Wait a tiny bit (optional, but ensures Cognito propagates attributes)
    import time
    time.sleep(0.5)

    client.admin_update_user_attributes(
        UserPoolId=user_pool_id,
        Username=email,
        UserAttributes=[{"Name": "email_verified", "Value": "true"}]
    )

    return response


def admin_set_user_password(
    permanent_password: str, email: EmailStr
) -> SetPasswordResponse:
    client.admin_set_user_password(
        UserPoolId=user_pool_id,
        Username=email,
        Password=permanent_password,
        Permanent=True,
    )
    return SetPasswordResponse(message="Your password has been set successfully.")


def initiate_auth(
    email: EmailStr, temp_password: str
) -> InitiateAuthResponse | AuthResult:
    response = client.initiate_auth(
        AuthFlow=AuthFlow.USER_PASSWORD_AUTH,
        AuthParameters={
            "USERNAME": email,
            "PASSWORD": temp_password,
            "SECRET_HASH": generate_secret_hash(email, clientId, client_secret),
        },
        ClientId=clientId,
    )

    if response.get("ChallengeName") == ChallengeName.NEW_PASSWORD_REQUIRED:
        return InitiateAuthResponse(
            ChallengeName=response["ChallengeName"], Session=response["Session"]
        )

    elif response.get("AuthenticationResult") is not None:
        return AuthResult(**response["AuthenticationResult"])

    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected Cognito response",
        )


def user_set_password(
    email: EmailStr, new_password: str, session: str
) -> SetPasswordResponse:
    client.respond_to_auth_challenge(
        ClientId=clientId,
        ChallengeName=ChallengeName.NEW_PASSWORD_REQUIRED,
        Session=session,
        ChallengeResponses={
            "USERNAME": email,
            "NEW_PASSWORD": new_password,
            "SECRET_HASH": generate_secret_hash(email, clientId, client_secret),
        },
    )
    return SetPasswordResponse(
        message="Your permanent password has been set successfully!"
    )


async def admin_create_user_async(password: str, email: EmailStr):
    return await run_in_threadpool(admin_create_user, password, email)


async def initiate_auth_async(email: EmailStr, temp_password: str):
    return await run_in_threadpool(initiate_auth, email, temp_password)


async def user_set_password_async(email: EmailStr, new_password: str, session: str):
    return await run_in_threadpool(user_set_password, email, new_password, session)
