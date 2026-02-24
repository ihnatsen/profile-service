from pydantic import BaseModel, ConfigDict, EmailStr


def to_camel(string: str) -> str:
    parts = string.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class ForgotPasswordSchema(CamelModel):
    email: EmailStr

class ConfirmPasswordSchema(CamelModel):
    email: EmailStr
    code: str
    new_password: str

class UserProfileInfo(CamelModel):
    email: str
    type: str
    is_blocked: bool