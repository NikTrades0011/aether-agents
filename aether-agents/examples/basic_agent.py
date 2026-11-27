"""
Minimal example: create an agent, register a tool, produce a commitment.
"""

from aether_agents import AetherAgent, AgentWallet


def echo_tool(query: str = "") -> str:
    return f"Echo: {query}"


def main():
    wallet = AgentWallet()
    agent = AetherAgent(
        agent_id="example.echo.01",
        display_name="EchoAgent",
        capabilities=["echo"],
        wallet=wallet,
    )
    agent.register_tool("echo", echo_tool)

    commitment = agent.decide(goal="Please echo the word 'aether'")
    print("Agent wallet:", agent.wallet.address)
    print("Commitment hash:", commitment.commitment_hash)
    print("Verified:", commitment.verify())
    print("Actions:", [a.model_dump() for a in commitment.actions])


if __name__ == "__main__":
    main()
