# Ticket Processing System

A multi-agent customer support ticket processing system that uses three specialized AI agents working together to triage, retrieve knowledge, and quality-check responses before routing to the appropriate handler.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Orchestrator                                 │
│  ┌──────────┐    ┌──────────────┐    ┌─────────────┐               │
│  │  Triage  │ →  │  Knowledge   │ →  │   Quality   │  →  Routing   │
│  │  Agent   │    │    Agent     │    │   Agent     │               │
│  └──────────┘    └──────────────┘    └─────────────┘               │
│       │               │                     │                      │
│  Intent/Sentiment   RAG Search         Tone/Safety                 │
│  Priority (1-5)     + Response         Accuracy Check              │
│                     Drafting                                       │
└─────────────────────────────────────────────────────────────────────┘
```

### Agents

| Agent | Role | Details |
|-------|------|---------|
| **Triage** | Classifier | Identifies intent (refund, complaint, technical, general), sentiment (very_negative → positive), and priority (1-5). Applies business rules: VIP customers and repeat complainants get priority bumps. |
| **Knowledge** | RAG Retriever | Embeds the ticket query using sentence-transformers, searches a FAISS/NumPy vector index of FAQ articles and past resolved tickets, then uses an LLM to generate a contextual response. |
| **Quality** | Reviewer | Evaluates the drafted response for tone, accuracy, completeness, safety, and hallucination. Scores 0-100. Can auto-repair failed responses and re-check them. |

### Routing Logic

| Condition | Action |
|-----------|--------|
| Priority ≥ 4 (urgent/critical) | Immediate human escalation (Agent pre-collects context) |
| Knowledge confidence < 0.3 | Human review with draft |
| QC passed | Auto-reply |
| QC failed → auto-repair passed | Auto-reply |
| QC failed → no repair possible | Human review with best-effort draft |

## Quick Start

### Prerequisites

- Python 3.11+
- [Anthropic API key](https://console.anthropic.com)

### Run with Docker

```bash
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

docker compose up -d
# Open http://localhost:8000
```

### Run locally

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Web UI
uvicorn app:app --host 0.0.0.0 --port 8000

# CLI demo
python main.py demo

# CLI single ticket
python main.py single
```

The first run will download the sentence-transformer model (~80MB) for vector embeddings.

## CLI Usage

```bash
# Process 5 sample tickets
python main.py demo

# Process one ticket interactively
python main.py single

# Batch from JSON
python main.py batch samples/tickets.json
```

## Web UI

Start the server and open `http://localhost:8000`:

1. Enter ticket details or click a demo preset
2. Watch each agent execute in real-time on the pipeline visualization
3. Review the routing decision and generated response

## Project Structure

```
ticket-agent/
├── app.py                  # FastAPI web server
├── main.py                 # CLI entry point
├── orchestrator.py         # Agent coordination & routing
├── models.py               # Data models
├── knowledge_base.py       # FAQ articles & past tickets
├── vector_store.py         # Vector search (sentence-transformers + NumPy)
├── agents/
│   ├── triage.py           # Triage agent (intent, sentiment, priority)
│   ├── knowledge.py        # Knowledge retrieval agent (RAG)
│   └── quality.py          # Quality check agent
├── static/
│   ├── index.html          # Web dashboard
│   ├── style.css           # Dashboard styles
│   └── app.js              # Dashboard logic
├── samples/
│   └── tickets.json        # Example batch input
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Tech Stack

- **LLM**: Anthropic Claude (via SDK)
- **Vector Search**: sentence-transformers (`all-MiniLM-L6-v2`) + NumPy
- **Backend**: FastAPI
- **Frontend**: Vanilla JS (no framework dependencies)
- **Infrastructure**: Docker / docker-compose
