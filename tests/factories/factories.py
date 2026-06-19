import factory
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from app.profile.models.user import User
from app.profile.models.auth_credential import AuthCredential
from app.profile.models.address import Address
from app.profile.models.consent import Consent
from app.accounts.models import Account
from app.core.enums.profile_enums import ProfileType, AddressType, ConsentType


class UserFactory(factory.Factory):
    class Meta:
        model = User

    id = factory.LazyFunction(uuid4)
    email = factory.Sequence(lambda n: f"user{n}@example.com")
    phone = "+48123456789"
    profile_type = ProfileType.TEMPORARY
    first_name = "John"
    last_name = "Doe"
    middle_name = None
    passport_id = None
    birth_date = None
    cognito_sub = factory.Sequence(lambda n: f"sub-{n}")


class AuthCredentialFactory(factory.Factory):
    class Meta:
        model = AuthCredential

    id = factory.LazyFunction(uuid4)
    user_id = factory.LazyFunction(uuid4)
    temporary_password_hash = "hashed_password"
    temporary_expires_at = factory.LazyFunction(datetime.utcnow)
    permanent_password_hash = None


class AddressFactory(factory.Factory):
    class Meta:
        model = Address

    id = factory.LazyFunction(uuid4)
    user_id = factory.LazyFunction(uuid4)
    address_type = AddressType.REGISTRATION
    street = "Centralna"
    house_number = "10A"
    apartment = "4B"
    country = "Poland"
    postal_code = "00-001"
    city = "Warszawa"


class ConsentFactory(factory.Factory):
    class Meta:
        model = Consent

    id = factory.LazyFunction(uuid4)
    user_id = factory.LazyFunction(uuid4)
    consent_type = ConsentType.BANKING_AGREEMENT
    consent_version = None
    accepted_at = factory.LazyFunction(datetime.utcnow)


class AccountFactory(factory.Factory):
    class Meta:
        model = Account

    user_id = factory.LazyFunction(uuid4)
    name = "Main Account"
    product_name = "Savings"
    status = "ACTIVE"
    account_number = factory.Sequence(lambda n: f"{n:016d}")
    balance = Decimal("0.00")
    currency = "PLN"


class RegistrationAddressDictFactory(factory.Factory):
    class Meta:
        model = dict

    street = "Centralna"
    houseNumber = "10A"
    apartment = "4B"
    country = "Poland"
    postalCode = "00-001"
    city = "Warszawa"
    type = "registration"


class BillingAddressDictFactory(factory.Factory):
    class Meta:
        model = dict

    street = "Polna"
    houseNumber = "5"
    apartment = "1A"
    country = "Poland"
    postalCode = "15-001"
    city = "Bialystok"
    type = "billing"


class AccountDictFactory(factory.Factory):
    class Meta:
        model = dict

    id = factory.LazyFunction(lambda: str(uuid4()))
    account_type = "student_account"
    nickname = "For a car"
    currency = "EUR"
    balance = 1000.00
    status = "active"
    last_digits = "7105"


class CardDictFactory(factory.Factory):
    class Meta:
        model = dict

    id = factory.LazyFunction(lambda: str(uuid4()))
    card_type = "premium"
    balance = 500.00
    currency = "PLN"
    last_digits = "7678"
    expiry_date = "07/26"
    payment_system = "VISA"
