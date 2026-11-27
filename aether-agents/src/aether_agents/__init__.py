"""
Aether Agents — Sovereign AI agent runtime with verifiable decision commitments.

Agents maintain cryptographic commitments of their reasoning + actions,
coordinate through on-chain intent graphs, and settle multi-agent work
via lightweight escrow on Solana.
"""

from .agent import AetherAgent
from .intent import Intent, IntentGraph, IntentStatus
from .commitment import DecisionCommitment
from .wallet import AgentWallet
from .registry import AgentRegistry
from .memory import EpisodicMemory

__version__ = "0.1.0"
__all__ = [
    "AetherAgent",
    "Intent",
    "IntentGraph",
    "IntentStatus",
    "DecisionCommitment",
    "AgentWallet",
    "AgentRegistry",
    "EpisodicMemory",
]
