"""Vector store for RAG — supports sentence-transformers (online) or keyword fallback (offline)."""

from dataclasses import dataclass, field

from models import KnowledgeArticle


@dataclass
class ScoredDocument:
    article: KnowledgeArticle
    score: float
    source: str = "faq"


# ── Keyword fallback scorer ─────────────────────────────────────────
def _keyword_score(query: str, document: str) -> float:
    """Simple TF-like score: count how many query tokens appear in the document."""
    qtokens = set(query.lower().split())
    dtokens = document.lower().split()
    if not qtokens:
        return 0.0
    matches = sum(1 for t in dtokens if t in qtokens)
    return matches / (len(dtokens) + 5)  # smooth


class VectorStore:
    """Lightweight vector store. Uses sentence-transformers if available, else keyword fallback."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._model_available = False
        self.documents: list[ScoredDocument] = []
        self.embeddings = None

    def _load_model(self) -> bool:
        """Attempt to load the sentence-transformer model."""
        if self._model is not None:
            return self._model_available
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            self._model_available = True
        except Exception:
            self._model = None
            self._model_available = False
        return self._model_available

    def add_faq(self, articles: list[KnowledgeArticle]) -> None:
        for art in articles:
            self.documents.append(ScoredDocument(article=art, score=0.0, source="faq"))
        self._rebuild()

    def add_resolved_tickets(self, tickets: list[dict]) -> None:
        for t in tickets:
            art = KnowledgeArticle(
                id=t["id"],
                title=t["title"],
                content=f"Issue: {t['description']}\nResolution: {t['resolution']}",
                category="resolved",
            )
            self.documents.append(ScoredDocument(article=art, score=0.0, source="resolved_ticket"))
        self._rebuild()

    def _rebuild(self) -> None:
        if self._load_model():
            texts = [f"{d.article.category}: {d.article.title}. {d.article.content}" for d in self.documents]
            self.embeddings = self._model.encode(texts, show_progress_bar=False)

    def search(self, query: str, k: int = 5) -> list[ScoredDocument]:
        if not self.documents:
            return []

        if self._load_model():
            # ── Vector search ──
            import numpy as np

            query_embedding = self._model.encode([query], show_progress_bar=False)
            scores = np.dot(self.embeddings, query_embedding.T).flatten()
            top_indices = np.argsort(scores)[-k:][::-1]
            results = []
            for i in top_indices:
                self.documents[i].score = float(scores[i])
                results.append(self.documents[i])
            return results
        else:
            # ── Keyword fallback ──
            scored = []
            for doc in self.documents:
                text = f"{doc.article.title} {doc.article.content} {doc.article.category} {' '.join(doc.article.keywords)}"
                score = _keyword_score(query, text)
                scored.append((doc, score))
            scored.sort(key=lambda x: x[1], reverse=True)
            results = []
            for doc, score in scored[:k]:
                doc.score = score
                results.append(doc)
            return results

    @property
    def mode(self) -> str:
        return "vector" if self._load_model() else "keyword"


# Global store
store = VectorStore()
