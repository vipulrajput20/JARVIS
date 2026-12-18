from core.brain import get_ai_response
from core.voice import speak

from core.memory import (
    initialize_memory,
    save_message,
    load_memory
)

from core.smart_memory import initialize_smart_memory
from core.commands import handle_command


print("\n================================")
print("       J.A.R.V.I.S. AI")
print("================================")


# Initialize databases
initialize_memory()
initialize_smart_memory()


# Load previous conversations
conversation_history = load_memory(limit=20)

print(f"\n[MEMORY] {len(conversation_history)} previous messages loaded.")


welcome = "Hello! I am JARVIS. How can I help you?"

print("\nJARVIS:", welcome)
speak(welcome)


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

    # Check manual commands first
    command_response = handle_command(user_input)

    if command_response is not None:
        response = command_response

    else:
        # Normal AI response
        response = get_ai_response(
            user_input,
            conversation_history
        )

    print("\nJARVIS:", response)

    speak(response)

    # Save conversation permanently
    save_message("user", user_input)
    save_message("assistant", response)

    # Update active conversation history
    conversation_history.append({
        "role": "user",
        "content": user_input
    })

    conversation_history.append({
        "role": "assistant",
        "content": response
    })

    # Keep recent 20 messages
    conversation_history = conversation_history[-20:]