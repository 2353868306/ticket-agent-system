"""Orchestrator — coordinates triage, knowledge retrieval, and quality check agents with trace logging."""

import time
from collections.abc import Iterator

from anthropic import Anthropic

from agents.knowledge import search as knowledge_search
from agents.quality import check as quality_check
from agents.triage import triage as triage_agent
from models import (
    OrchestrationResult,
    Priority,
    RoutingAction,
    Ticket,
    TraceStep,
)


def process_ticket(
    ticket: Ticket,
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
    auto_repair: bool = True,
) -> OrchestrationResult:
    start = time.perf_counter()
    trace: list[TraceStep] = []

    # ── Step 1: Triage ──────────────────────────────────────────────
    trace.append(TraceStep(agent="triage", status="running"))
    t0 = time.perf_counter()
    try:
        triage_result = triage_agent(ticket, client, model)
        trace[-1].status = "completed"
        trace[-1].latency_ms = (time.perf_counter() - t0) * 1000
        trace[-1].output_data = {
            "intent": triage_result.intent.value,
            "priority": triage_result.priority.value,
            "sentiment": triage_result.sentiment,
            "summary": triage_result.summary,
        }
    except Exception as e:
        trace[-1].status = "failed"
        trace[-1].error = str(e)
        raise

    # ── Step 2: Route urgent ────────────────────────────────────────
    if triage_result.priority >= Priority.URGENT:
        result = OrchestrationResult(
            ticket=ticket,
            triage=triage_result,
            knowledge=None,
            quality=None,
            routing_action="human_immediate",
            final_response=None,
            latency_ms=(time.perf_counter() - start) * 1000,
            trace=trace,
        )
        return result

    # ── Step 3: Knowledge retrieval ─────────────────────────────────
    trace.append(TraceStep(agent="knowledge", status="running"))
    t0 = time.perf_counter()
    try:
        knowledge_result = knowledge_search(ticket, client, model)
        trace[-1].status = "completed"
        trace[-1].latency_ms = (time.perf_counter() - t0) * 1000
        trace[-1].output_data = {
            "article_ids": [a.id for a in knowledge_result.relevant_articles],
            "confidence": knowledge_result.confidence,
        }
    except Exception as e:
        trace[-1].status = "failed"
        trace[-1].error = str(e)
        raise

    if knowledge_result.confidence < 0.3:
        result = OrchestrationResult(
            ticket=ticket,
            triage=triage_result,
            knowledge=knowledge_result,
            quality=None,
            routing_action="human_review",
            final_response=None,
            latency_ms=(time.perf_counter() - start) * 1000,
            trace=trace,
        )
        return result

    # ── Step 4: Quality check ───────────────────────────────────────
    trace.append(TraceStep(agent="quality", status="running"))
    t0 = time.perf_counter()
    try:
        quality_result = quality_check(
            ticket, triage_result, knowledge_result.suggested_response, client, model
        )
        trace[-1].latency_ms = (time.perf_counter() - t0) * 1000
    except Exception as e:
        trace[-1].status = "failed"
        trace[-1].error = str(e)
        raise

    # ── Routing decision ────────────────────────────────────────────
    routing_action: RoutingAction
    if quality_result.passed:
        routing_action = "auto_reply"
        final_response = knowledge_result.suggested_response
        trace[-1].status = "completed"
        trace[-1].output_data = {"score": quality_result.score, "passed": True}
    else:
        # Try auto-repair
        if auto_repair and quality_result.improved_response:
            quality_retry = quality_check(
                ticket, triage_result, quality_result.improved_response, client, model
            )
            if quality_retry.passed:
                routing_action = "auto_reply"
                final_response = quality_result.improved_response
                trace[-1].status = "completed"
                trace[-1].output_data = {
                    "score": quality_retry.score,
                    "passed": True,
                    "repaired": True,
                }
            else:
                routing_action = "human_review"
                final_response = quality_result.improved_response
                trace[-1].status = "completed"
                trace[-1].output_data = {
                    "score": quality_retry.score,
                    "passed": False,
                    "repaired": True,
                    "issues": [i.description for i in quality_retry.issues],
                }
        else:
            routing_action = "human_review"
            final_response = quality_result.improved_response or knowledge_result.suggested_response
            trace[-1].status = "completed"
            trace[-1].output_data = {
                "score": quality_result.score,
                "passed": False,
                "issues": [i.description for i in quality_result.issues],
            }

    latency = (time.perf_counter() - start) * 1000

    return OrchestrationResult(
        ticket=ticket,
        triage=triage_result,
        knowledge=knowledge_result,
        quality=quality_result,
        routing_action=routing_action,
        final_response=final_response,
        latency_ms=latency,
        trace=trace,
    )


def process_batch(
    tickets: list[Ticket],
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
) -> Iterator[OrchestrationResult]:
    for ticket in tickets:
        yield process_ticket(ticket, client, model)
