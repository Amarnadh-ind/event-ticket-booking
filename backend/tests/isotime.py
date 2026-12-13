from datetime import datetime


def parse_iso(value: str) -> datetime:
    """Parse an API timestamp on every supported Python.

    The API emits UTC as a trailing "Z" (valid ISO 8601), which
    datetime.fromisoformat only accepts from Python 3.11 onwards.
    """
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
