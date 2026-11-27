"""Tests for Intent and IntentGraph."""

import pytest
from aether_agents.intent import Intent, IntentGraph, IntentStatus


def test_claim_and_complete():
    graph = IntentGraph()
    intent = Intent(
        creator="human",
        goal="Do the thing",
        required_capabilities=["exec"],
    )
    graph.add(intent)

    graph.claim(intent.id, "agent.1", {"exec"})
    assert graph.get(intent.id).status == IntentStatus.CLAIMED
    assert graph.get(intent.id).claimed_by == "agent.1"

    graph.mark_progress(intent.id, "agent.1")
    graph.complete(intent.id, "agent.1", "deadbeef")
    assert graph.get(intent.id).status == IntentStatus.COMPLETED
    assert graph.get(intent.id).commitment_root == "deadbeef"


def test_cannot_claim_without_capability():
    graph = IntentGraph()
    intent = Intent(
        creator="human",
        goal="Needs research",
        required_capabilities=["research"],
    )
    graph.add(intent)

    with pytest.raises(PermissionError):
        graph.claim(intent.id, "agent.1", {"execution"})


def test_parent_requires_children():
    graph = IntentGraph()
    root = Intent(creator="h", goal="root", required_capabilities=["a"])
    graph.add(root)
    child = Intent(
        creator="h",
        parent_id=root.id,
        goal="child",
        required_capabilities=["a"],
    )
    graph.add(child)

    graph.claim(root.id, "agent.1", {"a"})
    graph.mark_progress(root.id, "agent.1")

    with pytest.raises(RuntimeError):
        # child still open
        graph.complete(root.id, "agent.1", "hash")
