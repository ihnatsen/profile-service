from app.core.config import settings
from app.utils.user_utils import generate_secret_hash
from app.api.user.schemas import (
    SetPasswordResponse,
    SendTemporaryPasswordResponse,
    InitiateAuthResponse,
    AuthResult,
)
from app.infrastructure.AWS.cognito_client import get_cognito_client
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool

client = get_cognito_client()
user_pool_id = settings.AWS_USER_POOL_ID
clientId = settings.AWS_USER_POOL_CLIENT_ID
client_secret = settings.AWS_USER_POOL_CLIENT_SECRET


def admin_create_user(password: str, email: str) -> SendTemporaryPasswordResponse:
    response = client.admin_create_user(
        MessageAction="SUPPRESS",
        UserPoolId=user_pool_id,
        Username=email,
        UserAttributes=[
            {"Name": "email", "Value": email},
            {"Name": "email_verified", "Value": "False"},
        ],
        TemporaryPassword=password,
    )

    return response


def admin_set_user_password(permanent_password: str, email: str) -> SetPasswordResponse:
    client.admin_set_user_password(
        UserPoolId=user_pool_id,
        Username=email,
        Password=permanent_password,
        Permanent=True,
    )
    return SetPasswordResponse(message="Your password has been set successfully.")


def initiate_auth(email: str, temp_password: str) -> InitiateAuthResponse | AuthResult:
    response = client.initiate_auth(
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={
            "USERNAME": email,
            "PASSWORD": temp_password,
            "SECRET_HASH": generate_secret_hash(email, clientId, client_secret),
        },
        ClientId=clientId,
    )
    if response.get("ChallengeName") == "NEW_PASSWORD_REQUIRED":
        return InitiateAuthResponse(
            ChallengeName=response["ChallengeName"], Session=response["Session"]
        )

    elif response.get("AuthenticationResult") is not None:
        return AuthResult(**response["AuthenticationResult"])

    else:
        raise HTTPException(status_code=500, detail="Unexpected Cognito response")


def user_set_password(
    email: str, new_password: str, session: str
) -> SetPasswordResponse:
    client.respond_to_auth_challenge(
        ClientId=clientId,
        ChallengeName="NEW_PASSWORD_REQUIRED",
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


async def admin_create_user_async(password: str, email: str) -> dict:
    return await run_in_threadpool(admin_create_user, password, email)


async def initiate_auth_async(email: str, temp_password: str):
    return await run_in_threadpool(initiate_auth, email, temp_password)


async def user_set_password_async(email: str, new_password: str, session: str):
    return await run_in_threadpool(user_set_password, email, new_password, session)