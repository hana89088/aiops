"""
core/schemas.py — FCI OpsPilot Data Contracts
⚠️ SCHEMA LOCK: Không đổi file này mà không announce team. Last locked: 2026-07-22
Owner: Người B
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Literal
from datetime import datetime
import hashlib
import json


# ─── Parsed Ticket ──────────────────────────────────────────────────────────

@dataclass
class Region:
    region: str                 # e.g. "VHHL1", "HCM02"
    source_nodes: List[str]     # e.g. ["172.22.6.10", "172.22.6.11"]
    gateway: str                # e.g. "172.22.6.1"
    destination: str            # e.g. "10.102.62.93"
    nat_ip: str                 # e.g. "172.22.126.4"


@dataclass
class ParsedTicket:
    ticket_id: str              # e.g. "CTM-40422"
    summary: str
    regions: List[Region]
    allowed_cidrs: List[str]    # e.g. ["172.22.6.0/24", "172.18.5.0/24"]
    requested_action: str       # e.g. "connectivity_check"
    raw_description: str = ""


# ─── Action Plan ─────────────────────────────────────────────────────────────

RiskLevel = Literal["low", "medium", "high", "critical"]
ExecutionMode = Literal["readonly", "dry_run", "mock"]
StepType = Literal["readonly_check", "mutation_check", "evidence_capture"]


@dataclass
class ActionPlanStep:
    id: str                     # e.g. "S001"
    type: StepType
    target: str                 # IP address
    command: str                # Shell command
    expected_evidence: str      # Human-readable expected output description


@dataclass
class ActionPlan:
    run_id: str
    ticket_id: str
    risk_level: RiskLevel
    execution_mode: ExecutionMode
    steps: List[ActionPlanStep]
    action_plan_hash: str = ""
    case_references: List[str] = field(default_factory=list)  # case_ids từ Case Memory

    def compute_hash(self) -> str:
        """Tính sha256 hash của plan để bind với approval."""
        plan_str = json.dumps({
            "run_id": self.run_id,
            "ticket_id": self.ticket_id,
            "risk_level": self.risk_level,
            "steps": [{"id": s.id, "command": s.command, "target": s.target} for s in self.steps]
        }, sort_keys=True)
        return "sha256:" + hashlib.sha256(plan_str.encode()).hexdigest()[:16]


# ─── Approval Request ────────────────────────────────────────────────────────

ApprovalStatus = Literal["pending", "approved", "dry_run", "rejected", "expired"]


@dataclass
class ApprovalRequest:
    approval_id: str
    ticket_id: str
    run_id: str
    risk_level: RiskLevel
    requested_by: str
    approved_by: Optional[str]
    action_plan_hash: str
    expires_at: str             # ISO datetime string
    status: ApprovalStatus = "pending"
    notes: str = ""


# ─── Evidence ────────────────────────────────────────────────────────────────

EvidenceStatus = Literal["ok", "error", "partial", "masked"]


@dataclass
class Evidence:
    evidence_id: str            # e.g. "E001", "E002"
    run_id: str
    ticket_id: str
    source: Literal["linux_jump", "windows_cdp", "jira", "mock"]
    command: str
    status: EvidenceStatus
    raw_ref: str                # Path to raw output file
    summary: str                # Human-readable summary
    masked: bool = True
    duration_ms: int = 0


# ─── Closeout Decision ───────────────────────────────────────────────────────

CloseoutStatus = Literal["done", "need_review", "blocked", "rejected"]


@dataclass
class CloseoutDecision:
    ticket_id: str
    run_id: str
    decision: CloseoutStatus
    evidence_ids: List[str]
    operator_approval_id: Optional[str]
    summary: str
    block_reason: Optional[str] = None  # Lý do blocked/rejected
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")


# ─── Case Memory Record ──────────────────────────────────────────────────────

@dataclass
class CaseRecord:
    case_id: str                # e.g. "CASE-20260721-CTM40422"
    ticket_id: str
    category: str               # e.g. "NETWORK_NAT_CONNECTIVITY"
    signature: dict             # summary, source_regions, target_service, destination_ips
    resolution_experience: dict # effective_commands, root_cause, evidence_keys, outcome, feedback
    indexed_at: str             # ISO datetime
