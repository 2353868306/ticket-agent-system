#!/usr/bin/env python3
"""CLI entry point for the multi-agent ticket processing system."""

import json
import os
import sys

from rich.console import Console
from rich.json import JSON
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich import box

from orchestrator import process_batch, process_ticket

console = Console()
ERR = Console(stderr=True)


def main():
    from dotenv import load_dotenv

    load_dotenv()

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        ERR.print("[red]Error: ANTHROPIC_API_KEY not set.[/]")
        ERR.print("Create a .env file or set the environment variable.")
        sys.exit(1)

    from anthropic import Anthropic

    client = Anthropic(api_key=api_key)

    # Initialize vector store
    from knowledge_base import FAQ_ARTICLES, RESOLVED_TICKETS
    from vector_store import store

    store.add_faq(FAQ_ARTICLES)
    store.add_resolved_tickets(RESOLVED_TICKETS)

    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        _run_demo(client)
    elif len(sys.argv) > 1 and sys.argv[1] == "single":
        _run_single(client)
    elif len(sys.argv) > 1 and sys.argv[1] == "batch":
        _run_batch(client)
    else:
        _print_help()


def _print_help():
    console.print(Panel.fit(
        "[bold]Multi-Agent Ticket Processing System[/]\n\n"
        "Commands:\n"
        "  python main.py demo     Run demo with sample tickets\n"
        "  python main.py single   Process one custom ticket\n"
        "  python main.py batch    Process a batch JSON file\n\n"
        "Set [bold]ANTHROPIC_API_KEY[/] env var or add to .env"
    ))


def _ensure_model():
    return os.getenv("MODEL", "claude-sonnet-4-20250514")


def _run_demo(client):
    """Process pre-defined sample tickets of varying types."""
    from datetime import datetime
    from knowledge_base import FAQ_ARTICLES
    from models import Ticket

    console.rule("[bold blue]Multi-Agent Ticket Processing — Demo")
    console.print(f"Knowledge base: [yellow]{len(FAQ_ARTICLES)}[/] articles loaded\n")

    tickets = [
        Ticket(
            title="Wrong amount charged on my credit card",
            description="I was charged $129.99 but my plan is $79.99. This is the second time this happens. I want this fixed immediately.",
            customer_name="Alice",
            customer_tier="vip",
            previous_interactions=2,
            source="email",
        ),
        Ticket(
            title="How do I reset my password?",
            description="I forgot my password and the reset link isn't arriving in my email. I've checked spam. Can you help?",
            customer_name="Bob",
            source="web",
        ),
        Ticket(
            title="App crashes when uploading photos",
            description="Every time I try to upload a photo to my profile, the app crashes. I'm on iOS 18. Latest version of the app.",
            customer_name="Charlie",
            previous_interactions=1,
            source="mobile",
        ),
        Ticket(
            title="Where is my order? It's been 10 days",
            description="Order #12345 was placed 10 days ago with express shipping. Tracking says 'in transit' but no updates in 4 days.",
            customer_name="Diana",
            source="web",
        ),
        Ticket(
            title="Cancel my subscription please",
            description="I'd like to cancel my subscription. The service isn't what I expected. Can you process the cancellation?",
            customer_name="Eve",
            source="email",
        ),
    ]

    results = list(process_batch(tickets, client, _ensure_model()))

    table = Table(box=box.ROUNDED, title="[bold]Results Summary[/]", header_style="bold cyan")
    table.add_column("Ticket", style="dim")
    table.add_column("Intent")
    table.add_column("Priority")
    table.add_column("Sentiment")
    table.add_column("Routing")
    table.add_column("Latency")
    table.add_column("QC Score")

    for r in results:
        action_style = {
            "auto_reply": "green",
            "human_review": "yellow",
            "human_immediate": "red",
        }.get(r.routing_action, "")
        qc = str(r.quality.score) if r.quality else "—"
        table.add_row(
            r.ticket.id,
            r.triage.intent.value,
            f"P{r.triage.priority.value}",
            r.triage.sentiment,
            f"[{action_style}]{r.routing_action}[/]",
            f"{r.latency_ms:.0f}ms",
            qc,
        )
    console.print(table)


def _run_single(client):
    """Interactively process one ticket."""
    from models import Ticket

    console.rule("[bold]Enter Ticket Details")
    title = console.input("[cyan]Title: [/]")
    desc = console.input("[cyan]Description: [/]")
    tier = console.input("[cyan]Customer tier (regular/vip) [regular]: [/]") or "regular"
    prev = int(console.input("[cyan]Previous interactions [0]: [/]") or "0")

    ticket = Ticket(title=title, description=desc, customer_tier=tier, previous_interactions=prev)
    console.print(f"\nProcessing [bold]{ticket.id}[/]...\n")

    result = process_ticket(ticket, client, _ensure_model())

    console.rule("[bold]Result")
    console.print(f"[dim]Triage:[/] {result.triage.intent.value} / P{result.triage.priority.value} / {result.triage.sentiment}")
    console.print(f"[dim]Routing:[/] [bold]{result.routing_action}[/]")
    console.print(f"[dim]Latency:[/] {result.latency_ms:.0f}ms")

    if result.final_response:
        console.print("\n[bold]Response:[/]")
        console.print(Panel(result.final_response[:600], border_style="green"))

    if result.quality:
        console.print(f"\n[bold]QC Score:[/] {result.quality.score}/100")
        for issue in result.quality.issues:
            color = {"minor": "yellow", "major": "red", "critical": "red bold"}.get(issue.severity, "")
            console.print(f"  [{color}]{issue.severity}[/] {issue.description}")


def _run_batch(client):
    """Process a batch from a JSON file."""
    import json
    from models import Ticket

    path = sys.argv[2] if len(sys.argv) > 2 else None
    if not path:
        ERR.print("[red]Usage: python main.py batch <tickets.json>[/]")
        sys.exit(1)

    with open(path) as f:
        data = json.load(f)

    tickets = [Ticket(**item) for item in data]
    console.print(f"Processing [bold]{len(tickets)}[/] tickets from [yellow]{path}[/]...\n")
    results = list(process_batch(tickets, client, _ensure_model()))

    auto = sum(1 for r in results if r.routing_action == "auto_reply")
    review = sum(1 for r in results if r.routing_action == "human_review")
    urgent = sum(1 for r in results if r.routing_action == "human_immediate")

    console.print(f"\n[green]✓ {auto} auto-replied[/] | [yellow]→ {review} sent to review[/] | [red]❗ {urgent} urgent[/]")
    console.print(f"Avg latency: {sum(r.latency_ms for r in results) / len(results):.0f}ms")


if __name__ == "__main__":
    main()
