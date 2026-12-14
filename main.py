from core.brain import get_ai_response
from core.voice import speak

print("\n================================")
print("       J.A.R.V.I.S. AI")
print("================================")

welcome = "Hello Vipul! I am JARVIS. How can I help you?"

print("\nJARVIS:", welcome)
speak(welcome)

conversation_history = []

while True:

    user_input = input("\nYou: ")

    if user_input.lower() in ["exit", "quit", "bye"]:
        goodbye = "Goodbye Vipul. Have a great day!"
        print("\nJARVIS:", goodbye)
        speak(goodbye)
        break

    if not user_input.strip():
        continue

    print("\nJARVIS: Thinking...")

    response = get_ai_response(
        user_input,
        conversation_history
    )

    print("\nJARVIS:", response)

    speak(response)

    conversation_history.append({
        "role": "user",
        "content": user_input
    })

    conversation_history.append({
        "role": "assistant",
        "content": response
    })