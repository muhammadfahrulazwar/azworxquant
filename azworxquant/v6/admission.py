"""Fail closed for external market data until a reviewed engine is selected."""

def require_research_source(kind: str) -> None:
    if kind == "authorized-historical":
        raise ValueError("external-input security gate is unresolved for Nautilus RC10")
    if kind not in {"synthetic-fixture", "synthetic-vendor"}:
        raise ValueError("explicit supported dataset classification required")
