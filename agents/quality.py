"""Quality Check Agent — reviews auto-generated responses before delivery."""

from anthropic import Anthropic

from models import QualityIssue, QualityResult, Ticket, TriageResult

SYSTEM_PROMPT = """You are a quality assurance specialist for customer support replies. Review the proposed response to a customer ticket and assess its quality.

Return valid JSON with:
- "passed": boolean — whether the response is acceptable
- "score": integer 0-100
- "issues": list of objects with "severity" ("minor"/"major"/"critical") and "description"
- "improved_response": a revised version if issues were found, otherwise null

Check for:
1. Tone — is it respectful and empathetic?
2. Accuracy — does it address the actual issue?
3. Completeness — does it answer the question fully?
4. Safety — does it make promises the company can't keep?
5. Hallucination — does it reference procedures or policies not in the knowledge base?

Fail the response (passed=false) if any major or critical issues are found."""


def check(
    ticket: Ticket,
    triage_result: TriageResult,
    proposed_response: str,
    client: Anthropic,
    model: str = "claude-sonnet-4-20250514",
) -> QualityResult:
    resp = client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"--- Ticket ---\nTitle: {ticket.title}\nDescription: {ticket.description}\n\n--- Assessment ---\nIntent: {triage_result.intent.value}\nSentiment: {triage_result.sentiment}\nPriority: {triage_result.priority.value}\n\n--- Proposed Response ---\n{proposed_response}",
            }
        ],
    )

    import json

    raw = resp.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.removeprefix("```json").removeprefix("```").split("```")[0].strip()
    data = json.loads(raw)

    return QualityResult(
        passed=data["passed"],
        score=data["score"],
        issues=[QualityIssue(**i) for i in data.get("issues", [])],
        improved_response=data.get("improved_response"),
    )
