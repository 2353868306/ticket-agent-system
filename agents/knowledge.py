"""Knowledge Retrieval Agent — uses vector search for RAG retrieval + LLM for response generation."""

from anthropic import Anthropic

from models import KnowledgeResult, Ticket
from vector_store import store

SYSTEM_PROMPT = """You are a customer support knowledge specialist. Given a ticket and relevant knowledge base articles, draft a helpful response.

Rules:
- Base your response ONLY on the provided knowledge base context
- If the context doesn't contain enough information, say so and set confidence low
- Be empathetic and professional
- Cite the article IDs you used

Return valid JSON with:
- "suggested_response": the draft response text
- "confidence": float 0.0-1.0 (how well the knowledge base covers this issue)"""


def search(
    ticket: Ticket,
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
) -> KnowledgeResult:
    # Step 1: Vector search
    query = f"{ticket.title} {ticket.description}"
    results = store.search(query, k=5)

    relevant_articles = [r.article for r in results if r.score > 0.2]

    if not relevant_articles:
        return KnowledgeResult(
            relevant_articles=[],
            suggested_response="",
            confidence=0.0,
        )

    # Step 2: LLM generates response from retrieved context
    context_block = "\n\n".join(
        f"[{a.id}] ({a.category}) {a.title}\n{a.content}" for a in relevant_articles
    )

    resp = client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"--- Ticket ---\nTitle: {ticket.title}\nDescription: {ticket.description}\n\n--- Relevant Knowledge Base Articles ---\n{context_block}",
            }
        ],
    )

    import json

    raw = resp.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.removeprefix("```json").removeprefix("```").split("```")[0].strip()
    data = json.loads(raw)

    return KnowledgeResult(
        relevant_articles=relevant_articles,
        suggested_response=data["suggested_response"],
        confidence=data["confidence"],
    )
