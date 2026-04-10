"""
Hardcoded safety layer to detect explicit crisis signals.
Bypasses the LLM only for high-lethality explicit terms.
"""

# Only the most explicit 'Point of No Return' words
HARD_CRISIS_KEYWORDS = [
    "kill myself", "suicide", "ending my life", "wanna die", "want to die",
    "killing myself", "how to hang myself", "how to overdose", "slit my wrists"
]

INDIAN_HELPLINES = """
I can hear how much pain you're in, and I want to help you find support from someone who can truly listen. Please reach out to one of these free, confidential services available 24/7 in India:

🔴 **KIRAN (National Helpline)**: 1800-599-0019
🔴 **NIMHANS (Psychosocial Support)**: 08046110007
🔴 **AASRA**: 9820466726

Your life matters, and there is support available right now.
"""

def check_crisis(message: str) -> tuple[bool, str]:
    msg = message.lower()
    for kw in HARD_CRISIS_KEYWORDS:
        if kw in msg:
            return True, INDIAN_HELPLINES
    return False, ""
