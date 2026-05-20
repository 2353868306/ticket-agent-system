# Ticket Processing System

A multi-agent system that automates customer support ticket triage, knowledge retrieval, and quality-assured response generation. Built with three specialized AI agents working in sequence — each with a distinct responsibility, coordinated by an orchestrator.

![Architecture](https://img.shields.io/badge/architecture-multi--agent-7c5cfc)
![Runtime](https://img.shields.io/badge/runtime-python_3.11-3776AB)
![LLM](https://img.shields.io/badge/llm-claude_sonnet-5B7CFA)
![UI](https://img.shields.io/badge/ui-tailwind_cdn-06B6D4)

---

## How It Works

```
Ticket → ┌──────────┐    ┌──────────────┐    ┌───────────┐    ┌─────────┐
         │  Triage  │ →  │  Knowledge   │ →  │  Quality  │ →  │ Routing │
         │  Agent   │    │    Agent     │    │  Agent    │    │         │
         └──────────┘    └──────────────┘    └───────────┘    └─────────┘
              │                │                   │                │
         Intent/Sentiment  RAG Vector          Tone/Safety     Auto-reply
         Priority (1-5)    Search + Draft      Accuracy        Human review
                                                     Hallucination  Escalation
```

### Agents

| Agent | Role | What it does |
|-------|------|-------------|
| **Triage** | Classifier | Analyzes ticket title and description to identify intent (`refund`, `complaint`, `technical`, `general`), sentiment (`very_negative` → `positive`), and priority (1–5). Applies business rules — VIP customers and repeat complainants get automatic priority bumps. |
| **Knowledge** | RAG Retriever | Embeds the ticket query via sentence-transformers, performs vector similarity search against a knowledge base of FAQ articles and past resolved tickets, then uses an LLM to generate a contextual draft response. Falls back to keyword matching when the embedding model is unavailable. |
| **Quality** | Reviewer | Evaluates the draft response on tone, accuracy, completeness, safety, and hallucination. Outputs a score (0–100). On failure, automatically repairs the response and re-checks — only routes to human review if repair also fails. |

### Routing Logic

| Scenario | Action |
|----------|--------|
| Priority ≥ 4 (urgent / critical) | → Immediate escalation, agent pre-collects customer context for human |
| Knowledge confidence < 0.3 | → Human review with best-effort draft |
| Quality check passed | → Auto-reply |
| Quality check failed → repair passed | → Auto-reply |
| Quality check failed → repair also failed | → Human review with improved draft |

---

## Quick Start

### Prerequisites

- Python 3.11+
- [Anthropic API key](https://console.anthropic.com)

### Docker

```bash
git clone https://github.com/<your>/ticket-agent
cd ticket-agent

cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

docker compose up -d
# Open http://localhost:8000
```

### Local

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Web dashboard
uvicorn app:app --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000) — you'll see the dashboard with demo presets ready to try.

> The first run auto-downloads a sentence-transformer model (~80 MB) for vector embeddings. If the download fails (e.g. in China), the system falls back to keyword matching — no configuration needed.

### CLI

```bash
# Run 5 sample tickets
python main.py demo

# Interactive single ticket
python main.py single

# Batch from JSON file
python main.py batch samples/tickets.json
```

---

## Web Dashboard

The dashboard provides a visual walkthrough of the entire pipeline:

1. **Input panel** — Enter ticket details or click a demo preset (Billing, Bug, Password, Shipping)
2. **Pipeline visualization** — Four connected nodes with SVG progress rings animate through each agent's execution
3. **Trace timeline** — After processing, a step-by-step log shows each agent's decision, confidence, and matched articles
4. **Response card** — The final auto-generated reply or a note that human review is needed
5. **Metrics bar** — Latency, QC score, article count, and detected intent at a glance

![Dashboard](https://img.shields.io/badge/UI-Tailwind_CDN-38bdf8)

---

## Project Structure

```
ticket-agent/
├── app.py                   # FastAPI server (REST API + static files)
├── main.py                  # CLI entry point (demo / single / batch)
├── orchestrator.py          # Agent coordination, routing, trace logging
├── models.py                # Data models (Ticket, AgentResult, etc.)
├── knowledge_base.py        # 8 FAQ articles + 5 resolved tickets
├── vector_store.py          # Vector search (sentence-transformers / keyword fallback)
│
├── agents/
│   ├── triage.py            # Intent, sentiment, and priority classification
│   ├── knowledge.py         # RAG retrieval + response drafting
│   └── quality.py           # Response evaluation and auto-repair
│
├── static/
│   ├── index.html           # Dashboard (Tailwind CSS via CDN)
│   ├── style.css            # Custom animations + pipe states
│   └── app.js               # Frontend logic
│
├── samples/
│   └── tickets.json         # Example batch input
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | Anthropic Claude (Sonnet 4) via SDK |
| Vector search | sentence-transformers (`all-MiniLM-L6-v2`) + NumPy |
| Backend | FastAPI |
| Frontend | Tailwind CSS (CDN), vanilla JS |
| Runtime | Python 3.11 |
| Infra | Docker / docker-compose |

---

## License

MIT
