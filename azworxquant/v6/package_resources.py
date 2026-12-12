"""Immutable, explicitly allowlisted synthetic resources (not admission receipts)."""
from pathlib import Path

_RESOURCE_NAMES = frozenset({
    "ai_gateway.example.json",
    "macro_development_v1.json",
    "synthetic_xauusd_mission01.csv",
    "synthetic_xauusd_ticks.csv",
    "strategy_lab_v1.json",
    "research_aligned_v2.json",
})


def bundled_resource(name: str) -> Path:
    """Resolve only shipped immutable resources; never resolve workspace paths."""
    if name not in _RESOURCE_NAMES:
        raise ValueError("unknown bundled resource")
    return Path(__file__).with_name("resources") / name
