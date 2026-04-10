"""
Therapist knowledge base retrieval from ChromaDB.
Queries the therapist_kb collection built by ingest.py.
"""

import os
import chromadb
from chromadb.utils import embedding_functions

CHROMA_DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = "therapist_kb"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


class TherapistRAG:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL
        )
        self.collection = self.client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=self.ef,
        )

    def query(self, user_message: str, n_results: int = 3) -> str:
        """
        Query therapist KB for relevant therapeutic responses.
        Returns formatted context string for injection into system prompt.
        """
        try:
            results = self.collection.query(
                query_texts=[user_message],
                n_results=n_results,
            )

            if not results.get("documents") or not results["documents"][0]:
                return ""

            context_parts = []
            for i, (doc, meta) in enumerate(
                zip(results["documents"][0], results["metadatas"][0]), 1
            ):
                topic = meta.get("topic", "general")
                title = meta.get("questionTitle", "")
                header = f"[Therapist Response {i} — Topic: {topic}]"
                if title:
                    header += f" (Re: {title})"
                context_parts.append(f"{header}\n{doc}")

            return "\n\n".join(context_parts)
        except Exception as e:
            # Fallback if ChromaDB fails (e.g. hasn't been ingested yet)
            print(f"Therapist RAG query error: {e}")
            return ""
