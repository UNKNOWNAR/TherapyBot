"""
One-time ingestion script: Load CounselChat from HuggingFace,
chunk therapist responses, embed into ChromaDB therapist_kb collection,
and extract gold examples for the system prompt.
"""

import json
import os
import chromadb
from chromadb.utils import embedding_functions
from datasets import load_dataset
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHROMA_DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = "therapist_kb"
GOLD_EXAMPLES_PATH = os.path.join(os.path.dirname(__file__), "gold_examples.json")

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 800       # ~200 tokens
CHUNK_OVERLAP = 80     # ~20 tokens


def ingest():
    print("Loading CounselChat dataset from HuggingFace...")
    dataset = load_dataset("nbertagnolli/counsel-chat", split="train")
    print(f"Loaded {len(dataset)} rows")

    # Filter: non-empty answers with upvotes
    filtered = [
        row for row in dataset
        if row.get("answerText") and len(row["answerText"].strip()) > 50
    ]
    print(f"After filtering: {len(filtered)} quality rows")

    # Setup ChromaDB
    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL
    )

    # Check if collection already exists
    existing = [c.name for c in client.list_collections()]
    if COLLECTION_NAME in existing:
        print(f"Collection '{COLLECTION_NAME}' already exists. Deleting and re-creating...")
        client.delete_collection(COLLECTION_NAME)

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}
    )

    # Chunk and embed
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    documents = []
    metadatas = []
    ids = []
    doc_id = 0

    for row in filtered:
        answer = row["answerText"].strip()
        topic = row.get("topic", "general") or "general"
        title = row.get("questionTitle", "") or ""
        upvotes = row.get("upvotes", 0) or 0

        chunks = splitter.split_text(answer)
        for chunk in chunks:
            documents.append(chunk)
            metadatas.append({
                "topic": topic,
                "questionTitle": title,
                "upvotes": int(upvotes),
            })
            ids.append(f"doc_{doc_id}")
            doc_id += 1

    # Batch insert (ChromaDB limit: 41666 per batch)
    BATCH_SIZE = 5000
    for i in range(0, len(documents), BATCH_SIZE):
        end = min(i + BATCH_SIZE, len(documents))
        collection.add(
            documents=documents[i:end],
            metadatas=metadatas[i:end],
            ids=ids[i:end],
        )
        print(f"Inserted batch {i//BATCH_SIZE + 1}: docs {i}-{end-1}")

    print(f"Total chunks in therapist_kb: {collection.count()}")

    # Extract gold examples
    _extract_gold_examples(filtered)


def _extract_gold_examples(filtered_rows):
    """Select top 6 highest-quality Q&A pairs across diverse topics."""
    # Sort by upvotes descending
    sorted_rows = sorted(
        filtered_rows,
        key=lambda r: r.get("upvotes", 0) or 0,
        reverse=True
    )

    # Pick top entries ensuring topic diversity
    seen_topics = set()
    gold = []

    for row in sorted_rows:
        topic = row.get("topic", "general") or "general"
        if topic in seen_topics and len(gold) < 12:
            continue  # skip duplicate topics early, allow later if needed

        question = row.get("questionText", "") or row.get("questionTitle", "")
        answer = row.get("answerText", "")

        if not question or not answer or len(answer.strip()) < 100:
            continue

        # Truncate very long answers for the few-shot prompt
        answer_text = answer.strip()
        if len(answer_text) > 600:
            answer_text = answer_text[:600] + "..."

        gold.append({
            "question": question.strip(),
            "answer": answer_text,
            "topic": topic,
        })
        seen_topics.add(topic)

        if len(gold) >= 6:
            break

    # If we didn't get 6 diverse topics, fill with remaining top entries
    if len(gold) < 6:
        for row in sorted_rows:
            if len(gold) >= 6:
                break
            question = row.get("questionText", "") or row.get("questionTitle", "")
            answer = row.get("answerText", "")
            if not question or not answer:
                continue
            answer_text = answer.strip()
            if len(answer_text) > 600:
                answer_text = answer_text[:600] + "..."
            entry = {
                "question": question.strip(),
                "answer": answer_text,
                "topic": row.get("topic", "general") or "general",
            }
            if entry not in gold:
                gold.append(entry)

    with open(GOLD_EXAMPLES_PATH, "w", encoding="utf-8") as f:
        json.dump(gold, f, indent=2, ensure_ascii=False)

    print(f"Saved {len(gold)} gold examples to {GOLD_EXAMPLES_PATH}")
    for i, ex in enumerate(gold, 1):
        print(f"  {i}. [{ex['topic']}] {ex['question'][:60]}...")


if __name__ == "__main__":
    ingest()
