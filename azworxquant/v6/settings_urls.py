"""Syntax and credential checks for saved endpoint settings, not network authorization."""
from urllib.parse import urlparse


def validate_http_url(url: str, *, allow_empty: bool = False) -> str:
    val = (url or "").strip()
    if not val:
        if allow_empty:
            return ""
        raise ValueError("URL cannot be empty")
    try:
        if any(ord(c) <= 32 or ord(c) == 127 for c in val):
            raise ValueError()
        parsed = urlparse(val)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.port == 0 or parsed.netloc.endswith(":")):
            raise ValueError()
    except ValueError:
        # Never reflect raw URL text (it may contain credentials) or parser errors.
        raise ValueError("Invalid HTTP(S) URL") from None
    return val
