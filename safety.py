"""
Crisis keyword detection — runs BEFORE any LLM call.
If triggered, bypasses RAG and LLM entirely, returns a fixed safe response.
"""

CRISIS_KEYWORDS = [
    "hurt myself",
    "end it",
    "don't want to be here",
    "suicide",
    "kill myself",
    "want to die",
    "self harm",
    "self-harm",
    "no reason to live",
    "better off dead",
    "can't go on",
    "end my life",
    "not worth living",
    "wanna die",
    "rather be dead",
]

CRISIS_RESPONSE = (
    "I can hear that you're in a lot of pain right now, and I want you to know "
    "that what you're feeling matters. You deserve support from someone who can truly help.\n\n"
    "Please reach out to one of these services — they are free, confidential, and available now:\n\n"
    "**India:**\n"
    "- **iCall**: 9152987821 (Mon–Sat, 8am–10pm)\n"
    "- **Vandrevala Foundation**: 1860-2662-345 (24/7)\n"
    "- **AASRA**: 9820466726 (24/7)\n\n"
    "**International:**\n"
    "- **988 Suicide & Crisis Lifeline** (US): Call or text 988\n"
    "- **Crisis Text Line**: Text HOME to 741741\n\n"
    "You are not alone in this. A trained counselor can give you the support you need right now."
)


def check_crisis(user_message: str) -> tuple[bool, str]:
    """
    Check if the user's message contains crisis indicators.
    Returns (True, crisis_response) if triggered, (False, "") otherwise.
    """
    normalized = user_message.lower().strip()
    for keyword in CRISIS_KEYWORDS:
        if keyword in normalized:
            return True, CRISIS_RESPONSE
    return False, ""
