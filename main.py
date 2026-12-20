
from core.brain import get_ai_response
from core.voice import speak

from core.memory import (
    initialize_memory,
    save_message,
    load_memory
)

from core.smart_memory import initialize_smart_memory
from core.commands import handle_command, web_search_command


print("\n================================")
print("       J.A.R.V.I.S. AI")
print("================================")


# =====================================
# INITIALIZE DATABASES
# =====================================

initialize_memory()
initialize_smart_memory()


# =====================================
# LOAD CONVERSATION HISTORY
# =====================================

conversation_history = load_memory(limit=20)

print(
    f"\n[MEMORY] "
    f"{len(conversation_history)} previous messages loaded."
)


# =====================================
# WELCOME MESSAGE
# =====================================

welcome = "Hello! I am JARVIS. How can I help you?"

print("\nJARVIS:", welcome)
speak(welcome)


# =====================================
# AUTOMATIC WEB SEARCH DETECTION
# =====================================

def should_search_web(user_input):

    """
    Detect whether the user needs current internet information.
    """

    text = user_input.lower().strip()

    search_keywords = [

        "latest",
        "today",
        "current",
        "currently",
        "recent",
        "news",
        "updates",
        "update",
        "2026",
        "2027",
        "price",
        "weather",
        "score",
        "result",
        "voting",
        "election",
        "release date",
        "launched",
        "launch",
        "stock market",
        "share price",
        "exchange rate",
        "trending",
        "this week",
        "right now",

        "aaj",
        "abhi",
        "taaza",
        "taza",
        "nayi news",
        "latest news",
        "kya chal raha",
        "kitne vote",
        "kaun jeet",
        "result kab",
        "naya version",
        "current price",
        "aaj ka",
        "aaj ki",
        "aaj ke",
        "abhi ka",
        "abhi ki",
        "abhi ke"
    ]

    return any(
        keyword in text
        for keyword in search_keywords
    )


# =====================================
# MAIN JARVIS LOOP
# =====================================

while True:

    user_input = input("\nYou: ").strip()

    if user_input.lower() in ["exit", "quit", "bye"]:

        goodbye = "Goodbye! Have a great day!"

        print("\nJARVIS:", goodbye)
        speak(goodbye)

        break

    if not user_input:
        continue

    print("\nJARVIS: Thinking...")

    # =================================
    # STEP 1: MANUAL COMMANDS
    # =================================

    command_response = handle_command(user_input)

    if command_response is not None:

        response = command_response

    # =================================
    # STEP 2: AUTOMATIC WEB SEARCH
    # =================================

    elif should_search_web(user_input):

        print("\n[JARVIS] Current information detected.")

        response = web_search_command(user_input)

    # =================================
    # STEP 3: NORMAL AI RESPONSE
    # =================================

    else:

        response = get_ai_response(
            user_input,
            conversation_history
        )

    # =================================
    # DISPLAY AND SPEAK RESPONSE
    # =================================

    print("\nJARVIS:", response)

    speak(response)

    # =================================
    # SAVE CONVERSATION
    # =================================

    save_message("user", user_input)
    save_message("assistant", response)

    conversation_history.append({
        "role": "user",
        "content": user_input
    })

    conversation_history.append({
        "role": "assistant",
        "content": response
    })

    conversation_history = conversation_history[-20:]
