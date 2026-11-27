"""
AgentWallet — Controlled key management and transaction signing surface.

Keys never leave the wallet boundary. Agents only request intents;
the wallet evaluates policy and signs if allowed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Optional

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.message import Message
from solders.hash import Hash
from solders.system_program import transfer, TransferParams
from solders.instruction import Instruction
import base58


@dataclass
class SpendPolicy:
    """Simple policy limits. Extend for production use."""

    max_lamports_per_tx: int = 50_000_000  # 0.05 SOL
    max_lamports_per_day: int = 500_000_000  # 0.5 SOL
    allowed_programs: set[str] = field(default_factory=set)
    require_commitment: bool = True


class AgentWallet:
    def __init__(
        self,
        keypair: Optional[Keypair] = None,
        policy: Optional[SpendPolicy] = None,
        rpc_url: str = "https://api.devnet.solana.com",
    ):
        if keypair is None:
            # Generate ephemeral for demo / testing
            keypair = Keypair()
        self._keypair = keypair
        self.pubkey = keypair.pubkey()
        self.policy = policy or SpendPolicy()
        self.rpc_url = rpc_url
        self._daily_spent: int = 0

    @classmethod
    def from_secret(cls, secret: str | bytes, **kwargs) -> "AgentWallet":
        if isinstance(secret, str):
            secret = base58.b58decode(secret)
        kp = Keypair.from_bytes(secret)
        return cls(keypair=kp, **kwargs)

    @classmethod
    def from_env(cls, env_var: str = "AETHER_AGENT_SECRET", **kwargs) -> "AgentWallet":
        raw = os.environ.get(env_var)
        if not raw:
            raise RuntimeError(f"Environment variable {env_var} not set")
        return cls.from_secret(raw, **kwargs)

    @property
    def address(self) -> str:
        return str(self.pubkey)

    def evaluate_policy(self, lamports: int, program_ids: list[str] | None = None) -> bool:
        if lamports > self.policy.max_lamports_per_tx:
            return False
        if self._daily_spent + lamports > self.policy.max_lamports_per_day:
            return False
        if self.policy.allowed_programs and program_ids:
            for pid in program_ids:
                if pid not in self.policy.allowed_programs:
                    return False
        return True

    def sign_message(self, message: bytes) -> bytes:
        """Sign arbitrary bytes (e.g. commitment or off-chain auth)."""
        return bytes(self._keypair.sign_message(message))

    def create_transfer_ix(
        self, to: str | Pubkey, lamports: int
    ) -> Instruction:
        to_pk = Pubkey.from_string(to) if isinstance(to, str) else to
        if not self.evaluate_policy(lamports):
            raise PermissionError("Transfer rejected by spend policy")
        return transfer(
            TransferParams(
                from_pubkey=self.pubkey,
                to_pubkey=to_pk,
                lamports=lamports,
            )
        )

    def build_and_sign(
        self,
        instructions: list[Instruction],
        recent_blockhash: Hash,
        fee_payer: Optional[Pubkey] = None,
    ) -> Transaction:
        """Build a signed transaction. Does not submit."""
        fee_payer = fee_payer or self.pubkey
        msg = Message.new_with_blockhash(instructions, fee_payer, recent_blockhash)
        tx = Transaction.new_unsigned(msg)
        tx.sign([self._keypair], recent_blockhash)
        return tx

    def record_spend(self, lamports: int) -> None:
        self._daily_spent += lamports

    def reset_daily(self) -> None:
        self._daily_spent = 0
