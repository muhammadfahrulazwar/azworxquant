"""Local-only D07 recovery: validated replacement, preserved original, explicit restart."""
from hashlib import sha256
import json
import re
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from azworxquant.v6.settings_storage import MAX_SETTINGS_BYTES, SettingsReadError, read_settings
from azworxquant.v6.terminal_jobs import acquire_workspace_owner, controlled_root, safe_file
from azworxquant.v6.terminal_trading import (
    RISK_CEILINGS, _SECRET_KEYS, _load_operational_settings, _load_settings,
    _validate_operational_settings, clamp_risk, load_risk,
)

SETTINGS = "trading_settings.json"
CANDIDATE = "trading_settings.recovery.json"
BACKUP = "trading_settings.recovery-original.json"
MARKER = ".settings-recovery-required.json"

RECOVERY_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AZWORXQUANT — Settings recovery</title></head><body>
<main><h1>Settings recovery — read-only</h1>
<p>Operations are disabled. No research workers, connectors, or paper engine have been started.</p>
<p>Original settings must be preserved. Projected limits are diagnostic only.</p>
<p>Stop this terminal. Prepare a validated, credential-free replacement file named
<code>trading_settings.recovery.json</code> in the workspace with every risk limit explicitly specified.
Run the terminal CLI with <code>--workspace &lt;workspace&gt; --recover-settings</code>.
An interrupted repair may be resumed only by repeating the explicit local repair with the same
validated replacement and verified original backup. Keep the backup private and restart explicitly
after successful recovery.</p>
<pre id="recovery-status" role="status">Authentication required for diagnostic limits.</pre>
</main><script src="/assets/settings-recovery.js"></script></body></html>"""

RECOVERY_JS = """'use strict';
(async () => {
  const status = document.getElementById('recovery-status');
  const token = location.hash.slice(1);
  if (token) history.replaceState(null, '', location.pathname);
  try {
    if (token) {
      const login = await fetch('/api/v1/session', {method: 'POST', credentials: 'same-origin',
        headers: {'Content-Type': 'application/json', 'X-AQ-Local': '1'}, body: JSON.stringify({token})});
      if (!login.ok) throw new Error();
    }
    const response = await fetch('/api/v1/settings-recovery', {credentials: 'same-origin'});
    if (!response.ok) throw new Error();
    status.textContent = JSON.stringify(await response.json(), null, 2);
  } catch (_) { status.textContent = 'Recovery is active; diagnostic authentication unavailable.'; }
})();
"""


def recovery_status(path: Path) -> dict:
    """Only sanitized status and the diagnostic projection, or an empty healthy marker."""
    try:
        _load_operational_settings(path)
    except ValueError as exc:
        reason = str(exc)
        if reason not in {"settings_read_failed", "invalid persisted settings endpoint",
                          "invalid persisted settings fields"}:
            reason = "settings_read_failed"
        return {
            "status": "recovery_read_only", "reason": reason,
            "projected_limits": _load_settings(path)["risk"],
            "authorization": False, "restart_required": True,
            "external_inference": False, "recovery": "local_cli",
        }
    return {}


def settings_identity(root: Path) -> str | None:
    """Fingerprint a bounded regular file; absent is distinct from unsafe."""
    path = root / SETTINGS
    try:
        path.lstat()
    except FileNotFoundError:
        return None
    path = safe_file(root, SETTINGS, limit=MAX_SETTINGS_BYTES)
    return sha256(path.read_bytes()).hexdigest()


def _marker_identity(root: Path) -> str | None:
    path = safe_file(root, MARKER, limit=4096)
    marker = read_settings(path)
    value = marker.get("sha256")
    if (set(marker) != {"schema", "sha256"} or type(marker.get("schema")) is not int
            or marker["schema"] != 1
            or (value is not None and (not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value)))):
        raise ValueError("invalid recovery marker")
    return value


def startup_recovery_status(root: Path) -> dict:
    """Called under workspace ownership. A local latch survives deletion/restart."""
    marker = root / MARKER
    original = root / SETTINGS
    if marker.exists() or marker.is_symlink():
        # Never clear a latch from an ordinary startup, even if the file is
        # absent or was replaced out of band. Do not project a substituted file.
        try:
            expected = _marker_identity(root)
            same = expected is not None and settings_identity(root) == expected
        except (OSError, ValueError, SettingsReadError):
            same = False
        if same:
            status = recovery_status(original)
            if status:
                return status
        return {
            "status": "recovery_read_only", "reason": "settings_recovery_latched",
            "projected_limits": {}, "authorization": False, "restart_required": True,
            "external_inference": False, "recovery": "local_cli",
        }
    status = recovery_status(original)
    if status:
        try:
            identity = settings_identity(root)
        except (OSError, ValueError):
            identity = None
        # Exclusive, private coordination metadata only. An incomplete marker
        # also blocks startup; never unlink it automatically after an error.
        with os.fdopen(os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w",
                       encoding="ascii") as handle:
            json.dump({"schema": 1, "sha256": identity}, handle)
            handle.flush()
            os.fsync(handle.fileno())
    return status


def recover_settings(directory: Path) -> None:
    """Repair an untrusted regular settings file; never start operational services.

    Cooperating terminals use the same ownership lock. Never overwrite a backup.
    Explicit reruns may resume only from a verified original/backup and candidate.
    This is process-interruption recovery, not a power-loss durability guarantee.
    """
    temporary = None
    try:
        root = controlled_root(directory)
        with acquire_workspace_owner(root):
            if not startup_recovery_status(root):
                raise ValueError()
            original = safe_file(root, SETTINGS, limit=MAX_SETTINGS_BYTES)
            candidate = safe_file(root, CANDIDATE, limit=MAX_SETTINGS_BYTES)
            backup = root / BACKUP
            expected = _marker_identity(root)
            if expected is None:
                raise ValueError()
            current = original.read_bytes()
            before_replace = sha256(current).hexdigest() == expected
            backup_exists = backup.exists() or backup.is_symlink()
            if backup_exists:
                backup = safe_file(root, BACKUP, limit=MAX_SETTINGS_BYTES)
                old_bytes = backup.read_bytes()
                if sha256(old_bytes).hexdigest() != expected:
                    raise ValueError()
                if before_replace and not os.path.samefile(original, backup):
                    raise ValueError()
            elif before_replace:
                old_bytes = current
            else:
                raise ValueError()
            prior_path = backup if backup_exists else original
            raw = read_settings(candidate)
            if any(key in raw for key in _SECRET_KEYS):
                raise ValueError()
            _validate_operational_settings(raw)
            limits = raw.get("risk")
            if not isinstance(limits, dict) or set(limits) != set(RISK_CEILINGS):
                raise ValueError()
            accepted = clamp_risk(limits)
            prior = load_risk(_load_settings(prior_path))
            if any(accepted[key] > prior[key] for key in accepted):
                raise ValueError()
            payload = json.dumps(raw, indent=2, allow_nan=False).encode("utf-8")
            if len(payload) > MAX_SETTINGS_BYTES:
                raise ValueError()
            if not before_replace:
                # Replacement completed but finalization did not. Only the exact
                # validated candidate can complete this explicit repair; merely
                # being a valid settings file is not sufficient.
                if not backup_exists or current != payload:
                    raise ValueError()
                _load_operational_settings(original)
                if backup.read_bytes() != old_bytes or original.read_bytes() != payload:
                    raise ValueError()
                (root / MARKER).unlink()
                return
            with NamedTemporaryFile("wb", dir=root, prefix=".settings-recovery.", suffix=".tmp",
                                    delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            if original.read_bytes() != old_bytes:
                raise ValueError()
            # Hard-link the original to an exclusive backup name before atomic
            # replacement; there is never an intentionally missing settings file.
            if not backup_exists:
                os.link(original, backup)
            if not os.path.samefile(original, backup) or backup.read_bytes() != old_bytes:
                raise ValueError()
            os.replace(temporary, original)
            temporary = None
            # Last step only after verified preservation and atomic replacement.
            _load_operational_settings(original)
            if original.read_bytes() != payload or backup.read_bytes() != old_bytes:
                raise ValueError()
            (root / MARKER).unlink()
    except (OSError, ValueError, TypeError, SettingsReadError, RecursionError):
        raise ValueError("settings_recovery_failed") from None
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
