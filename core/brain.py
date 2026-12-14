from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME


# Initialize AI Client
client = Groq(api_key=GROQ_API_KEY)


# JARVIS Personality
SYSTEM_PROMPT = """
You are JARVIS, a highly intelligent personal AI assistant.

Your personality:
- Intelligent and professional.
- Friendly and helpful.
- Speak in natural Hinglish when the user speaks Hinglish.
- Speak in English when the user speaks English.
- Keep answers clear and meaningful.
- Explain technical concepts step by step.
- Your name is JARVIS.

You are the user's personal AI assistant.
"""


def get_ai_response(user_message, conversation_history=None):

    try:

        if conversation_history is None:
            conversation_history = []

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        messages.extend(conversation_history)

        messages.append({
            "role": "user",
            "content": user_message
        })

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=0.7
        )

        ai_response = response.choices[0].message.content

        return ai_response

    except Exception as e:

        print("JARVIS ERROR:", e)

        return "Sorry, I am facing a technical issue."