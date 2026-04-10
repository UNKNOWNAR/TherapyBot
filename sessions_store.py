"""
Session persistence — save/load conversation history per session to disk.
Each session is stored as a JSON file in the `sessions/` directory.
"""

import json
import os
from datetime import datetime

SESSIONS_DIR = os.path.join(os.path.dirname(__file__), "sessions")


def _ensure_dir():
    os.makedirs(SESSIONS_DIR, exist_ok=True)


def save_session(session_id: str, conversation_history: list, signals: list) -> None:
    """Save the current session's conversation history to disk."""
    if not conversation_history:
        return
    _ensure_dir()

    # Generate a title from the first user message
    first_user = next(
        (m["content"] for m in conversation_history if m["role"] == "user"), ""
    )
    title = first_user[:60] + ("..." if len(first_user) > 60 else "")

    data = {
        "session_id": session_id,
        "created_at": datetime.now().isoformat(),
        "title": title,
        "conversation_history": conversation_history,
        "signals": signals,
    }

    path = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_session(session_id: str) -> dict | None:
    """Load a session from disk. Returns None if not found."""
    path = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_sessions() -> list[dict]:
    """Return all saved sessions sorted by most recent first."""
    _ensure_dir()
    sessions = []
    for fname in os.listdir(SESSIONS_DIR):
        if fname.endswith(".json"):
            path = os.path.join(SESSIONS_DIR, fname)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    sessions.append({
                        "session_id": data["session_id"],
                        "title": data.get("title", "Untitled"),
                        "created_at": data.get("created_at", ""),
                        "message_count": len(data.get("conversation_history", [])) // 2,
                    })
            except Exception:
                continue
    return sorted(sessions, key=lambda s: s["created_at"], reverse=True)


def delete_session(session_id: str) -> None:
    """Delete a saved session from disk."""
    path = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    if os.path.exists(path):
        os.remove(path)
