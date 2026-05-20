"""Vector store for RAG — uses sentence-transformers for embedding + numpy for similarity search."""

from dataclasses import dataclass, field

import numpy as np

from models import KnowledgeArticle


@dataclass
class ScoredDocument:
    article: KnowledgeArticle
    score: float
    source: str = "faq"  # faq or resolved_ticket


class VectorStore:
    """Lightweight vector store using NumPy cosine similarity."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self.documents: list[ScoredDocument] = []
        self.embeddings: np.ndarray | None = None

    @property
    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def add_faq(self, articles: list[KnowledgeArticle]) -> None:
        """Add FAQ articles to the index."""
        for art in articles:
            self.documents.append(ScoredDocument(article=art, score=0.0, source="faq"))
        self._rebuild()

    def add_resolved_tickets(self, tickets: list[dict]) -> None:
        """Add resolved tickets as pseudo-articles."""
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
        texts = [
            f"{d.article.category}: {d.article.title}. {d.article.content}" for d in self.documents
        ]
        self.embeddings = self.model.encode(texts, show_progress_bar=False)

    def search(self, query: str, k: int = 5) -> list[ScoredDocument]:
        """Search for the k most relevant documents."""
        if not self.documents:
            return []

        query_embedding = self.model.encode([query], show_progress_bar=False)
        scores = np.dot(self.embeddings, query_embedding.T).flatten()
        top_indices = np.argsort(scores)[-k:][::-1]

        results = []
        for i in top_indices:
            self.documents[i].score = float(scores[i])
            results.append(self.documents[i])
        return results


# Global store — populated at startup
store = VectorStore()
