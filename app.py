"""FastAPI web server with dashboard UI."""

import os

from anthropic import Anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from knowledge_base import FAQ_ARTICLES, RESOLVED_TICKETS
from models import Ticket
from orchestrator import process_ticket
from vector_store import store

load_dotenv()

app = FastAPI(title="Ticket Processing System", version="1.0.0")

# ── Bootstrap ──────────────────────────────────────────────────────
api_key = os.getenv("ANTHROPIC_API_KEY")
client = Anthropic(api_key=api_key) if api_key else None
MODEL = os.getenv("MODEL", "claude-sonnet-4-20250514")

store.add_faq(FAQ_ARTICLES)
store.add_resolved_tickets(RESOLVED_TICKETS)


# ── API ────────────────────────────────────────────────────────────
class TicketInput(BaseModel):
    title: str
    description: str
    customer_name: str = ""
    customer_tier: str = "regular"
    previous_interactions: int = 0
    source: str = "web"


class ProcessResponse(BaseModel):
    ticket_id: str
    triage: dict
    knowledge: dict | None
    quality: dict | None
    routing_action: str
    final_response: str | None
    latency_ms: float
    trace: list[dict]


@app.post("/api/process", response_model=ProcessResponse)
def process(input: TicketInput):
    if not client:
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not configured")

    ticket = Ticket(
        title=input.title,
        description=input.description,
        customer_name=input.customer_name,
        customer_tier=input.customer_tier,
        previous_interactions=input.previous_interactions,
        source=input.source,
    )

    result = process_ticket(ticket, client, MODEL)

    return ProcessResponse(
        ticket_id=result.ticket.id,
        triage={
            "intent": result.triage.intent.value,
            "priority": result.triage.priority.value,
            "sentiment": result.triage.sentiment,
            "reasoning": result.triage.reasoning,
            "summary": result.triage.summary,
        },
        knowledge={
            "articles": [
                {"id": a.id, "title": a.title, "category": a.category}
                for a in (result.knowledge.relevant_articles if result.knowledge else [])
            ],
            "confidence": result.knowledge.confidence if result.knowledge else 0,
            "suggested_response": result.knowledge.suggested_response if result.knowledge else None,
        }
        if result.knowledge
        else None,
        quality={
            "passed": result.quality.passed if result.quality else False,
            "score": result.quality.score if result.quality else 0,
            "issues": [{"severity": i.severity, "description": i.description} for i in (result.quality.issues if result.quality else [])],
            "improved_response": result.quality.improved_response if result.quality else None,
        }
        if result.quality
        else None,
        routing_action=result.routing_action,
        final_response=result.final_response,
        latency_ms=result.latency_ms,
        trace=[
            {
                "agent": t.agent,
                "status": t.status,
                "latency_ms": t.latency_ms,
                "output": t.output_data,
                "error": t.error,
            }
            for t in result.trace
        ],
    )


@app.get("/api/config")
def get_config():
    return {
        "knowledge_base_size": len(store.documents),
        "model": MODEL,
        "api_configured": client is not None,
    }


# ── Serve static frontend ──────────────────────────────────────────
app.mount("/", StaticFiles(directory="static", html=True), name="static")
