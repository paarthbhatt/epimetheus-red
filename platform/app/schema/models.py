"""Unified findings + evidence schema for Epimetheus Red.

This is the ONE contract every engine adapter emits into. It deliberately
models only what the platform must display, triage, and retest — not the
internals of any individual engine. Adapters map native engine output into
these models; they do not expose engine-specific fields here.
"""
from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class Severity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Engine(str, enum.Enum):
    GUARDIANT = "guardiant"      # code security
    HUNTER = "hunter"            # URL reconnaissance and vulnerability candidates
    ENTROPY = "entropy"          # prompt-injection / LLM interaction
    LEVIATHAN = "leviathan"      # adversarial red-team
    ATREIDES = "atreides"        # MCP / tool authorization
    AGENTYC = "agentyc"          # runtime / observability


class FindingStatus(str, enum.Enum):
    OPEN = "open"
    REPRODUCED = "reproduced"
    FIXED = "fixed"
    REJECTED = "rejected"
    FALSE_POSITIVE = "false_positive"


class Evidence(BaseModel):
    """A verifiable artifact that backs a finding.

    Atreides receipts and Agentyc replay/attestation records are already
    hash-chained; carry that hash here so the platform can prove integrity.
    """
    evidence_id: str
    kind: Literal[
        "reproduction", "receipt", "replay", "trace_replay", "scan_output", "verdict",
        "hardening_delta",
        # Provenance of an engine's conclusion, distinguishing a fact observed
        # against a live target from a policy demonstration with no target:
        "target_verified",     # observed by connecting to a live target
        "policy_evaluation",   # policy demo only; no live target was audited
        # LLM verification of a finding (PLAN-PRECISION.md Phase 1b): a
        # VerifierBackend verdict, hash-chained to the canonical verdict JSON.
        # Additive member — existing persisted kinds remain valid.
        "llm_verification",
    ]
    engine: Engine
    hash: str | None = None           # tamper-evidence digest when the engine provides one
    payload: dict[str, Any] = Field(default_factory=dict)  # the native record
    verified: bool = False            # did the platform verify the hash/signature?


class Finding(BaseModel):
    """One security finding, regardless of which engine produced it."""
    finding_id: str
    engine: Engine
    engine_finding_id: str = ""       # the native id the engine assigned
    severity: Severity
    title: str
    description: str
    affected: list[str] = Field(default_factory=list)  # component/endpoint/agent/tool/file:line
    evidence: list[Evidence] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)  # agent/model/prompt/tool/policy/deployment
    # What kind of evidence backs this finding — the honest provenance of the
    # claim, so a reader (and the report) can tell a verified target observation
    # apart from a policy simulation:
    #   "target_verified"   — the target was actually contacted and its response
    #                         graded; this is a real vulnerability in the target.
    #   "policy_evaluation" — a firewall/policy posture metric computed without
    #                         ever contacting the target; NOT a target vuln.
    #   ""                  — unset / not applicable to this engine.
    evidence_kind: str = ""
    status: FindingStatus = FindingStatus.OPEN
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("severity", mode="before")
    @classmethod
    def _coerce_severity(cls, v: Any) -> Severity:
        if isinstance(v, Severity):
            return v
        return Severity(str(v).lower())


class SecurityNode(BaseModel):
    """A vertex in the security graph.

    v1 keeps this flat; no graph database needed. Edges are encoded in
    `links`, which reference other node `node_id` values.
    """
    node_id: str
    kind: Literal[
        "component", "agent", "tool", "endpoint", "permission", "policy",
        "data", "integration", "model", "engagement",
    ]
    label: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    links: list[str] = Field(default_factory=list)   # node_id of neighbours


class Edge(BaseModel):
    """A directed relationship between two SecurityNode vertices."""
    src: str
    dst: str
    relation: str = "connects"
    attributes: dict[str, Any] = Field(default_factory=dict)
