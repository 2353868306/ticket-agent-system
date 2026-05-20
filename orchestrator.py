"""Orchestrator — coordinates triage, knowledge retrieval, and quality check agents."""

import time
from collections.abc import Iterator

from anthropic import Anthropic

from agents.knowledge import search as knowledge_search
from agents.quality import check as quality_check
from agents.triage import triage as triage_agent
from models import (
    KnowledgeResult,
    OrchestrationResult,
    Priority,
    QualityResult,
    RoutingAction,
    Ticket,
    TriageResult,
)


def process_ticket(
    ticket: Ticket,
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
    auto_repair: bool = True,
) -> OrchestrationResult:
    """Run the full multi-agent pipeline on a single ticket."""
    start = time.perf_counter()
    routing_action: RoutingAction = "human_review"

    # Step 1: Triage
    triage_result = triage_agent(ticket, client, model)

    # Step 2: Route based on priority
    if triage_result.priority >= Priority.URGENT:
        routing_action = "human_immediate"
        result = OrchestrationResult(
            ticket=ticket,
            triage=triage_result,
            knowledge=None,
            quality=None,
            routing_action=routing_action,
            final_response=None,
            latency_ms=(time.perf_counter() - start) * 1000,
        )
        _log_decision(ticket, triage_result, routing_action)
        return result

    # Step 3: Knowledge retrieval
    knowledge_result = knowledge_search(ticket, client, model)

    if knowledge_result.confidence < 0.3:
        routing_action = "human_review"
        result = OrchestrationResult(
            ticket=ticket,
            triage=triage_result,
            knowledge=knowledge_result,
            quality=None,
            routing_action=routing_action,
            final_response=None,
            latency_ms=(time.perf_counter() - start) * 1000,
        )
        _log_decision(ticket, triage_result, routing_action, reason="low confidence")
        return result

    # Step 4: Quality check
    quality_result = quality_check(ticket, triage_result, knowledge_result.suggested_response, client, model)

    if quality_result.passed:
        routing_action = "auto_reply"
        final = knowledge_result.suggested_response
    else:
        # Auto-repair: use improved response if available
        if auto_repair and quality_result.improved_response:
            quality_retry = quality_check(ticket, triage_result, quality_result.improved_response, client, model)
            if quality_retry.passed:
                routing_action = "auto_reply"
                final = quality_result.improved_response
            else:
                routing_action = "human_review"
                final = quality_result.improved_response  # still helpful as a draft
        else:
            routing_action = "human_review"
            final = quality_result.improved_response or knowledge_result.suggested_response

    latency = (time.perf_counter() - start) * 1000

    _log_decision(ticket, triage_result, routing_action, quality=quality_result)

    return OrchestrationResult(
        ticket=ticket,
        triage=triage_result,
        knowledge=knowledge_result,
        quality=quality_result,
        routing_action=routing_action,
        final_response=final,
        latency_ms=latency,
    )


def process_batch(
    tickets: list[Ticket],
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
) -> Iterator[OrchestrationResult]:
    """Process multiple tickets sequentially."""
    for ticket in tickets:
        yield process_ticket(ticket, client, model)


def _log_decision(
    ticket: Ticket,
    triage: TriageResult,
    action: RoutingAction,
    reason: str | None = None,
    quality: QualityResult | None = None,
) -> None:
    tag = {"auto_reply": "✓ AUTO", "human_review": "→ REVIEW", "human_immediate": "❗ URGENT"}[action]
    extra = f" — {reason}" if reason else ""
    qc = f" (QC: {quality.score}/100)" if quality else ""
    print(f"  [{tag}] {triage.intent.value} / P{triage.priority.value} / {triage.sentiment}{qc}{extra}")
