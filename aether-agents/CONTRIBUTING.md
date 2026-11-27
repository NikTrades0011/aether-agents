# Contributing

Thanks for your interest in Aether Agents.

## Principles

- Prefer small, focused PRs.
- Keep the core loop dependency-light.
- New features should preserve the ability to produce verifiable commitments.
- Tests are required for behavioral changes.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check src/
```

## Code style

- Python 3.10+
- Type hints on public APIs
- Pydantic models for data that crosses boundaries
- No heavy ML / embedding libraries in the core package

## What we are looking for

- Better reasoner adapters (OpenAI, Anthropic, local models)
- Solana program + IDL
- Stronger spend policies
- Optional vector memory backend (kept behind an extra)
- Documentation and examples

## License

By contributing you agree that your contributions are licensed under the MIT License.
