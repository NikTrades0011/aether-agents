"""
EpisodicMemory — Lightweight persistent memory for agents.

Stores episodes (goal, actions, outcome, commitment) with optional
vector-free keyword + recency retrieval. Designed to stay simple and
auditable rather than pulling in heavy embedding dependencies.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Optional
from pathlib import Path
import json


@dataclass
class Episode:
    id: str
    agent_id: str
    intent_id: Optional[str]
    goal: str
    summary: str
    commitment_hash: Optional[str]
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    importance: float = 0.5  # 0–1, higher = more likely retained


class EpisodicMemory:
    def __init__(self, agent_id: str, storage_path: Optional[Path] = None):
        self.agent_id = agent_id
        self.storage_path = storage_path
        self._episodes: list[Episode] = []
        if storage_path and storage_path.exists():
            self._load()

    def add(
        self,
        goal: str,
        summary: str,
        intent_id: Optional[str] = None,
        commitment_hash: Optional[str] = None,
        tags: Optional[list[str]] = None,
        importance: float = 0.5,
        metadata: Optional[dict] = None,
    ) -> Episode:
        ep = Episode(
            id=f"ep_{int(time.time() * 1000)}_{len(self._episodes)}",
            agent_id=self.agent_id,
            intent_id=intent_id,
            goal=goal,
            summary=summary,
            commitment_hash=commitment_hash,
            tags=tags or [],
            metadata=metadata or {},
            importance=max(0.0, min(1.0, importance)),
        )
        self._episodes.append(ep)
        self._maybe_persist()
        return ep

    def recent(self, n: int = 10) -> list[Episode]:
        return sorted(self._episodes, key=lambda e: e.created_at, reverse=True)[:n]

    def search(self, query: str, limit: int = 5) -> list[Episode]:
        """Simple keyword + importance ranking. No embeddings required."""
        q = query.lower().split()
        scored = []
        for ep in self._episodes:
            text = f"{ep.goal} {ep.summary} {' '.join(ep.tags)}".lower()
            hits = sum(1 for term in q if term in text)
            if hits == 0:
                continue
            score = hits * 0.6 + ep.importance * 0.4
            # mild recency boost
            age_hours = (time.time() - ep.created_at) / 3600
            score *= max(0.3, 1.0 - age_hours / (24 * 14))  # decay over 2 weeks
            scored.append((score, ep))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [ep for _, ep in scored[:limit]]

    def by_intent(self, intent_id: str) -> list[Episode]:
        return [e for e in self._episodes if e.intent_id == intent_id]

    def _maybe_persist(self) -> None:
        if not self.storage_path:
            return
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = [
            {
                "id": e.id,
                "agent_id": e.agent_id,
                "intent_id": e.intent_id,
                "goal": e.goal,
                "summary": e.summary,
                "commitment_hash": e.commitment_hash,
                "tags": e.tags,
                "metadata": e.metadata,
                "created_at": e.created_at,
                "importance": e.importance,
            }
            for e in self._episodes
        ]
        self.storage_path.write_text(json.dumps(data, indent=2, default=str))

    def _load(self) -> None:
        if not self.storage_path or not self.storage_path.exists():
            return
        raw = json.loads(self.storage_path.read_text())
        self._episodes = [
            Episode(
                id=item["id"],
                agent_id=item["agent_id"],
                intent_id=item.get("intent_id"),
                goal=item["goal"],
                summary=item["summary"],
                commitment_hash=item.get("commitment_hash"),
                tags=item.get("tags", []),
                metadata=item.get("metadata", {}),
                created_at=item.get("created_at", time.time()),
                importance=item.get("importance", 0.5),
            )
            for item in raw
        ]
