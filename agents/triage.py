"""Triage Agent — classifies ticket intent, sentiment, and priority."""

from anthropic import Anthropic

from models import Intent, Priority, Sentiment, Ticket, TriageResult

SYSTEM_PROMPT = """You are a ticket triage specialist. Analyze the customer ticket and produce a structured assessment.

Return your analysis as valid JSON with these fields:
- "intent": one of "refund", "complaint", "technical", "general", "unknown"
- "sentiment": one of "very_negative", "negative", "neutral", "positive"
- "priority": integer 1 (lowest) to 5 (highest)
- "reasoning": brief explanation of your assessment (1-2 sentences)
- "summary": a one-line summary of the issue

Priority guidelines:
- 5 (critical): safety issue, data breach, system down
- 4 (urgent): angry customer, billing error, blocked from using service
- 3 (high): technical issue, feature not working, repeated issue
- 2 (medium): general question, how-to, account change
- 1 (low): feedback, suggestion, non-urgent inquiry

VIP customers get +1 priority bump (capped at 5).
Customers with 3+ previous interactions get +1 priority bump (capped at 5)."""


def triage(ticket: Ticket, client: Anthropic, model: str = "claude-sonnet-4-20250514") -> TriageResult:
    resp = client.messages.create(
        model=model,
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"--- Ticket ---\nTitle: {ticket.title}\nDescription: {ticket.description}\nCustomer tier: {ticket.customer_tier}\nPrevious interactions: {ticket.previous_interactions}\nSource: {ticket.source}"}],
    )

    import json

    raw = resp.content[0].text.strip()
    # Extract JSON if wrapped in markdown
    if raw.startswith("```"):
        raw = raw.removeprefix("```json").removeprefix("```").split("```")[0].strip()
    data = json.loads(raw)

    priority = Priority(data["priority"])

    # Business rules: VIP bump
    if ticket.customer_tier == "vip":
        priority = Priority(min(priority + 1, 5))
    if ticket.previous_interactions >= 3:
        priority = Priority(min(priority + 1, 5))

    return TriageResult(
        intent=Intent(data["intent"]),
        priority=priority,
        sentiment=data["sentiment"],
        reasoning=data["reasoning"],
        summary=data["summary"],
    )
