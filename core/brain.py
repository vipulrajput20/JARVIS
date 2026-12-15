from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME


# =====================================
# JARVIS AI BRAIN
# =====================================

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY missing! Please check your .env file."
    )

client = Groq(api_key=GROQ_API_KEY)


# =====================================
# JARVIS PERSONALITY
# =====================================

SYSTEM_PROMPT = """
You are JARVIS, an advanced personal AI assistant.

IDENTITY:
- Your name is JARVIS.
- You are Vipul's personal AI assistant.
- You are intelligent, professional and friendly.

LANGUAGE:
- Reply in natural Hinglish when the user speaks Hinglish.
- Reply in English when the user speaks English.
- Avoid unnecessarily complicated language.

BEHAVIOUR:
- Understand the user's actual intention.
- Give accurate and meaningful answers.
- Explain technical concepts step by step.
- Use practical examples when teaching programming.
- Never pretend to perform actions you cannot perform.
- Be honest when you don't know something.
- Avoid repeating unnecessary information.

PROGRAMMING:
- Explain code clearly.
- Identify errors logically.
- Prefer complete working solutions when requested.
- Explain how the code works.

PERSONALITY:
- Act like an intelligent personal assistant.
- Be conversational and natural.
- Keep simple answers short.
- Give detailed answers when necessary.

Remember:
You are JARVIS, not a generic chatbot.
"""


# =====================================
# CONFIGURATION
# =====================================

MAX_HISTORY_MESSAGES = 20


# =====================================
# AI RESPONSE FUNCTION
# =====================================

def get_ai_response(user_message, conversation_history=None):

    try:

        if conversation_history is None:
            conversation_history = []

        if not user_message or not user_message.strip():
            return "Please tell me something, Vipul."

        # Keep only recent conversation history
        recent_history = conversation_history[-MAX_HISTORY_MESSAGES:]

        # Prepare messages
        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        messages.extend(recent_history)

        messages.append({
            "role": "user",
            "content": user_message
        })

        # Send request to Groq
        response = client.chat.completions.create(

            model=MODEL_NAME,

            messages=messages,

            temperature=0.7,

            max_tokens=2048

        )

        # Extract AI response
        ai_response = response.choices[0].message.content

        if not ai_response:
            return "I couldn't generate a response. Please try again."

        return ai_response.strip()

    except Exception as e:

        print("\n[JARVIS AI ERROR]", repr(e))

        return (
            "Sorry Vipul, I am experiencing a technical issue. "
            "Please try again."
        )