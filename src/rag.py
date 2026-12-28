"""RAG com Chroma e Sentence-Transformers."""

from pathlib import Path
from typing import Any


class RAGError(RuntimeError):
    """Erro no armazenamento ou recuperação RAG."""


class RAGStore:
    def __init__(
        self,
        persist_dir: str,
        embedding_model_id: str,
        token: str | None = None,
        local_files_only: bool = False,
        collection_name: str = "recheia_docs",
    ) -> None:
        self.persist_dir = persist_dir
        self.embedding_model_id = embedding_model_id
        self.token = token
        self.local_files_only = local_files_only
        self.collection_name = collection_name
        self._embedding_model: Any | None = None
        self._collection: Any | None = None

    def _load(self) -> tuple[Any, Any]:
        if self._collection is not None and self._embedding_model is not None:
            return self._collection, self._embedding_model
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RAGError(
                "Dependências chromadb e sentence-transformers não instaladas."
            ) from exc

        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=self.persist_dir)
        self._collection = client.get_or_create_collection(self.collection_name)
        self._embedding_model = SentenceTransformer(
            self.embedding_model_id,
            token=self.token,
            local_files_only=self.local_files_only,
        )
        return self._collection, self._embedding_model

    def index_directory(self, directory: str) -> int:
        documents: list[str] = []
        ids: list[str] = []
        for path in sorted(Path(directory).rglob("*")):
            if path.is_file() and path.suffix.lower() in {".txt", ".md"}:
                text = path.read_text(encoding="utf-8").strip()
                if text:
                    documents.append(text)
                    ids.append(str(path.resolve()))
        if not documents:
            return 0
        collection, embedding_model = self._load()
        embeddings = embedding_model.encode(documents).tolist()
        collection.upsert(ids=ids, documents=documents, embeddings=embeddings)
        return len(documents)

    def retrieve(self, query: str, limit: int = 8) -> str:
        collection, embedding_model = self._load()
        if collection.count() == 0:
            return ""
        query_embedding = embedding_model.encode([query]).tolist()
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=min(max(limit, 1), collection.count()),
            include=["documents", "distances"],
        )
        documents = results.get("documents", [[]])[0]
        if not documents:
            return ""
        return "\n\n".join(documents)

