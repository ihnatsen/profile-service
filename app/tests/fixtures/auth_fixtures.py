from unittest.mock import AsyncMock

import pytest
from botocore.exceptions import ClientError


@pytest.fixture
def mock_cognito_service():
    service = AsyncMock()
    service.create_user = AsyncMock()
    service.delete_user = AsyncMock()
    service.authenticate = AsyncMock()
    return service


@pytest.fixture
def username_exists_error():
    def _make():
        return ClientError(
            {"Error": {"Code": "UsernameExistsException", "Message": "exists"}},
            "AdminCreateUser",
        )

    return _make


@pytest.fixture
def mock_redis_client():
    redis = AsyncMock()
    redis.set = AsyncMock(return_value=True)
    redis.get = AsyncMock()
    redis.delete = AsyncMock(return_value=1)
    redis.ttl = AsyncMock(return_value=0)
    return redis
