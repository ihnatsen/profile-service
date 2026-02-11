from enum import StrEnum


class MessageAction(StrEnum):
    SUPPRESS = "SUPPRESS"


class AuthFlow(StrEnum):
    USER_PASSWORD_AUTH = "USER_PASSWORD_AUTH"


class ChallengeName(StrEnum):
    NEW_PASSWORD_REQUIRED = "NEW_PASSWORD_REQUIRED"


class UserErrorCode(StrEnum):
    USERNAME_EXISTS = "UsernameExistsException"
    USER_NOT_AUTHORIZED = "NotAuthorizedException"
    USER_NOT_FOUND = "UserNotFoundException"
