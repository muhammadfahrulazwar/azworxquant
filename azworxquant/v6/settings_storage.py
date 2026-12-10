"""Atomic settings updates within one terminal process (no cross-process ownership claim)."""
import json
from math import isfinite
import os
from pathlib import Path
import tempfile
from threading import RLock
from typing import Any, Callable


class SettingsPersistError(Exception):
    """A settings write could not be committed."""


class SettingsReadError(SettingsPersistError):
    """The previous settings object could not be read safely."""


_LOCK = RLock()
SettingsObject = dict[str, Any]


def _unique_object(pairs: list[tuple[str, Any]]) -> SettingsObject:
    result: SettingsObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate settings key")
        result[key] = value
    return result


def _finite_float(token: str) -> float:
    value = float(token)
    if not isfinite(value):
        raise ValueError("nonfinite settings number")
    return value


def _reject_constant(token: str) -> Any:
    raise ValueError("nonstandard settings number")


def read_settings(path: Path) -> SettingsObject:
    """Read a complete settings object; only a missing file means defaults."""
    with _LOCK:
        try:
            try:
                data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object,
                                  parse_float=_finite_float, parse_constant=_reject_constant)
            except FileNotFoundError:
                data = {}
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except (OSError, ValueError):
            raise SettingsReadError("settings_read_failed") from None


def mutate_settings(path: Path, transform: Callable[[SettingsObject], SettingsObject | None]) -> bool:
    """Serialize read/modify/replace; None means no write. Never replace corrupt input."""
    with _LOCK:
        data = read_settings(path)
        replacement = transform(data)
        if replacement is None:
            return False
        temp = None
        try:
            if not isinstance(replacement, dict):
                raise TypeError("expected settings object")
            body = json.dumps(replacement, indent=2, allow_nan=False)
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=path.parent, prefix=".trading_settings.", suffix=".tmp", delete=False,
            ) as handle:
                temp = Path(handle.name)
                handle.write(body)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, path)
            temp = None
            return True
        except (OSError, ValueError, TypeError):
            raise SettingsPersistError("settings_persist_failed") from None
        finally:
            if temp is not None:
                try:
                    temp.unlink(missing_ok=True)
                except OSError:
                    # Preserve the original error; temp contains caller-sanitized data.
                    pass
