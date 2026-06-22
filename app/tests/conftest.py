import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch


os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("AWS_USER_POOL_ID", "test-pool-id")
os.environ.setdefault("AWS_USER_POOL_CLIENT_ID", "test-client-id")
os.environ.setdefault("AWS_USER_POOL_CLIENT_SECRET", "test-secret")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-tests-only")
os.environ.setdefault("SESSION_EXPIRE_SECONDS", "3600")
os.environ.setdefault("DEFAULT_EMAIL_FROM", "test@example.com")


sys.path.insert(0, str(Path(__file__).parent.parent.parent))


from tests.factories.factories import (
    UserFactory,
    AuthCredentialFactory,
    AddressFactory,
    ConsentFactory,
    AccountFactory,
)
from tests.fixtures.test_data_fixtures import (
    mock_account,
    mock_card,
    sample_user_data,
    sample_address_data,
    valid_address_data,
    billing_address_data,
    complete_address_info,
)
from tests.fixtures.auth_fixtures import (
    mock_cognito_service,
    username_exists_error,
    mock_redis_client,
)
from tests.fixtures.http_fixtures import (
    async_client,
    mock_http_response,
    mock_response,
    mock_request,
    exception_handlers,
)
from tests.fixtures.database_fixtures import fake_db_session, mock_db_session
from tests.fixtures.constants import (
    ErrorConstants,
    RedisKeyConstants,
    RouteConstants,
    TestDataConstants,
    HttpStatusConstants,
)


mock_cognito_client = MagicMock()
mock_cognito_client.get_user = MagicMock()
mock_cognito_client.admin_create_user = MagicMock()
mock_cognito_client.admin_delete_user = MagicMock()
mock_cognito_client.admin_set_user_password = MagicMock()
mock_cognito_client.initiate_auth = MagicMock()
mock_cognito_client.global_sign_out = MagicMock()
mock_cognito_client.forgot_password = MagicMock()
mock_cognito_client.confirm_forgot_password = MagicMock()

with patch("boto3.client", return_value=mock_cognito_client):
    from app.main import app  # noqa: F401


__all__ = [
    'UserFactory',
    'AuthCredentialFactory',
    'AddressFactory',
    'ConsentFactory',
    'AccountFactory',
    'ErrorConstants',
    'RedisKeyConstants',
    'RouteConstants',
    'TestDataConstants',
    'HttpStatusConstants',
    'fake_db_session',
    'mock_db_session',
    'async_client',
    'mock_http_response',
    'mock_response',
    'mock_request',
    'exception_handlers',
    'mock_cognito_service',
    'username_exists_error',
    'mock_redis_client',
    'mock_account',
    'mock_card',
    'sample_user_data',
    'sample_address_data',
    'valid_address_data',
    'billing_address_data',
    'complete_address_info',
]
