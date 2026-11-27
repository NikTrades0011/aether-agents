"""
Minimal CLI for Aether Agents demos and local experimentation.
"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table
from pathlib import Path

from .agent import AetherAgent
from .intent import Intent, IntentGraph
from .wallet import AgentWallet
from .registry import AgentRegistry
from .memory import EpisodicMemory

app = typer.Typer(help="Aether Agents — sovereign AI agent runtime")
console = Console()


@app.command()
def init_agent(
    agent_id: str = typer.Option(..., help="Unique agent identifier"),
    name: str = typer.Option("AetherAgent", help="Display name"),
    capabilities: str = typer.Option("research,execution", help="Comma-separated capabilities"),
):
    """Create a local agent identity and print its wallet address."""
    caps = [c.strip() for c in capabilities.split(",") if c.strip()]
    wallet = AgentWallet()
    agent = AetherAgent(
        agent_id=agent_id,
        display_name=name,
        capabilities=caps,
        wallet=wallet,
    )
    console.print(f"[bold green]Agent created[/bold green]")
    console.print(f"  ID:      {agent.agent_id}")
    console.print(f"  Name:    {agent.display_name}")
    console.print(f"  Wallet:  {agent.wallet.address}")
    console.print(f"  Caps:    {', '.join(agent.capabilities)}")
    console.print("\n[dim]Save the secret key securely if you want persistence.[/dim]")


@app.command()
def demo():
    """Run a self-contained multi-agent intent demo (no network)."""
    console.print("[bold]Aether Agents — Intent Graph Demo[/bold]\n")

    # Shared components
    registry = AgentRegistry()
    graph = IntentGraph()

    # Create two agents with different capabilities
    researcher = AetherAgent(
        agent_id="agent.researcher.01",
        display_name="Researcher",
        capabilities=["research", "summarize"],
        registry=registry,
    )
    executor = AetherAgent(
        agent_id="agent.executor.01",
        display_name="Executor",
        capabilities=["execution", "transfer"],
        registry=registry,
    )

    # Register simple tools
    def research_tool(query: str = "") -> str:
        return f"Research notes on '{query}': key findings synthesized (mock)."

    def execute_tool(query: str = "") -> str:
        return f"Executed action for '{query}' successfully (mock)."

    researcher.register_tool("research", research_tool)
    executor.register_tool("execute", execute_tool)

    # Human (or coordinator) posts a root intent
    root = Intent(
        creator="human.coordinator",
        goal="Prepare and publish a short market brief on SOL volatility",
        description="Requires research then execution of a publish step",
        required_capabilities=["research"],
        reward_lamports=10_000_000,
    )
    graph.add(root)

    # Sub-intent for the executor
    sub = Intent(
        creator="agent.researcher.01",
        parent_id=root.id,
        goal="Publish the prepared brief to the designated channel",
        required_capabilities=["execution"],
        reward_lamports=3_000_000,
    )
    graph.add(sub)

    console.print(f"Root intent created: [cyan]{root.id}[/cyan]")
    console.print(f"  Goal: {root.goal}")

    # Researcher claims and works
    console.print("\n[yellow]Researcher claiming root intent...[/yellow]")
    commit1 = researcher.work_on_intent(graph, root.id)
    console.print(f"  Commitment: {commit1.commitment_hash[:16]}...")

    # Executor works on child
    console.print("\n[yellow]Executor claiming sub-intent...[/yellow]")
    commit2 = executor.work_on_intent(graph, sub.id)
    console.print(f"  Commitment: {commit2.commitment_hash[:16]}...")

    # Summary table
    table = Table(title="Intent Status")
    table.add_column("Intent ID", style="dim")
    table.add_column("Status")
    table.add_column("Claimed By")
    table.add_column("Commitment")
    for i in graph.intents.values():
        table.add_row(
            i.id[:8] + "...",
            i.status.value,
            i.claimed_by or "-",
            (i.commitment_root or "-")[:12] + "..." if i.commitment_root else "-",
        )
    console.print(table)

    console.print("\n[green]Chain verification:[/green]")
    console.print(f"  Researcher chain valid: {researcher.chain.verify_chain()}")
    console.print(f"  Executor chain valid:   {executor.chain.verify_chain()}")

    console.print("\n[bold]Demo complete.[/bold] Commitments are verifiable and linked.")


if __name__ == "__main__":
    app()
