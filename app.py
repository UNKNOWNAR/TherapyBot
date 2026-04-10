"""
Streamlit UI for the Emotional Support Chatbot.
Clean, calming interface with chat history, session management, and debug tools.
"""

import uuid
import streamlit as st
from pipeline import TherapyPipeline
from memory import PersonalMemory

# Page config
st.set_page_config(
    page_title="Emotional Support Companion",
    page_icon="\U0001f49c",
    layout="centered",
    initial_sidebar_state="expanded",
)

# Custom CSS for a warm, calming look
st.markdown("""
<style>
    .stApp {
        background-color: #f7f5f2;
    }
    .stChatMessage {
        border-radius: 12px;
    }
    [data-testid="stSidebar"] {
        background-color: #eee8e0;
    }
    .stChatInputContainer {
        border-color: #b8a9c9 !important;
    }
    h1 {
        color: #5a4a6b;
    }
    .disclaimer {
        font-size: 0.8em;
        color: #888;
        padding: 10px;
        border: 1px solid #ddd;
        border-radius: 8px;
        background-color: #faf8f5;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("Emotional Support Companion")
    st.markdown(
        "A conversational AI that listens carefully, detects what you're "
        "really feeling, and responds with personalized support grounded "
        "in real therapeutic techniques."
    )

    st.markdown("---")

    if st.button("New Session", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    st.markdown("---")

    # Debug toggle
    show_debug = st.toggle("Show Signal Detection", value=False)

    st.markdown("---")
    st.markdown(
        '<div class="disclaimer">'
        "<strong>Disclaimer:</strong> This is an AI companion, not a licensed "
        "therapist. If you are in crisis, please contact a mental health "
        "professional or call a helpline immediately."
        "</div>",
        unsafe_allow_html=True,
    )

# Initialize session state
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

# Main chat area
st.title("How are you feeling today?")

# Display conversation history
for i, msg in enumerate(st.session_state.conversation_history):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        # Show signal detection debug info for assistant messages
        if show_debug and msg["role"] == "assistant" and i // 2 < len(st.session_state.signals):
            signal_idx = i // 2
            if signal_idx < len(st.session_state.signals):
                with st.expander("Signal Detection", expanded=False):
                    st.code(st.session_state.signals[signal_idx])

# Chat input
user_input = st.chat_input("Share what's on your mind...")

if user_input:
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)

    # Process through pipeline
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

    # Update conversation history
    st.session_state.conversation_history.append(
        {"role": "user", "content": user_input}
    )
    st.session_state.conversation_history.append(
        {"role": "assistant", "content": result["response"]}
    )
    st.session_state.signals.append(result["signal"])
