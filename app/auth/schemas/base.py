from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


def to_camel(string: str) -> str:
    parts = string.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class ForgotPasswordSchema(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def validate_tld_length(cls, value: str) -> str:
        value = value.strip()
        if "@" not in value:
            raise ValueError("Email wrong format")
        local, domain = value.split("@", 1)
        if not local:
            raise ValueError("Email wrong format")
        if "." not in domain:
            raise ValueError("Email wrong format")
        tld = domain.split(".")[-1]
        if len(tld) < 2:
            raise ValueError("Top-level domain must be at least 2 characters")
        return value

class ConfirmPasswordSchema(CamelModel):
    email: EmailStr
    code: str
    new_password: str

class UserProfileInfo(CamelModel):
    email: str
    type: str
    is_blocked: bool

class TokenPasswordResetSchema(CamelModel):
    token: str
    new_password: str
    confirm_password: str