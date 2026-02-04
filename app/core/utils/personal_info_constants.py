import re


POLISH_CHARS = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
ALLOWED_SEPARATORS = [" ", "-", "'"]


NAME_REGEX = re.compile(r"^[A-Za-z" + POLISH_CHARS + r"][A-Za-z" + POLISH_CHARS + r" \-']*$", re.UNICODE)
PASSPORT_REGEX = re.compile(
    r"^(?:[0-9]{7,20}|(?=[A-Z0-9]{7,20}$)(?=.*[0-9]{3,})(?=.*[A-Z])[A-Z0-9]{7,20})$"
)
BIRTHDATE_REGEX = re.compile(r"^(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[0-2])/([0-9]{4})$")

NAME_MAX_LENGTH = 30
NAME_MIN_LENGTH = 2