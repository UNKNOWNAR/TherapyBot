"""
Personal memory module — per-session dynamic RAG.
Stores entities, emotional states, events, and timestamps
extracted from each conversation turn.
"""

import os
import uuid
from datetime import datetime

import chromadb
from chromadb.utils import embedding_functions

CHROMA_DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

EXTRACTION_PROMPT = """Analyze this conversation turn and extract structured information.

User said: "{user_message}"
Assistant responded: "{bot_response}"

Extract the following (respond in EXACTLY this JSON format, no extra text):
{{
  "summary": "<1-2 sentence summary of what was discussed>",
  "entity": "<main person, thing, or concept mentioned, or 'none'>",
  "emotional_state": "<the user's emotional state detected, e.g. anxious, sad, frustrated, hopeful>",
  "linked_event": "<specific event mentioned, or 'none'>"
}}"""


class PersonalMemory:
    def __init__(self, session_id: str):
        # We now use a GLOBAL collection for the user to ensure cross-session continuity
        # while keeping the session_id available for metadata if needed.
        self.collection_name = "user_permanent_memory"
        self.client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.ef,
            metadata={"hnsw:space": "cosine"},
        )
        self.session_id = session_id

    def store(self, user_message: str, bot_response: str, llm_client) -> None:
        """
        Extract entities/emotions/events from the turn using a lightweight
        LLM call, then store in the personal memory collection.
        """
        extraction_input = EXTRACTION_PROMPT.format(
            user_message=user_message,
            bot_response=bot_response,
        )

        try:
            from langchain_core.messages import HumanMessage
            result = llm_client.invoke([HumanMessage(content=extraction_input)])
            raw = result.content.strip()

            # Parse JSON from response (handle markdown code blocks)
            if "```" in raw:
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            import json
            extracted = json.loads(raw)
        except Exception:
            # Fallback: store a basic summary without LLM extraction
            extracted = {
                "summary": f"User said: {user_message[:200]}",
                "entity": "none",
                "emotional_state": "unknown",
                "linked_event": "none",
            }

        doc_id = f"mem_{uuid.uuid4().hex[:12]}"
        timestamp = datetime.now().isoformat()

        # We store the raw user message + summary to ensure maximum recall accuracy
        full_document = f"User said: {user_message}\nSummary: {extracted.get('summary', '')}"

        self.collection.add(
            documents=[full_document],
            metadatas=[{
                "entity": extracted.get("entity", "none"),
                "emotional_state": extracted.get("emotional_state", "unknown"),
                "timestamp": timestamp,
                "linked_event": extracted.get("linked_event", "none"),
            }],
            ids=[doc_id],
        )

    def recall(self, user_message: str, n_results: int = 3) -> str:
        """
        Query personal memory for relevant context from earlier in the conversation.
        Returns formatted string for injection into system prompt.
        """
        try:
            count = self.collection.count()
            if count == 0:
                return ""

            actual_n = min(n_results, count)

            results = self.collection.query(
                query_texts=[user_message],
                n_results=actual_n,
            )

            if not results["documents"] or not results["documents"][0]:
                return ""

            memory_parts = []
            for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
                entity = meta.get("entity", "none")
                emotion = meta.get("emotional_state", "unknown")
                event = meta.get("linked_event", "none")

                parts = [f"- {doc}"]
                details = []
                if entity != "none":
                    details.append(f"entity: {entity}")
                if emotion != "unknown":
                    details.append(f"emotion: {emotion}")
                if event != "none":
                    details.append(f"event: {event}")
                if details:
                    parts.append(f"  ({', '.join(details)})")

                memory_parts.append("".join(parts))

            return "\n".join(memory_parts)

        except Exception as e:
            # Catches ChromaDB InternalError when HNSW index doesn't exist yet
            # gracefully degrades if there are no vectors stored yet.
            return ""
