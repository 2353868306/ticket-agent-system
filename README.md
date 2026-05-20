# Multi-Agent Ticket Processing System

A multi-agent system that automates customer ticket triage, knowledge retrieval, and quality-assured response generation.

## Architecture

```
Ticket → [Triage Agent] → [Priority Router] → [Knowledge Agent] → [Quality Agent] → Response
                              │                      │                    │
                              ↓                      ↓                    ↓
                         Intent +              FAQ + Past           Tone + Accuracy
                         Sentiment             Resolutions          + Completeness
                              │                      │                    │
                              └──────────────────────┴────────────────────┘
                                                    ↓
                                         Orchestrator decides:
                                         - Auto-reply (QC passed)
                                         - Human review (low confidence / QC failed)
                                         - Immediate escalation (urgent priority)
```

## Agents

| Agent | Role | Responsibility |
|-------|------|----------------|
| **Triage** | Classifier | Identifies intent (refund, complaint, technical, general), sentiment (very_negative→positive), and priority (1–5). Applies business rules: VIP → priority bump, repeat customer → priority bump. |
| **Knowledge** | RAG Retriever | Searches FAQ articles and past resolved tickets via semantic matching. Generates a draft response based on retrieved context. Returns confidence score; low confidence triggers human review. |
| **Quality** | Reviewer | Evaluates response for tone, accuracy, completeness, safety, hallucination. Scores 0–100. Auto-repairs the response and re-checks if initial QC fails. |

## Routing Logic

| Condition | Action |
|-----------|--------|
| Priority ≥ 4 (urgent/critical) | Immediate human escalation |
| Knowledge confidence < 0.3 | Human review |
| QC passed | Auto-reply |
| QC failed → auto-repair passed | Auto-reply |
| QC failed → no repair | Human review with draft |

## Getting Started

```bash
# 1. Clone
git clone <your-repo-url>
cd ticket-agent

# 2. Install
pip install -r requirements.txt

# 3. Set your API key
cp .env.example .env
# Edit .env with your Anthropic API key

# 4. Run demo
python main.py demo
```

## Usage

```bash
# Run demo with 5 sample tickets
python main.py demo

# Process a single ticket interactively
python main.py single

# Batch process from JSON file
python main.py batch tickets.json
```

### Batch JSON format

```json
[
  {
    "title": "Refund request",
    "description": "I want a refund for order #999",
    "customer_name": "Alice",
    "customer_tier": "regular",
    "previous_interactions": 0,
    "source": "email"
  }
]
```

## Project Structure

```
ticket-agent/
├── main.py                # CLI entry point
├── orchestrator.py        # Agent coordination & routing
├── models.py              # Data models
├── knowledge_base.py      # FAQ articles & past tickets
├── agents/
│   ├── triage.py          # Triage agent
│   ├── knowledge.py       # Knowledge retrieval agent
│   └── quality.py         # Quality check agent
├── requirements.txt
└── .env.example
```
