# Aether Agents

**Sovereign AI agent runtime with verifiable decision commitments and multi-agent intent graphs on Solana.**

Aether Agents lets you build autonomous agents that:

- Produce **cryptographic DecisionCommitments** after every reasoning cycle
- Coordinate work through an **Intent Graph** (claim → execute → settle)
- Keep keys behind a **policy-gated wallet** boundary
- Maintain lightweight **episodic memory** without heavy embedding stacks
- Register capabilities for discovery (local now, on-chain later)

The design prioritizes **auditability and originality** over feature bloat.  
No fork of existing agent kits. Clean, self-contained modules.

---

## Why this exists

Most agent frameworks either:

1. Hide the decision process completely, or  
2. Dump raw LLM traces that cannot be efficiently verified on-chain.

Aether Agents sits in the middle: every meaningful decision produces a **hash-linked commitment**.  
You can later prove (or disprove) that an agent followed a claimed path without publishing the full private reasoning.

This is useful for:

- Multi-agent task markets
- Reputation systems based on verifiable work
- Agents that must justify spending or state changes
- Research into accountable autonomous systems

---

## Quick start

```bash
# clone / download this repo
cd aether-agents

python -m venv .venv
source .venv/bin/activate   # or Windows equivalent

pip install -e ".[dev]"

# run the self-contained demo (no network required)
aether demo
```

You should see two agents (Researcher + Executor) claim and complete a parent/child intent pair, each emitting a verifiable commitment.

---

## Core concepts

### DecisionCommitment

After reasoning + tool use, the agent seals a commitment:

```
SHA-256(
  agent_id || intent_id || timestamp ||
  goal_summary || reasoning_hash ||
  ordered_actions || previous_commitment
)
```

Commitments form a chain per agent.  
`CommitmentChain.verify_chain()` checks integrity and linkage.

### Intent Graph

High-level goals are posted as `Intent`s.  
Intents can have children. A parent cannot complete until its children are settled.  
Agents claim intents only if they possess the required capabilities.

### AgentWallet

Keys never leave the wallet object.  
Spend policies (per-tx and daily limits) are evaluated before signing.  
Ready for integration with Solana RPC / x402-style payment flows.

### EpisodicMemory

Simple, keyword + importance + recency retrieval.  
No vector DB required for the core loop.  
Persists to disk as JSON when a path is provided.

---

## Project layout

```
aether-agents/
├── src/aether_agents/
│   ├── agent.py          # main agent loop + tool registration
│   ├── commitment.py     # DecisionCommitment + chain
│   ├── intent.py         # Intent + IntentGraph
│   ├── wallet.py         # key management + policy
│   ├── memory.py         # episodic store
│   ├── registry.py       # agent discovery
│   └── cli.py            # typer entrypoint
├── examples/
├── tests/
├── contracts/            # future on-chain program + IDL
├── docs/
├── pyproject.toml
└── README.md
```

---

## Extending

### Plug in a real LLM reasoner

```python
from aether_agents import AetherAgent

def my_llm_reasoner(goal: str, context: dict) -> tuple[str, list[dict]]:
    # call OpenAI / Anthropic / local model
    # return (reasoning_summary, [{"name": "tool", "args": {...}}, ...])
    ...

agent = AetherAgent(
    agent_id="my.agent",
    display_name="MyAgent",
    capabilities=["research"],
    reasoner=my_llm_reasoner,
)
```

### Register tools

```python
def search_web(query: str) -> str:
    ...

agent.register_tool("search_web", search_web)
```

### On-chain future

The `contracts/` directory is reserved for an Anchor program that will:

- Register agent profiles
- Store commitment roots
- Manage simple escrow for intent rewards

The current Python runtime already produces the exact data structures needed for that program.

---

## Design principles

1. **Verifiability over opacity** — every decision has a commitment.
2. **Policy before signing** — wallet is a gate, not a free-for-all.
3. **Minimal dependencies** — core loop runs without LLM or heavy vector stores.
4. **Composable** — intents, commitments, memory, and registry are independent.
5. **Original surface** — deliberately not a thin wrapper around existing kits.

---

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src/
```

---

## License

MIT — see [LICENSE](LICENSE).

---

## Status

Alpha. Core loop, commitments, intent graph, wallet policy, and memory are implemented and tested.  
On-chain program and production LLM adapters are the next milestones.

Built for researchers and builders who want **accountable** autonomous agents on Solana.
