"""
Multi-agent coordination via IntentGraph.
"""

from aether_agents import AetherAgent, Intent, IntentGraph, AgentRegistry


def research(query: str = "") -> str:
    return f"[research] synthesized notes for: {query}"


def publish(query: str = "") -> str:
    return f"[publish] content published for: {query}"


def main():
    registry = AgentRegistry()
    graph = IntentGraph()

    researcher = AetherAgent(
        agent_id="research.01",
        display_name="ResearchBot",
        capabilities=["research"],
        registry=registry,
    )
    researcher.register_tool("research", research)

    publisher = AetherAgent(
        agent_id="publish.01",
        display_name="PublishBot",
        capabilities=["publish"],
        registry=registry,
    )
    publisher.register_tool("publish", publish)

    # Coordinator posts root intent
    root = Intent(
        creator="coordinator",
        goal="Research SOL funding rates and publish a summary",
        required_capabilities=["research"],
        reward_lamports=5_000_000,
    )
    graph.add(root)

    child = Intent(
        creator="research.01",
        parent_id=root.id,
        goal="Publish the research summary",
        required_capabilities=["publish"],
        reward_lamports=2_000_000,
    )
    graph.add(child)

    print("Open intents:", len(graph.open_intents()))

    c1 = researcher.work_on_intent(graph, root.id)
    print("Researcher commitment:", c1.commitment_hash[:20], "...")

    c2 = publisher.work_on_intent(graph, child.id)
    print("Publisher commitment:", c2.commitment_hash[:20], "...")

    print("Root status:", graph.get(root.id).status)
    print("Child status:", graph.get(child.id).status)
    print("Researcher chain valid:", researcher.chain.verify_chain())
    print("Publisher chain valid:", publisher.chain.verify_chain())


if __name__ == "__main__":
    main()
