"""Atomic settings updates within one terminal process (no cross-process ownership claim)."""
import json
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


def mutate_settings(path: Path, transform: Callable[[SettingsObject], SettingsObject | None]) -> bool:
    """Serialize read/modify/replace; None means no write. Never replace corrupt input."""
    with _LOCK:
        try:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                data = {}
            if not isinstance(data, dict):
                raise ValueError()
        except (OSError, ValueError):
            raise SettingsReadError("settings_read_failed") from None
        replacement = transform(data)
        if replacement is None:
            return False
        temp = None
        try:
            body = json.dumps(replacement, indent=2)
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
