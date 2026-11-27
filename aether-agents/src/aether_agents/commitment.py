"""
DecisionCommitment — Cryptographic binding of an agent's reasoning to an action.

The commitment is a SHA-256 hash over a canonical serialization of:
  - agent_id
  - timestamp
  - goal / intent_id
  - reasoning_summary (or full trace hash)
  - chosen_action
  - tool_calls (ordered)
  - previous_commitment (for chain linking)

This allows later verification that the agent actually followed a claimed
decision path without revealing the full private reasoning if desired.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import json
from pydantic import BaseModel, Field


def _canonical_json(obj: Any) -> bytes:
    """Deterministic JSON serialization for hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()


class ActionRecord(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)
    result_hash: Optional[str] = None  # hash of tool output if available


class DecisionCommitment(BaseModel):
    """Immutable commitment object produced after each decision cycle."""

    agent_id: str
    intent_id: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)
    goal_summary: str
    reasoning_hash: str  # hash of the (possibly private) reasoning trace
    actions: list[ActionRecord] = Field(default_factory=list)
    previous_commitment: Optional[str] = None
    commitment_hash: str = ""

    def compute_hash(self) -> str:
        payload = {
            "agent_id": self.agent_id,
            "intent_id": self.intent_id,
            "timestamp": self.timestamp,
            "goal_summary": self.goal_summary,
            "reasoning_hash": self.reasoning_hash,
            "actions": [a.model_dump() for a in self.actions],
            "previous_commitment": self.previous_commitment,
        }
        digest = hashlib.sha256(_canonical_json(payload)).hexdigest()
        return digest

    def seal(self) -> "DecisionCommitment":
        """Compute and freeze the commitment hash."""
        self.commitment_hash = self.compute_hash()
        return self

    def verify(self) -> bool:
        """Recompute and check integrity."""
        expected = self.compute_hash()
        return expected == self.commitment_hash

    def to_onchain_bytes(self) -> bytes:
        """Compact representation suitable for storing in a Solana account or memo."""
        # 32-byte commitment + truncated metadata
        return bytes.fromhex(self.commitment_hash) + _canonical_json(
            {
                "agent": self.agent_id[:32],
                "intent": (self.intent_id or "")[:32],
                "ts": int(self.timestamp),
            }
        )[:128]


@dataclass
class CommitmentChain:
    """Linked list of commitments for a single agent session / intent."""

    agent_id: str
    commitments: list[DecisionCommitment] = field(default_factory=list)

    def append(self, commitment: DecisionCommitment) -> None:
        if self.commitments:
            commitment.previous_commitment = self.commitments[-1].commitment_hash
        commitment.seal()
        if not commitment.verify():
            raise ValueError("Commitment failed self-verification")
        self.commitments.append(commitment)

    def head(self) -> Optional[str]:
        return self.commitments[-1].commitment_hash if self.commitments else None

    def verify_chain(self) -> bool:
        prev = None
        for c in self.commitments:
            if not c.verify():
                return False
            if c.previous_commitment != prev:
                return False
            prev = c.commitment_hash
        return True
