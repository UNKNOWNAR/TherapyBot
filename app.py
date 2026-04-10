"""
Streamlit UI for the Emotional Support Chatbot.
Premium dark-mode interface with glassmorphism, gradient accents, and calming aesthetics.
"""

import uuid
import streamlit as st
from pipeline import TherapyPipeline
from memory import PersonalMemory
from sessions_store import save_session, load_session, list_sessions

# Page config
st.set_page_config(
    page_title="TherapyBot — Emotional Support",
    page_icon="💜",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── Premium Dark UI ──────────────────────────────────────────────────────────
st.html("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
  /* ── Base ── */
  html, body, [class*="css"] {
      font-family: 'Inter', sans-serif;
  }
  .stApp {
      background: linear-gradient(135deg, #0d0d1a 0%, #12102b 50%, #0a0f1e 100%);
      min-height: 100vh;
  }

  /* ── Sidebar ── */
  [data-testid="stSidebar"] {
      background: rgba(255,255,255,0.03) !important;
      border-right: 1px solid rgba(139,92,246,0.15) !important;
      backdrop-filter: blur(20px);
  }
  [data-testid="stSidebar"] * {
      color: #c4b5fd !important;
  }
  [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2 {
      background: linear-gradient(135deg, #a78bfa, #818cf8);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      font-size: 1.1rem !important;
      font-weight: 700 !important;
  }
  [data-testid="stSidebar"] p {
      color: #9ca3af !important;
      font-size: 0.82rem !important;
      line-height: 1.55 !important;
  }

  /* ── New Session Button ── */
  [data-testid="stSidebar"] .stButton button {
      background: linear-gradient(135deg, #7c3aed, #4f46e5) !important;
      color: white !important;
      border: none !important;
      border-radius: 10px !important;
      font-weight: 600 !important;
      font-size: 0.85rem !important;
      padding: 0.55rem 1rem !important;
      transition: all 0.2s ease !important;
      box-shadow: 0 0 20px rgba(124,58,237,0.3) !important;
  }
  [data-testid="stSidebar"] .stButton button:hover {
      transform: translateY(-1px) !important;
      box-shadow: 0 0 30px rgba(124,58,237,0.5) !important;
  }

  /* ── Toggle ── */
  [data-testid="stToggle"] label {
      color: #9ca3af !important;
      font-size: 0.82rem !important;
  }

  /* ── Main title ── */
  h1 {
      background: linear-gradient(135deg, #a78bfa 0%, #818cf8 50%, #6ee7b7 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      font-size: 2rem !important;
      font-weight: 700 !important;
      text-align: center;
      padding: 1.5rem 0 0.5rem;
      letter-spacing: -0.5px;
  }

  /* ── Chat messages ── */
  [data-testid="stChatMessage"] {
      background: rgba(255,255,255,0.04) !important;
      border: 1px solid rgba(139,92,246,0.12) !important;
      border-radius: 16px !important;
      backdrop-filter: blur(10px) !important;
      margin-bottom: 0.75rem !important;
      padding: 0.75rem 1rem !important;
  }
  [data-testid="stChatMessage"][data-testid*="user"] {
      border-color: rgba(99,102,241,0.25) !important;
      background: rgba(99,102,241,0.08) !important;
  }
  [data-testid="stChatMessage"] p {
      color: #e2e8f0 !important;
      font-size: 0.95rem !important;
      line-height: 1.65 !important;
  }

  /* ── Chat input ── */
  [data-testid="stChatInput"] {
      background: rgba(255,255,255,0.05) !important;
      border: 1px solid rgba(139,92,246,0.3) !important;
      border-radius: 14px !important;
      backdrop-filter: blur(10px) !important;
  }
  [data-testid="stChatInput"]:focus-within {
      border-color: rgba(139,92,246,0.7) !important;
      box-shadow: 0 0 0 3px rgba(139,92,246,0.15) !important;
  }
  [data-testid="stChatInput"] textarea {
      color: #e2e8f0 !important;
      font-size: 0.92rem !important;
  }
  [data-testid="stChatInput"] textarea::placeholder {
      color: #6b7280 !important;
  }

  /* ── Expander (signal detection) ── */
  [data-testid="stExpander"] {
      background: rgba(124,58,237,0.06) !important;
      border: 1px solid rgba(124,58,237,0.2) !important;
      border-radius: 10px !important;
  }
  [data-testid="stExpander"] summary {
      color: #a78bfa !important;
      font-size: 0.8rem !important;
  }

  /* ── Dividers ── */
  hr {
      border-color: rgba(139,92,246,0.15) !important;
  }

  /* ── Disclaimer card ── */
  .disclaimer {
      font-size: 0.75rem !important;
      color: #6b7280 !important;
      padding: 10px 12px;
      border: 1px solid rgba(139,92,246,0.12);
      border-radius: 10px;
      background: rgba(255,255,255,0.02);
      line-height: 1.5;
  }
  .disclaimer strong {
      color: #a78bfa !important;
  }

  /* ── Subtitle ── */
  .subtitle {
      text-align: center;
      color: #6b7280;
      font-size: 0.88rem;
      margin-bottom: 1.5rem;
      letter-spacing: 0.01em;
  }

  /* ── Spinner ── */
  [data-testid="stSpinner"] {
      color: #a78bfa !important;
  }

  /* ── Scrollbar ── */
  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: rgba(139,92,246,0.3); border-radius: 4px; }
</style>
""")

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 💜 TherapyBot")
    st.markdown(
        "An AI companion trained to hear what you're *really* saying — "
        "detecting hidden distress, mirroring your words, and responding "
        "with genuine precision."
    )

    st.markdown("---")

    if st.button("✦ New Session", use_container_width=True):
        # Save current session before clearing
        if st.session_state.get("conversation_history"):
            save_session(
                st.session_state.session_id,
                st.session_state.conversation_history,
                st.session_state.signals,
            )
        st.session_state.clear()
        st.rerun()

    st.markdown("---")

    show_debug = st.toggle("🔍 Show Signal Detection", value=False)

    # ── Previous Sessions ────────────────────────────────────────────────────
    past_sessions = list_sessions()
    # Filter out current session
    current_id = st.session_state.get("session_id", "")
    past_sessions = [s for s in past_sessions if s["session_id"] != current_id]

    if past_sessions:
        st.markdown("---")
        st.markdown("**Previous Sessions**")
        for sess in past_sessions[:8]:  # Show last 8
            label = f"💬 {sess['title'][:38]}" if sess["title"] else "💬 Untitled"
            turns = sess["message_count"]
            caption = f"{turns} turn{'s' if turns != 1 else ''}"
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(label, key=f"sess_{sess['session_id']}", use_container_width=True, help=caption):
                    # Save current before switching
                    if st.session_state.get("conversation_history"):
                        save_session(
                            st.session_state.session_id,
                            st.session_state.conversation_history,
                            st.session_state.signals,
                        )
                    loaded = load_session(sess["session_id"])
                    if loaded:
                        st.session_state.clear()
                        st.session_state.session_id = loaded["session_id"]
                        st.session_state.conversation_history = loaded["conversation_history"]
                        st.session_state.signals = loaded["signals"]
                        st.session_state.pipeline = TherapyPipeline()
                        st.session_state.memory = PersonalMemory(loaded["session_id"])
                        st.rerun()

    st.markdown("---")
    st.markdown(
        '<div class="disclaimer">'
        "<strong>Disclaimer:</strong> TherapyBot is an AI companion, not a licensed "
        "therapist. If you're in crisis, please contact a mental health "
        "professional or call a helpline immediately."
        "</div>",
        unsafe_allow_html=True,
    )

# ── Session state ─────────────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = uuid.uuid4().hex[:16]

if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []

if "signals" not in st.session_state:
    st.session_state.signals = []

if "pipeline" not in st.session_state:
    st.session_state.pipeline = TherapyPipeline()

if "memory" not in st.session_state:
    st.session_state.memory = PersonalMemory(st.session_state.session_id)

# ── Main area ─────────────────────────────────────────────────────────────────
st.title("What's on your mind?")
st.markdown('<p class="subtitle">I\'m here to listen — say anything.</p>', unsafe_allow_html=True)

# Display conversation history
for i, msg in enumerate(st.session_state.conversation_history):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        if show_debug and msg["role"] == "assistant":
            signal_idx = i // 2
            if signal_idx < len(st.session_state.signals):
                with st.expander("Signal Detection", expanded=False):
                    st.code(st.session_state.signals[signal_idx])

# Chat input
user_input = st.chat_input("Share what's on your mind...")

if user_input:
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner(""):
            result = st.session_state.pipeline.process_message(
                user_message=user_input,
                conversation_history=st.session_state.conversation_history,
                memory=st.session_state.memory,
            )

        st.markdown(result["response"])

        if show_debug:
            with st.expander("Signal Detection", expanded=False):
                st.code(result["signal"])

    st.session_state.conversation_history.append(
        {"role": "user", "content": user_input}
    )
    st.session_state.conversation_history.append(
        {"role": "assistant", "content": result["response"]}
    )
    st.session_state.signals.append(result["signal"])

    # Auto-save after every reply
    save_session(
        st.session_state.session_id,
        st.session_state.conversation_history,
        st.session_state.signals,
    )
