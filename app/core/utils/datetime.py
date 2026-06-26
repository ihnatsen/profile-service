from datetime import UTC, datetime, timedelta


def blocked_until(seconds: int) -> str:
    return (
        (datetime.now(UTC) + timedelta(seconds=seconds))
        .isoformat()
        .replace(
            "+00:00",
            "Z",
        )
    )
