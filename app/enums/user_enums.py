from enum import Enum


class MessageAction(Enum):
    SUPPRESS = "SUPPRESS"


class AuthFlow(Enum):
    USER_PASSWORD_AUTH = "USER_PASSWORD_AUTH"


class ChallengeName(Enum):
    NEW_PASSWORD_REQUIRED = "NEW_PASSWORD_REQUIRED"


class UserErrorCode(Enum):
    USERNAME_EXISTS = "UsernameExistsException"
    USER_NOT_AUTHORIZED = "NotAuthorizedException"
    USER_NOT_FOUND = "UserNotFoundException"
