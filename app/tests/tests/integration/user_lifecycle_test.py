"""
Tests for Cognito ↔ RDS sync via backend endpoints only.

Canonical paths:
  POST /auth/sign-up           → Cognito then RDS (rollback Cognito on RDS failure)
  DELETE /internal/users/{email} → Cognito then RDS
"""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.exceptions.custom_exceptions import NotFoundException
from app.profile.models import User
from app.profile.schemas.user_lifecycle import CognitoUserCreated
from app.profile.services.profile_create_service import ProfileService
from app.profile.services.user_delete_service import user_delete_service


@pytest.mark.asyncio
async def test_sign_up_rolls_back_cognito_when_db_insert_fails():
    service = ProfileService()
    db = AsyncMock()
    payload = MagicMock()
    payload.contact = MagicMock(email="new@example.com", phone="+48111111111")
    payload.agreements = []
    payload.addresses = []
    payload.personal_info = None
    payload.billing_same_as_registration = False

    with (
        patch.object(ProfileService, "_prepare_consents", return_value=[]),
        patch.object(
            ProfileService, "_prepare_addresses", new=AsyncMock(return_value=[])
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "app.profile.services.profile_create_service.phone_exists",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new=AsyncMock(
                return_value=CognitoUserCreated(
                    temporary_password="temp-pass", cognito_sub="sub-abc"
                )
            ),
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_cognito_sub",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.create_user_with_credentials",
            new=AsyncMock(side_effect=RuntimeError("db down")),
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.admin_delete_user",
            new_callable=AsyncMock,
        ) as mock_cognito_rollback,
    ):
        with pytest.raises(RuntimeError, match="db down"):
            await service.create_temporary_profile(payload, db)

    mock_cognito_rollback.assert_awaited_once_with("new@example.com", "sub-abc")


@pytest.mark.asyncio
async def test_sign_up_rejects_duplicate_cognito_sub_before_db_insert():
    service = ProfileService()
    db = AsyncMock()
    other = MagicMock()
    payload = MagicMock()
    payload.contact = MagicMock(email="new@example.com", phone="+48111111112")
    payload.agreements = []
    payload.addresses = []
    payload.personal_info = None
    payload.billing_same_as_registration = False

    with (
        patch.object(ProfileService, "_prepare_consents", return_value=[]),
        patch.object(
            ProfileService, "_prepare_addresses", new=AsyncMock(return_value=[])
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "app.profile.services.profile_create_service.phone_exists",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new=AsyncMock(
                return_value=CognitoUserCreated(
                    temporary_password="temp-pass", cognito_sub="taken-sub"
                )
            ),
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_cognito_sub",
            new=AsyncMock(return_value=other),
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.admin_delete_user",
            new_callable=AsyncMock,
        ) as mock_rollback,
        patch(
            "app.profile.services.profile_create_service.user_repository.create_user_with_credentials",
            new=AsyncMock(),
        ) as mock_create,
    ):
        with pytest.raises(HTTPException) as exc:
            await service.create_temporary_profile(payload, db)

    assert exc.value.status_code == 409
    assert "cognitoSub" in exc.value.detail["details"]
    mock_rollback.assert_awaited_once()
    mock_create.assert_not_awaited()


@pytest.mark.asyncio
async def test_sign_up_does_not_rollback_cognito_on_http_409_from_db():
    service = ProfileService()
    db = AsyncMock()
    payload = MagicMock()
    payload.contact = MagicMock(email="new@example.com", phone="+48111111111")
    payload.agreements = []
    payload.addresses = []
    payload.personal_info = None
    payload.billing_same_as_registration = False

    conflict = HTTPException(status_code=409, detail={"code": "VALIDATION_ERROR"})

    with (
        patch.object(ProfileService, "_prepare_consents", return_value=[]),
        patch.object(
            ProfileService, "_prepare_addresses", new=AsyncMock(return_value=[])
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "app.profile.services.profile_create_service.phone_exists",
            new=AsyncMock(return_value=False),
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new=AsyncMock(
                return_value=CognitoUserCreated(
                    temporary_password="temp-pass", cognito_sub="sub-abc"
                )
            ),
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_cognito_sub",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.create_user_with_credentials",
            new=AsyncMock(side_effect=conflict),
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.admin_delete_user",
            new_callable=AsyncMock,
        ) as mock_rollback,
    ):
        with pytest.raises(HTTPException) as exc:
            await service.create_temporary_profile(payload, db)

    assert exc.value.status_code == 409
    mock_rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_delete_user_not_found_raises_not_found_exception():
    db = AsyncMock()
    with patch(
        "app.profile.services.user_delete_service.user_repository.find_by_email",
        new=AsyncMock(return_value=None),
    ):
        with pytest.raises(NotFoundException):
            await user_delete_service.delete_user_by_email(db, "missing@example.com")


@pytest.mark.asyncio
async def test_delete_cognito_before_db():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "del@example.com"
    user.cognito_sub = "sub-del"

    db = AsyncMock()
    cognito_delete = AsyncMock()
    db_delete = AsyncMock()

    with (
        patch(
            "app.profile.services.user_delete_service.user_repository.find_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch.object(
            user_delete_service,
            "delete_cognito_for_user",
            cognito_delete,
        ),
        patch.object(user_delete_service, "delete_db_user", db_delete),
    ):
        await user_delete_service.delete_user_by_email(db, "del@example.com")

    cognito_delete.assert_awaited_once_with(user)
    db_delete.assert_awaited_once_with(db, user)


@pytest.mark.asyncio
async def test_delete_still_removes_db_when_cognito_already_gone():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "gone@example.com"
    user.cognito_sub = None

    db = AsyncMock()

    with (
        patch(
            "app.profile.services.user_delete_service.user_repository.find_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch.object(
            user_delete_service,
            "delete_cognito_for_user",
            new=AsyncMock(),
        ),
        patch.object(
            user_delete_service, "delete_db_user", new_callable=AsyncMock
        ) as db_delete,
    ):
        await user_delete_service.delete_user_by_email(db, "gone@example.com")

    db_delete.assert_awaited_once()
