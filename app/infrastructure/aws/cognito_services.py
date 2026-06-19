import logging

from botocore.exceptions import ClientError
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
from app.core.enums.user_enums import (
    MessageAction,
    ChallengeName,
    AuthFlow,
    UserErrorCode,
)

logger = logging.getLogger(__name__)

client = get_cognito_client()
user_pool_id = settings.aws.user_pool_id
clientId = settings.aws.user_pool_client_id
client_secret = settings.aws.user_pool_client_secret


def cognito_sub_from_admin_create_response(response: dict) -> str | None:
    user = response.get("User")
    if not isinstance(user, dict):
        return None
    for attr in user.get("Attributes") or []:
        if not isinstance(attr, dict):
            continue
        if attr.get("Name") == "sub" and attr.get("Value"):
            return str(attr["Value"])
    return None


def admin_create_user(password: str, email: EmailStr) -> dict:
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


def _admin_delete_user_by_username(username: str) -> None:
    client.admin_delete_user(UserPoolId=user_pool_id, Username=username)


_MAX_POOL_USERNAMES_PER_EMAIL = 3


def _delete_by_pool_usernames(usernames: list[str], identifier: str) -> bool:
    if not usernames:
        return False
    if len(usernames) > _MAX_POOL_USERNAMES_PER_EMAIL:
        logger.critical(
            "Refusing to mass-delete %d Cognito users matched by email %s "
            "(cap=%d); aborting fallback delete to prevent data loss. Matches: %s",
            len(usernames),
            identifier,
            _MAX_POOL_USERNAMES_PER_EMAIL,
            usernames,
        )
        raise RuntimeError(
            f"Cognito list_users returned {len(usernames)} matches for "
            f"email {identifier}; refusing to auto-delete more than "
            f"{_MAX_POOL_USERNAMES_PER_EMAIL}"
        )
    if len(usernames) > 1:
        logger.warning(
            "Multiple Cognito users matched email %s; deleting all %d: %s",
            identifier,
            len(usernames),
            usernames,
        )
    for pool_username in usernames:
        _admin_delete_user_by_username(pool_username)
    return True


def _is_access_denied(exc: ClientError) -> bool:
    code = exc.response.get("Error", {}).get("Code", "")
    return code in ("AccessDeniedException", "AccessDenied")


def _find_pool_usernames_by_email(identifier: str) -> list[str]:
    """Return Cognito pool usernames matching ``identifier`` email.

    When ``ListUsers`` is denied (common on ECS task roles with only
    ``AdminDeleteUser``), treat as no matches so callers can proceed after
    direct username deletes already returned not-found.
    """
    try:
        pool_usernames: list[str] = []
        paginator = client.get_paginator("list_users")
        for page in paginator.paginate(
            UserPoolId=user_pool_id,
            Filter=f'email = "{identifier}"',
        ):
            for user in page.get("Users", []):
                pool_username = user.get("Username")
                if pool_username:
                    pool_usernames.append(pool_username)
        return pool_usernames
    except ClientError as exc:
        if _is_access_denied(exc):
            logger.warning(
                "ListUsers denied for %s; skipping email lookup fallback",
                identifier,
            )
            return []
        raise


def _try_delete_by_username(username: str) -> bool:
    try:
        _admin_delete_user_by_username(username)
        return True
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code == UserErrorCode.USER_NOT_FOUND:
            return False
        raise


def admin_delete_user(identifier: str, cognito_sub: str | None = None) -> bool:
    """Delete Cognito user by email, sub, or pool username.

    Returns True if at least one Cognito user was deleted, False if not found.
    Raises ClientError on non-not-found API failures.
    """
    for username in (identifier, cognito_sub):
        if not username:
            continue
        if _try_delete_by_username(username):
            return True

    pool_usernames = _find_pool_usernames_by_email(identifier)
    return _delete_by_pool_usernames(pool_usernames, identifier)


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


async def admin_delete_user_async(identifier: str, cognito_sub: str | None = None) -> bool:
    return await run_in_threadpool(admin_delete_user, identifier, cognito_sub)


def get_user(access_token: str) -> dict:
    return client.get_user(AccessToken=access_token)


async def get_user_async(access_token: str) -> dict:
    return await run_in_threadpool(get_user, access_token)
