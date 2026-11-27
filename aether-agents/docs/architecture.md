# Architecture

## Overview

Aether Agents is deliberately layered:

```
┌─────────────────────────────────────────────┐
│                 CLI / Examples              │
├─────────────────────────────────────────────┤
│                 AetherAgent                 │
│  (reason → act → commit → remember)         │
├────────────┬────────────┬───────────────────┤
│  Intent    │ Commitment │   Memory          │
│  Graph     │  Chain     │   (episodic)      │
├────────────┼────────────┼───────────────────┤
│  Registry  │  Wallet    │   Tools           │
└────────────┴────────────┴───────────────────┘
```

## Commitment design

The commitment is intentionally compact and deterministic.

- `reasoning_hash` is a hash of the (possibly private) reasoning text.
- Actions are ordered and each carries a result hash.
- Previous commitment creates a hash chain per agent.

This allows:

- Efficient on-chain storage of the root hash
- Offline verification of the full chain
- Selective disclosure (publish reasoning only when challenged)

## Intent lifecycle

```
OPEN → CLAIMED → IN_PROGRESS → COMPLETED → SETTLED
                 ↘ FAILED
                 ↘ CANCELLED
```

Parents cannot reach COMPLETED while any child is still open or in progress.

## Wallet boundary

The agent never holds a raw private key.  
All signing requests pass through `AgentWallet`, which enforces:

- Per-transaction lamport limits
- Daily spend caps
- Optional program allow-lists

This is the minimum viable policy surface for safer autonomous spending.

## Future on-chain component

Planned Anchor program responsibilities:

1. Agent profile registration (capabilities + pubkey)
2. Intent posting + escrow
3. Commitment root anchoring
4. Settlement release on successful verification

The Python runtime already emits the exact structures the program will consume.
