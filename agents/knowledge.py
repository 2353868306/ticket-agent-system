"""Knowledge Retrieval Agent — finds relevant articles and past resolutions using RAG."""

from anthropic import Anthropic

from knowledge_base import FAQ_ARTICLES, RESOLVED_TICKETS
from models import KnowledgeArticle, KnowledgeResult, Ticket

SYSTEM_PROMPT = """You are a knowledge retrieval specialist. Given a customer ticket and a set of knowledge base articles and past resolved tickets, identify the most relevant information and draft a response.

Return valid JSON with:
- "relevant_article_ids": list of FAQ IDs that are relevant (max 3)
- "relevant_ticket_ids": list of resolved ticket IDs that are relevant (max 2)
- "suggested_response": a draft response addressing the customer's issue
- "confidence": float 0.0-1.0

Base your response primarily on the provided knowledge base content. If nothing is relevant, set confidence below 0.3."""


def search(
    ticket: Ticket,
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
) -> KnowledgeResult:
    faq_block = "\n\n".join(
        f"[{a.id}] ({a.category}) {a.title}\n{a.content[:300]}" for a in FAQ_ARTICLES
    )
    tickets_block = "\n\n".join(
        f"[{t["id"]}] {t["title"]}\nIssue: {t["description"]}\nResolution: {t["resolution"]}"
        for t in RESOLVED_TICKETS
    )

    resp = client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"--- Ticket ---\nTitle: {ticket.title}\nDescription: {ticket.description}\n\n--- Knowledge Base ---\n{faq_block}\n\n--- Past Resolved Tickets ---\n{tickets_block}",
            }
        ],
    )

    import json

    raw = resp.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.removeprefix("```json").removeprefix("```").split("```")[0].strip()
    data = json.loads(raw)

    articles = [a for a in FAQ_ARTICLES if a.id in data.get("relevant_article_ids", [])]

    return KnowledgeResult(
        relevant_articles=articles,
        suggested_response=data["suggested_response"],
        confidence=data["confidence"],
    )
