"""
AetherAgent — Core agent loop with commitment production.

The agent:
1. Observes open intents (or receives a direct goal)
2. Reasons (pluggable LLM or rule-based)
3. Selects + executes tools / actions
4. Emits a DecisionCommitment
5. Updates memory + intent status
"""

from __future__ import annotations

import hashlib
import time
from typing import Any, Callable, Optional

from .commitment import DecisionCommitment, ActionRecord, CommitmentChain
from .intent import Intent, IntentGraph, IntentStatus
from .wallet import AgentWallet
from .memory import EpisodicMemory
from .registry import AgentRegistry, AgentProfile


ReasonerFn = Callable[[str, dict[str, Any]], tuple[str, list[dict]]]


class AetherAgent:
    def __init__(
        self,
        agent_id: str,
        display_name: str,
        capabilities: list[str],
        wallet: Optional[AgentWallet] = None,
        memory: Optional[EpisodicMemory] = None,
        registry: Optional[AgentRegistry] = None,
        reasoner: Optional[ReasonerFn] = None,
    ):
        self.agent_id = agent_id
        self.display_name = display_name
        self.capabilities = set(capabilities)
        self.wallet = wallet or AgentWallet()
        self.memory = memory or EpisodicMemory(agent_id)
        self.registry = registry
        self.reasoner = reasoner or self._default_reasoner
        self.chain = CommitmentChain(agent_id=agent_id)
        self._tools: dict[str, Callable] = {}

        # Self-register if registry present
        if self.registry:
            profile = AgentProfile(
                agent_id=agent_id,
                display_name=display_name,
                capabilities=self.capabilities,
                pubkey=self.wallet.address,
            )
            self.registry.register(profile)

    def register_tool(self, name: str, fn: Callable) -> None:
        self._tools[name] = fn
        self.capabilities.add(f"tool:{name}")

    def _default_reasoner(self, goal: str, context: dict[str, Any]) -> tuple[str, list[dict]]:
        """
        Placeholder reasoner. In production plug in an LLM.
        Returns (reasoning_summary, list of planned actions).
        """
        reasoning = (
            f"Goal received: {goal}. "
            f"Available tools: {list(self._tools.keys())}. "
            f"Selecting best effort path based on capability match."
        )
        # Very simple heuristic: if a tool name appears in the goal, call it
        actions = []
        for tool_name in self._tools:
            if tool_name.lower() in goal.lower():
                actions.append({"name": tool_name, "args": {"query": goal}})
        if not actions and self._tools:
            # fallback: call first tool with the goal
            first = next(iter(self._tools))
            actions.append({"name": first, "args": {"query": goal}})
        return reasoning, actions

    def _hash_reasoning(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    def decide(
        self,
        goal: str,
        intent: Optional[Intent] = None,
        context: Optional[dict] = None,
    ) -> DecisionCommitment:
        context = context or {}
        if intent:
            context["intent_id"] = intent.id
            context["intent_goal"] = intent.goal

        # Pull recent memory for context
        recent = self.memory.recent(5)
        context["recent_episodes"] = [
            {"goal": e.goal, "summary": e.summary} for e in recent
        ]

        reasoning, planned = self.reasoner(goal, context)
        reasoning_hash = self._hash_reasoning(reasoning)

        action_records: list[ActionRecord] = []
        for plan in planned:
            name = plan["name"]
            args = plan.get("args", {})
            if name not in self._tools:
                action_records.append(
                    ActionRecord(name=name, args=args, result_hash="tool_missing")
                )
                continue
            try:
                result = self._tools[name](**args)
                result_str = str(result)
                result_hash = hashlib.sha256(result_str.encode()).hexdigest()[:16]
                action_records.append(
                    ActionRecord(name=name, args=args, result_hash=result_hash)
                )
            except Exception as exc:
                action_records.append(
                    ActionRecord(
                        name=name,
                        args=args,
                        result_hash=f"error:{type(exc).__name__}",
                    )
                )

        commitment = DecisionCommitment(
            agent_id=self.agent_id,
            intent_id=intent.id if intent else None,
            goal_summary=goal[:256],
            reasoning_hash=reasoning_hash,
            actions=action_records,
        )
        self.chain.append(commitment)

        # Persist episode
        self.memory.add(
            goal=goal,
            summary=reasoning[:500],
            intent_id=intent.id if intent else None,
            commitment_hash=commitment.commitment_hash,
            tags=list(self.capabilities)[:5],
            importance=0.6 if intent else 0.4,
        )

        return commitment

    def work_on_intent(self, graph: IntentGraph, intent_id: str) -> DecisionCommitment:
        intent = graph.get(intent_id)
        if not intent:
            raise KeyError(intent_id)
        graph.claim(intent_id, self.agent_id, self.capabilities)
        graph.mark_progress(intent_id, self.agent_id)
        commitment = self.decide(goal=intent.goal, intent=intent)
        graph.complete(intent_id, self.agent_id, commitment.commitment_hash)
        if self.registry:
            self.registry.update_reputation(self.agent_id, +0.02)
        return commitment

    def heartbeat(self) -> None:
        if self.registry:
            self.registry.heartbeat(self.agent_id)
