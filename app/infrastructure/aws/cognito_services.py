from starlette import status
from app.core.config import settings
from app.core.utils.user_utils import generate_secret_hash
from app.api.user.schemas.user import CognitoAuthResult
from app.api.user.schemas.response import (
    SetPasswordResponse,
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


def admin_create_user(password: str, email: EmailStr):
    return client.admin_create_user(
        MessageAction=MessageAction.SUPPRESS,
        UserPoolId=user_pool_id,
        Username=email,
        UserAttributes=[
            {"Name": "email", "Value": email},
            {"Name": "email_verified", "Value": "False"},
        ],
        TemporaryPassword=password,
    )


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


def admin_set_temporary_password(password: str, email: EmailStr) -> None:
    client.admin_set_user_password(
        UserPoolId=user_pool_id,
        Username=email,
        Password=password,
        Permanent=False,
    )


def initiate_auth(email: EmailStr, password: str):
    response = client.initiate_auth(
        AuthFlow=AuthFlow.USER_PASSWORD_AUTH,
        AuthParameters={
            "USERNAME": email,
            "PASSWORD": password,
            "SECRET_HASH": generate_secret_hash(email, clientId, client_secret),
        },
        ClientId=clientId,
    )

    if response.get("ChallengeName") == ChallengeName.NEW_PASSWORD_REQUIRED:
        return {
            "authenticationResult": None,
            "session": response["Session"],
            "status": "NEW_PASSWORD_REQUIRED",
        }

    elif response.get("AuthenticationResult"):
        auth = CognitoAuthResult(**response["AuthenticationResult"])

        return {
            "authenticationResult": {
                "accessToken": auth.access_token,
                "expiresIn": auth.expires_in,
                "refreshToken": auth.refresh_token,
            },
            "session": None,
            "status": "SUCCESS",
        }

    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected Cognito response",
        )


def user_set_password(
    email: EmailStr, password: str, session: str
) -> SetPasswordResponse:
    client.respond_to_auth_challenge(
        ClientId=clientId,
        ChallengeName=ChallengeName.NEW_PASSWORD_REQUIRED,
        Session=session,
        ChallengeResponses={
            "USERNAME": email,
            "NEW_PASSWORD": password,
            "SECRET_HASH": generate_secret_hash(email, clientId, client_secret),
        },
    )
    return SetPasswordResponse(
        message="Your permanent password has been set successfully!"
    )


def global_sign_out(access_token: str):
    return client.global_sign_out(AccessToken=access_token)


async def admin_create_user_async(password: str, email: EmailStr):
    return await run_in_threadpool(admin_create_user, password, email)


async def admin_set_temporary_password_async(password: str, email: EmailStr):
    return await run_in_threadpool(admin_set_temporary_password, password, email)


async def initiate_auth_async(email: EmailStr, password: str):
    return await run_in_threadpool(initiate_auth, email, password)


async def user_set_password_async(email: EmailStr, password: str, session: str):
    return await run_in_threadpool(user_set_password, email, password, session)


async def global_sign_out_async(access_token: str):
    return await run_in_threadpool(global_sign_out, access_token)


def get_user(access_token: str) -> dict:
    return client.get_user(AccessToken=access_token)


async def get_user_async(access_token: str) -> dict:
    return await run_in_threadpool(get_user, access_token)
