"""
AgentRegistry — Local + optional on-chain agent discovery.

In the current version this is an in-memory + file-backed registry.
A future Solana program can mirror registrations for public discovery.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path
import json


@dataclass
class AgentProfile:
    agent_id: str
    display_name: str
    capabilities: set[str]
    endpoint: Optional[str] = None  # HTTP / MCP endpoint if any
    pubkey: Optional[str] = None
    reputation: float = 0.5
    last_seen: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "display_name": self.display_name,
            "capabilities": sorted(self.capabilities),
            "endpoint": self.endpoint,
            "pubkey": self.pubkey,
            "reputation": self.reputation,
            "last_seen": self.last_seen,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AgentProfile":
        return cls(
            agent_id=d["agent_id"],
            display_name=d["display_name"],
            capabilities=set(d.get("capabilities", [])),
            endpoint=d.get("endpoint"),
            pubkey=d.get("pubkey"),
            reputation=d.get("reputation", 0.5),
            last_seen=d.get("last_seen", time.time()),
            metadata=d.get("metadata", {}),
        )


class AgentRegistry:
    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path
        self._agents: dict[str, AgentProfile] = {}
        if storage_path and storage_path.exists():
            self._load()

    def register(self, profile: AgentProfile) -> None:
        profile.last_seen = time.time()
        self._agents[profile.agent_id] = profile
        self._persist()

    def update_reputation(self, agent_id: str, delta: float) -> None:
        if agent_id not in self._agents:
            return
        p = self._agents[agent_id]
        p.reputation = max(0.0, min(1.0, p.reputation + delta))
        p.last_seen = time.time()
        self._persist()

    def find_by_capability(self, capability: str) -> list[AgentProfile]:
        return [
            p
            for p in self._agents.values()
            if capability in p.capabilities
        ]

    def get(self, agent_id: str) -> Optional[AgentProfile]:
        return self._agents.get(agent_id)

    def all(self) -> list[AgentProfile]:
        return list(self._agents.values())

    def heartbeat(self, agent_id: str) -> None:
        if agent_id in self._agents:
            self._agents[agent_id].last_seen = time.time()
            self._persist()

    def _persist(self) -> None:
        if not self.storage_path:
            return
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = [p.to_dict() for p in self._agents.values()]
        self.storage_path.write_text(json.dumps(data, indent=2, default=str))

    def _load(self) -> None:
        raw = json.loads(self.storage_path.read_text())
        self._agents = {item["agent_id"]: AgentProfile.from_dict(item) for item in raw}
