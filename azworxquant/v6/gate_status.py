"""Read-only admission status when no approval or native evidence is supplied."""
from datetime import datetime, timezone

NATIVE_GATE_UTC = datetime.fromisoformat("2026-12-10T10:08:15.108030+07:00").astimezone(timezone.utc)


def native_gate(now=None) -> dict:
    now = now or datetime.now(timezone.utc)
    open_ = now >= NATIVE_GATE_UTC
    return {"gate": "native-rc10-publication-age", "status": "PASS" if open_ else "CLOSED",
            "detail": f"opens {NATIVE_GATE_UTC.isoformat()} (2026-12-10T10:08:15.108030+07:00)"}


def missing_owner_approval() -> dict[str, str]:
    return {"gate": "human-owner-approval", "status": "CLOSED",
            "detail": "no signed approval receipt supplied"}


def missing_native_evidence() -> dict[str, str]:
    return {"gate": "native-rc10-admission-evidence", "status": "CLOSED",
            "detail": "needs --native-evidence and --rc10-python"}


def unconfigured_gates(now: datetime | None = None) -> list[dict[str, str]]:
    return [missing_owner_approval(), native_gate(now), missing_native_evidence()]
