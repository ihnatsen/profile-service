import uuid

import pytest


@pytest.fixture
def entity_factory():
    def _factory(**kwargs):
        data = {"id": str(uuid.uuid4())}
        data.update(kwargs)
        return data

    return _factory


@pytest.fixture
def mock_account(entity_factory):
    return entity_factory(
        account_type="student_account",
        nickname="For a car",
        currency="EUR",
        balance=1000.00,
        status="active",
        last_digits="7105",
    )


@pytest.fixture
def mock_card(entity_factory):
    return entity_factory(
        card_type="premium",
        balance=500.00,
        currency="PLN",
        last_digits="7678",
        expiry_date="07/26",
        payment_system="VISA",
    )


@pytest.fixture
def valid_address_data():
    return {
        "street": "Centralna",
        "houseNumber": "10A",
        "apartment": "4B",
        "country": "Poland",
        "postalCode": "00-001",
        "city": "Warszawa",
        "type": "registration",
    }


@pytest.fixture
def billing_address_data():
    return {
        "street": "Polna",
        "houseNumber": "5",
        "apartment": "1A",
        "country": "Poland",
        "postalCode": "15-001",
        "city": "Bialystok",
        "type": "billing",
    }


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
def sample_user_data():
    return {
        "email": "test@example.com",
        "phone": "+48123456789",
        "first_name": "John",
        "last_name": "Doe",
        "cognito_sub": "sub-123",
    }


@pytest.fixture
def sample_address_data():
    return {
        "street": "Centralna",
        "houseNumber": "10A",
        "apartment": "4B",
        "country": "Poland",
        "postalCode": "00-001",
        "city": "Warszawa",
        "type": "registration",
    }
