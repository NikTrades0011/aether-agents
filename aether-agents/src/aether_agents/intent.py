"""
Intent Graph — Declarative multi-agent task coordination.

An Intent is a high-level goal that can be decomposed into sub-intents.
Agents claim, execute, and settle intents. Settlement can involve
on-chain escrow release based on successful DecisionCommitments.
"""

from __future__ import annotations

import time
import uuid
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class IntentStatus(str, Enum):
    OPEN = "open"
    CLAIMED = "claimed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SETTLED = "settled"


class Intent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    parent_id: Optional[str] = None
    creator: str  # agent_id or human pubkey
    goal: str
    description: str = ""
    required_capabilities: list[str] = Field(default_factory=list)
    reward_lamports: int = 0
    deadline_ts: Optional[float] = None
    status: IntentStatus = IntentStatus.OPEN
    claimed_by: Optional[str] = None
    commitment_root: Optional[str] = None  # final decision commitment hash
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)

    def is_expired(self) -> bool:
        if self.deadline_ts is None:
            return False
        return time.time() > self.deadline_ts

    def can_be_claimed_by(self, agent_id: str, capabilities: set[str]) -> bool:
        if self.status != IntentStatus.OPEN:
            return False
        if self.is_expired():
            return False
        needed = set(self.required_capabilities)
        return needed.issubset(capabilities)


class IntentGraph(BaseModel):
    """
    Directed acyclic graph of intents.
    Root intents have parent_id=None. Children must complete before
    a parent can be marked COMPLETED.
    """

    intents: dict[str, Intent] = Field(default_factory=dict)

    def add(self, intent: Intent) -> Intent:
        if intent.parent_id and intent.parent_id not in self.intents:
            raise ValueError(f"Parent intent {intent.parent_id} does not exist")
        self.intents[intent.id] = intent
        return intent

    def get(self, intent_id: str) -> Optional[Intent]:
        return self.intents.get(intent_id)

    def children(self, intent_id: str) -> list[Intent]:
        return [i for i in self.intents.values() if i.parent_id == intent_id]

    def claim(self, intent_id: str, agent_id: str, capabilities: set[str]) -> Intent:
        intent = self.intents.get(intent_id)
        if not intent:
            raise KeyError(f"Intent {intent_id} not found")
        if not intent.can_be_claimed_by(agent_id, capabilities):
            raise PermissionError("Agent cannot claim this intent")
        intent.status = IntentStatus.CLAIMED
        intent.claimed_by = agent_id
        intent.updated_at = time.time()
        return intent

    def mark_progress(self, intent_id: str, agent_id: str) -> Intent:
        intent = self._require_claimed(intent_id, agent_id)
        intent.status = IntentStatus.IN_PROGRESS
        intent.updated_at = time.time()
        return intent

    def complete(
        self, intent_id: str, agent_id: str, commitment_hash: str
    ) -> Intent:
        intent = self._require_claimed(intent_id, agent_id)
        # Ensure all children are settled/completed
        for child in self.children(intent_id):
            if child.status not in (IntentStatus.COMPLETED, IntentStatus.SETTLED):
                raise RuntimeError(
                    f"Child intent {child.id} still in status {child.status}"
                )
        intent.status = IntentStatus.COMPLETED
        intent.commitment_root = commitment_hash
        intent.updated_at = time.time()
        return intent

    def fail(self, intent_id: str, agent_id: str, reason: str = "") -> Intent:
        intent = self._require_claimed(intent_id, agent_id)
        intent.status = IntentStatus.FAILED
        intent.metadata["fail_reason"] = reason
        intent.updated_at = time.time()
        return intent

    def _require_claimed(self, intent_id: str, agent_id: str) -> Intent:
        intent = self.intents.get(intent_id)
        if not intent:
            raise KeyError(f"Intent {intent_id} not found")
        if intent.claimed_by != agent_id:
            raise PermissionError("Only the claiming agent can update this intent")
        if intent.status not in (IntentStatus.CLAIMED, IntentStatus.IN_PROGRESS):
            raise RuntimeError(f"Intent is in terminal or invalid state: {intent.status}")
        return intent

    def open_intents(self) -> list[Intent]:
        return [i for i in self.intents.values() if i.status == IntentStatus.OPEN]

    def agent_workload(self, agent_id: str) -> list[Intent]:
        return [
            i
            for i in self.intents.values()
            if i.claimed_by == agent_id
            and i.status in (IntentStatus.CLAIMED, IntentStatus.IN_PROGRESS)
        ]
