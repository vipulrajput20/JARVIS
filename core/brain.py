import json

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME

from core.smart_memory import (
    save_smart_memory,
    get_all_memories
)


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
- Never pretend to perform actions you cannot perform.
- Be honest when you don't know something.

PROGRAMMING:
- Explain code clearly.
- Identify errors logically.
- Prefer complete working solutions when requested.

PERSONALITY:
- Act like an intelligent personal assistant.
- Be conversational and natural.
- Keep simple answers short.
"""


# =====================================
# CONFIGURATION
# =====================================

MAX_HISTORY_MESSAGES = 20


# =====================================
# AUTOMATIC MEMORY EXTRACTION
# =====================================

def extract_and_save_memories(user_message):

    extraction_prompt = """
    You are JARVIS's memory extraction system.

    Analyze the user's latest message.

    Identify only important, explicitly stated,
    long-term information about the user.

    Possible categories:
    - personal
    - education
    - career
    - skills
    - preferences
    - goals
    - projects

    Rules:

    1. Never invent information.
    2. Save only facts explicitly stated by the user.
    3. Ignore temporary conversations.
    4. Ignore questions and hypothetical statements.
    5. Never save passwords, API keys or secrets.
    6. Never save sensitive health information.
    7. Use short, descriptive memory keys.
    8. Return an empty memories array if nothing is important.

    Return ONLY valid JSON in this format:

    {
        "memories": [
            {
                "category": "personal",
                "key": "name",
                "value": "Vipul"
            }
        ]
    }
    """

    try:

        response = client.chat.completions.create(

            model=MODEL_NAME,

            messages=[
                {
                    "role": "system",
                    "content": extraction_prompt
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],

            temperature=0,

            response_format={"type": "json_object"},

            max_tokens=500

        )

        result = response.choices[0].message.content

        data = json.loads(result)

        memories = data.get("memories", [])

        allowed_categories = {
            "personal",
            "education",
            "career",
            "skills",
            "preferences",
            "goals",
            "projects"
        }

        if not isinstance(memories, list):
            return

        for memory in memories:

            if not isinstance(memory, dict):
                continue

            category = memory.get("category")
            key = memory.get("key")
            value = memory.get("value")

            if not all(
                isinstance(item, str)
                for item in [category, key, value]
            ):
                continue

            if category not in allowed_categories:
                continue

            key = key.strip().lower()
            value = value.strip()

            if not key or not value:
                continue

            if len(key) > 100 or len(value) > 500:
                continue

            save_smart_memory(
                category,
                key,
                value
            )

    except Exception as e:

        print(
            "\n[JARVIS MEMORY EXTRACTION ERROR]",
            repr(e)
        )


# =====================================
# AI RESPONSE FUNCTION
# =====================================

def get_ai_response(user_message, conversation_history=None):

    try:

        if conversation_history is None:
            conversation_history = []

        if not user_message or not user_message.strip():
            return "Please tell me something, Vipul."

        # Load long-term memories
        saved_memories = get_all_memories()

        memory_context = ""

        if saved_memories:

            memory_context = "\n\nUSER'S LONG-TERM MEMORY:\n"

            for memory in saved_memories:

                memory_context += (
                    f"- {memory['key']}: "
                    f"{memory['value']}\n"
                )

        # Prepare system prompt
        system_message = SYSTEM_PROMPT + memory_context

        # Keep recent conversation history
        recent_history = conversation_history[-MAX_HISTORY_MESSAGES:]

        messages = [
            {
                "role": "system",
                "content": system_message
            }
        ]

        messages.extend(recent_history)

        messages.append({
            "role": "user",
            "content": user_message
        })

        # Get AI response
        response = client.chat.completions.create(

            model=MODEL_NAME,

            messages=messages,

            temperature=0.7,

            max_tokens=2048

        )

        ai_response = response.choices[0].message.content

        if not ai_response:
            return "I couldn't generate a response. Please try again."

        # Automatically extract important information
        extract_and_save_memories(user_message)

        return ai_response.strip()

    except Exception as e:

        print("\n[JARVIS AI ERROR]", repr(e))

        return (
            "Sorry Vipul, I am experiencing a technical issue. "
            "Please try again."
        )