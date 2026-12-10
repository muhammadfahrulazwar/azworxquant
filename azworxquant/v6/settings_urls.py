"""Syntax and credential checks for saved endpoint settings, not network authorization."""
import re
from urllib.parse import urlparse, urlsplit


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


def validate_ai_base_url(url: str, *, allow_empty: bool = False) -> str:
    """Match the saved AI base URL syntax to the existing gateway path boundary.

    This is not origin approval and must not substitute for gateway authorization.
    """
    val = validate_http_url(url, allow_empty=allow_empty)
    if not val:
        return val
    path = urlsplit(val).path
    if (len(val) > 512 or not val.isascii() or any(c in val for c in "? #@%\\")
            or (path and not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+", path.rstrip("/")))):
        raise ValueError("Invalid HTTP(S) URL")
    return val
