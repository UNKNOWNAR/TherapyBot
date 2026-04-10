"""
Main orchestration pipeline.
Wires: safety check → dual RAG → system prompt → Gemini LLM → post-processing → memory storage.
"""

import re
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from safety import check_crisis
from system_prompt import get_system_prompt
from therapist_rag import TherapistRAG
from memory import PersonalMemory

load_dotenv()


class TherapyPipeline:
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.7,
        )
        self.therapist_rag = TherapistRAG()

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
        result = self.llm.invoke(messages)
        raw_response = result.content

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
