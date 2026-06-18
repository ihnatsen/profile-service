import pytest

from app.tests.factories.factories import (
    UserFactory,
    AddressFactory,
    AccountDictFactory,
    CardDictFactory,
    RegistrationAddressDictFactory,
    BillingAddressDictFactory,
)


@pytest.fixture
def valid_address_data():
    return RegistrationAddressDictFactory.build()


@pytest.fixture
def billing_address_data():
    return BillingAddressDictFactory.build()


@pytest.fixture
def complete_address_info(valid_address_data):
    def _make(registration_data=None, billing_data=None, billing_same=True):
        return {
            "registrationAddress": registration_data or valid_address_data,
            "billingAddress": billing_data or valid_address_data,
            "billingSameAsRegistration": billing_same,
        }
    return _make


@pytest.fixture
def mock_account():
    return AccountDictFactory.build()


@pytest.fixture
def mock_card():
    return CardDictFactory.build()


@pytest.fixture
def sample_user_data():
    return UserFactory.build()


@pytest.fixture
def sample_address_data():
    return AddressFactory.build()
