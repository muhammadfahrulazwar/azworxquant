"""Atomic settings updates within one terminal process (no cross-process ownership claim)."""
import json
from math import isfinite
import os
import stat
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


MAX_SETTINGS_BYTES = 256 * 1024


def _read_text(path: Path) -> str:
    metadata = path.lstat()
    if (not stat.S_ISREG(metadata.st_mode)
            or getattr(metadata, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or metadata.st_size > MAX_SETTINGS_BYTES):
        raise ValueError("unsafe settings file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_SETTINGS_BYTES + 1)
    if len(raw) > MAX_SETTINGS_BYTES:
        raise ValueError("settings file too large")
    return raw.decode("utf-8")


def read_risk_projection(path: Path) -> SettingsObject:
    """Legacy numeric projection only. Never use this object for authorization."""
    with _LOCK:
        try:
            # Preserve individually valid risk fields alongside nonfinite siblings.
            # Duplicate keys are ambiguous, even if they have identical values.
            raw = json.loads(_read_text(path), object_pairs_hook=_unique_object)
            return {"risk": raw.get("risk")} if isinstance(raw, dict) else {}
        except (OSError, ValueError, RecursionError):
            return {}


def read_settings(path: Path) -> SettingsObject:
    """Read a complete settings object; only a missing file means defaults."""
    with _LOCK:
        try:
            try:
                data = json.loads(_read_text(path), object_pairs_hook=_unique_object,
                                  parse_float=_finite_float, parse_constant=_reject_constant)
            except FileNotFoundError:
                data = {}
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except (OSError, ValueError, RecursionError):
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
            if len(body.encode("utf-8")) > MAX_SETTINGS_BYTES:
                raise ValueError("settings file too large")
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
