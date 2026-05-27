from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BankContactInfo:
    working_hours: dict[str, str]
    address_lines: list[str]
    phone_display: str
    email: str
    google_maps_url: str

    @property
    def phone_digits(self) -> str:
        return "".join(ch for ch in self.phone_display if ch.isdigit())

    @property
    def tel_url(self) -> str:
        # Acceptance criteria specifies triggering the default call action.
        return f"tel:{self.phone_digits}"

    @property
    def mailto_url(self) -> str:
        return f"mailto:{self.email}"


BANK_CONTACT_INFO = BankContactInfo(
    working_hours={
        "monday_friday": "9 am - 8 pm",
        "saturday": "9 am - 4 pm",
        "sunday": "Day off",
    },
    address_lines=[
        "Świętokrzyska 11/21, 00-919",
        "Warsaw, Poland",
    ],
    phone_display="800 802 802",
    email="hello@pretty.com",
    # Predefined URL per acceptance criteria.
    google_maps_url=(
        "https://www.google.com/maps/search/?api=1"
        "&query=%C5%9Awi%C4%99tokrzyska%2011%2F21%2C%2000-919%20Warsaw%2C%20Poland"
    ),
)
