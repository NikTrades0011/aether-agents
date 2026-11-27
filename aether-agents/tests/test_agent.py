"""Integration-style tests for AetherAgent."""

from aether_agents import AetherAgent, Intent, IntentGraph


def test_agent_decide_produces_valid_commitment():
    agent = AetherAgent(
        agent_id="test.agent",
        display_name="Test",
        capabilities=["demo"],
    )

    def dummy(query: str = "") -> str:
        return "ok"

    agent.register_tool("dummy", dummy)
    c = agent.decide(goal="run the dummy tool please")
    assert c.verify()
    assert c.agent_id == "test.agent"
    assert len(c.actions) >= 1


def test_work_on_intent_flow():
    graph = IntentGraph()
    agent = AetherAgent(
        agent_id="worker.01",
        display_name="Worker",
        capabilities=["work"],
    )

    def work(query: str = "") -> str:
        return "done"

    agent.register_tool("work", work)

    intent = Intent(
        creator="boss",
        goal="please work on this",
        required_capabilities=["work"],
    )
    graph.add(intent)

    c = agent.work_on_intent(graph, intent.id)
    assert c.verify()
    assert graph.get(intent.id).status.value == "completed"
    assert graph.get(intent.id).commitment_root == c.commitment_hash
