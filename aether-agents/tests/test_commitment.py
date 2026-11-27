"""Tests for DecisionCommitment and CommitmentChain."""

from aether_agents.commitment import DecisionCommitment, ActionRecord, CommitmentChain


def test_commitment_seal_and_verify():
    c = DecisionCommitment(
        agent_id="agent.test",
        goal_summary="test goal",
        reasoning_hash="abc123",
        actions=[ActionRecord(name="noop", args={})],
    )
    c.seal()
    assert c.commitment_hash
    assert c.verify() is True

    # Tamper
    c.goal_summary = "tampered"
    assert c.verify() is False


def test_commitment_chain_linkage():
    chain = CommitmentChain(agent_id="agent.test")

    c1 = DecisionCommitment(
        agent_id="agent.test",
        goal_summary="first",
        reasoning_hash="r1",
    )
    chain.append(c1)

    c2 = DecisionCommitment(
        agent_id="agent.test",
        goal_summary="second",
        reasoning_hash="r2",
    )
    chain.append(c2)

    assert c2.previous_commitment == c1.commitment_hash
    assert chain.verify_chain() is True
    assert chain.head() == c2.commitment_hash


def test_onchain_bytes():
    c = DecisionCommitment(
        agent_id="agent.test",
        goal_summary="goal",
        reasoning_hash="hash",
    ).seal()
    blob = c.to_onchain_bytes()
    assert isinstance(blob, bytes)
    assert len(blob) > 32
