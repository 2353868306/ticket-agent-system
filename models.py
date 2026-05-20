from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum, StrEnum
from typing import Literal


class Intent(StrEnum):
    REFUND = "refund"
    COMPLAINT = "complaint"
    TECHNICAL = "technical"
    GENERAL = "general"
    UNKNOWN = "unknown"


class Priority(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


Sentiment = Literal["very_negative", "negative", "neutral", "positive"]


@dataclass
class Ticket:
    title: str
    description: str
    customer_name: str = ""
    customer_tier: str = "regular"
    previous_interactions: int = 0
    source: str = "web"
    id: str = field(default_factory=lambda: f"TKT-{uuid.uuid4().hex[:8].upper()}")
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def full_text(self) -> str:
        return f"{self.title}\n{self.description}"


@dataclass
class TriageResult:
    intent: Intent
    priority: Priority
    sentiment: Sentiment
    reasoning: str
    summary: str


@dataclass
class KnowledgeArticle:
    id: str
    title: str
    content: str
    category: str
    keywords: list[str] = field(default_factory=list)


@dataclass
class KnowledgeResult:
    relevant_articles: list[KnowledgeArticle]
    suggested_response: str
    confidence: float


@dataclass
class QualityIssue:
    severity: Literal["minor", "major", "critical"]
    description: str


@dataclass
class QualityResult:
    passed: bool
    score: int  # 0-100
    issues: list[QualityIssue]
    improved_response: str | None = None


RoutingAction = Literal["auto_reply", "human_review", "human_immediate"]

AgentName = Literal["triage", "knowledge", "quality"]


@dataclass
class TraceStep:
    agent: AgentName
    status: Literal["running", "completed", "failed"]
    input_data: dict | None = None
    output_data: dict | None = None
    latency_ms: float | None = None
    error: str | None = None


@dataclass
class OrchestrationResult:
    ticket: Ticket
    triage: TriageResult
    knowledge: KnowledgeResult | None
    quality: QualityResult | None
    routing_action: RoutingAction
    final_response: str | None
    latency_ms: float
    trace: list[TraceStep] = field(default_factory=list)
