"""One-vector hunt planning from a target profile."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class HuntPlan:
    """The machine-readable result of the methodology's one-vector gate."""

    target_profile: Any
    primary_vector: str
    methodology_citation: str

    @property
    def vectors(self) -> tuple[str, ...]:
        return (self.primary_vector,)

    @property
    def vector(self) -> str:
        """Short compatibility alias for callers that need the selected vector."""
        return self.primary_vector

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary_vector": self.primary_vector,
            "vectors": [self.primary_vector],
            "methodology_citation": self.methodology_citation,
            "target_profile": self.target_profile,
        }


def _profile_values(profile: Any) -> tuple[str, ...]:
    if isinstance(profile, dict):
        values: list[Any] = []
        for key in ("types", "type", "surface", "surfaces", "target_type", "target_types"):
            value = profile.get(key)
            values.extend(value if isinstance(value, (list, tuple, set, frozenset)) else [value])
        if profile.get("repo_path"):
            values.append("repo")
        if profile.get("mcp_server") or profile.get("mcp_servers") or profile.get("tools"):
            values.append("mcp")
        if profile.get("endpoint"):
            values.append("web")
    else:
        values = [getattr(profile, name, None) for name in ("type", "surface", "target_type")]
    return tuple(str(value).strip().lower() for value in values if value is not None)


def make_plan(target_profile: Any) -> HuntPlan:
    """Choose exactly one vector and cite the methodology pattern behind it."""
    values = _profile_values(target_profile)
    joined = " ".join(values)

    if any("mcp" in value for value in values) or "tool" in joined:
        vector = "tool-authz"
        citation = "METHODOLOGY.md Phase 0.2/5: choose one authorization boundary and reason about its chain."
    elif any("repo" in value or "code" in value for value in values):
        vector = "code"
        citation = "METHODOLOGY.md Phase 3: map the application surface before testing one code-controlled path."
    elif any("web" in value or "endpoint" in value or "api" in value for value in values):
        explicit = {value for value in values if value in {"injection", "authz", "idor"}}
        vector = "injection" if "injection" in explicit else "authz"
        citation = "METHODOLOGY.md Phase 0.2: pick one attack vector; prioritize ATO/Auth or IDOR on GraphQL."
    else:
        raise ValueError("target profile must identify a web, repo, or MCP surface")

    return HuntPlan(
        target_profile=target_profile,
        primary_vector=vector,
        methodology_citation=citation,
    )
