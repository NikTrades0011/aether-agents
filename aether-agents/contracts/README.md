# On-chain program (planned)

This directory will hold the Anchor program that mirrors core Aether concepts on Solana:

- Agent registry (PDA per agent)
- Intent accounts + escrow
- Commitment root storage
- Simple settlement logic

Until the program is implemented, the Python runtime is fully functional for local multi-agent experiments and produces commitment data ready for later on-chain anchoring.

No program binary or IDL is included in this initial release to keep the repository focused on the original off-chain runtime.
