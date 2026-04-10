"""
Main orchestration pipeline.
Wires: safety check → dual RAG → system prompt → LLM → post-processing → memory storage.
"""

import re
import os
import time
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from safety import check_crisis
from system_prompt import get_system_prompt
from therapist_rag import TherapistRAG
from memory import PersonalMemory

load_dotenv()

# ── Model switch ──────────────────────────────────────────────────────────────
# For TESTING  → USE_GROQ = True   (14,400 req/day free, blazing fast)
# For DEMO DAY → USE_GROQ = False  (Gemini 2.5 Flash, fresh daily quota)
USE_GROQ = True


class TherapyPipeline:
    def __init__(self):
        if USE_GROQ:
            self.llm = ChatGroq(
                model="llama-3.3-70b-versatile",
                api_key=os.getenv("GROQ_API_KEY"),
                temperature=0.7,
            )
        else:
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                google_api_key=os.getenv("GOOGLE_API_KEY"),
                temperature=0.7,
            )
        self.therapist_rag = TherapistRAG()

    def _invoke_with_retry(self, messages, retries: int = 3) -> str:
        """Invoke LLM with exponential backoff on 429 rate-limit errors."""
        for attempt in range(retries):
            try:
                result = self.llm.invoke(messages)
                return result.content
            except Exception as e:
                err = str(e)
                if "429" in err or "RESOURCE_EXHAUSTED" in err:
                    wait = (attempt + 1) * 15  # 15s, 30s, 45s
                    print(f"Rate limited. Retrying in {wait}s... (attempt {attempt+1}/{retries})")
                    time.sleep(wait)
                else:
                    raise
        raise RuntimeError("LLM rate limit not resolved after retries. Please wait a few minutes.")

    def process_message(
        self,
        user_message: str,
        conversation_history: list[dict],
        memory: PersonalMemory,
    ) -> dict:
        """
        Process a user message through the full pipeline.
        Returns dict with 'response' (clean text) and 'signal' (debug info).
        """
        # 1. Safety check — runs BEFORE everything else
        is_crisis, crisis_response = check_crisis(user_message)
        if is_crisis:
            return {"response": crisis_response, "signal": "[CRISIS DETECTED]"}

        # 2. Dual RAG retrieval
        therapist_context = self.therapist_rag.query(user_message)
        memory_context = memory.recall(user_message)

        # 3. Build system prompt
        system_prompt = get_system_prompt(therapist_context, memory_context)

        # 4. Build message list with full conversation history
        messages = [SystemMessage(content=system_prompt)]
        for turn in conversation_history:
            if turn["role"] == "user":
                messages.append(HumanMessage(content=turn["content"]))
            elif turn["role"] == "assistant":
                messages.append(AIMessage(content=turn["content"]))
        messages.append(HumanMessage(content=user_message))

        # 5. LLM call
        raw_response = self._invoke_with_retry(messages)


        # 6. Post-process — extract [SIGNAL] tag and clean response
        signal = ""
        signal_match = re.search(r"\[SIGNAL:.*?\]", raw_response)
        if signal_match:
            signal = signal_match.group(0)
            clean_response = raw_response[signal_match.end():].strip()
        else:
            clean_response = raw_response.strip()
            signal = "[SIGNAL: not detected]"

        # 7. Store memory (uses lightweight LLM call for extraction)
        try:
            memory.store(user_message, clean_response, self.llm)
        except Exception:
            pass  # Memory storage failure shouldn't break the conversation

        return {"response": clean_response, "signal": signal}
