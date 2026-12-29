
import sys
import threading

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread, Signal

from interface.hologram import JarvisHologram

from core.brain import get_ai_response
from core.voice import speak

from core.memory import (
    initialize_memory,
    save_message,
    load_memory
)

from core.smart_memory import initialize_smart_memory

from core.commands import (
    handle_command,
    web_search_command
)

from automation.wake_word import WakeWordDetector
from automation.speech_to_text import listen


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
# AUTOMATIC WEB SEARCH DETECTION
# =====================================

def should_search_web(user_input):

    text = user_input.lower().strip()

    search_keywords = [
        "latest", "today", "current", "currently",
        "recent", "news", "updates", "update",
        "2026", "2027", "price", "weather",
        "score", "result", "voting", "election",
        "release date", "launched", "launch",
        "stock market", "share price",
        "exchange rate", "trending",
        "this week", "right now",

        "aaj", "abhi", "taaza", "taza",
        "nayi news", "latest news",
        "kya chal raha", "kitne vote",
        "kaun jeet", "result kab",
        "naya version", "current price",
        "aaj ka", "aaj ki", "aaj ke",
        "abhi ka", "abhi ki", "abhi ke"
    ]

    return any(
        keyword in text
        for keyword in search_keywords
    )


# =====================================
# PROCESS USER COMMAND
# =====================================

def process_command(user_input, change_state):

    global conversation_history

    if user_input.lower().strip() in [
        "exit", "quit", "bye",
        "goodbye", "shutdown jarvis"
    ]:

        goodbye = "Goodbye! Have a great day!"

        print("\nJARVIS:", goodbye)

        change_state("SPEAKING")
        speak(goodbye)
        change_state("IDLE")

        return False

    print("\nJARVIS: Thinking...")

    change_state("THINKING")

    # STEP 1: MANUAL COMMANDS

    command_response = handle_command(user_input)

    if command_response is not None:

        response = command_response

    # STEP 2: AUTOMATIC WEB SEARCH

    elif should_search_web(user_input):

        print("\n[JARVIS] Current information detected.")

        response = web_search_command(user_input)

    # STEP 3: NORMAL AI RESPONSE

    else:

        response = get_ai_response(
            user_input,
            conversation_history
        )

    # DISPLAY AND SPEAK

    print("\nJARVIS:", response)

    change_state("SPEAKING")

    speak(response)

    # SAVE CONVERSATION

    save_message("user", user_input)
    save_message("assistant", str(response))

    conversation_history.append({
        "role": "user",
        "content": user_input
    })

    conversation_history.append({
        "role": "assistant",
        "content": str(response)
    })

    conversation_history = conversation_history[-20:]

    change_state("IDLE")

    return True


# =====================================
# VOICE ASSISTANT THREAD
# =====================================

class JarvisVoiceThread(QThread):

    state_changed = Signal(str)

    def __init__(self):

        super().__init__()

        self.stop_event = threading.Event()

    def change_state(self, state):

        self.state_changed.emit(state)

    def request_stop(self):

        self.stop_event.set()

    def run(self):

        try:

            print("\n[JARVIS] Initializing voice assistant...")

            detector = WakeWordDetector()

            if self.stop_event.is_set():
                return

            welcome = "Hello! I am JARVIS. How can I help you?"

            print("\nJARVIS:", welcome)

            self.change_state("SPEAKING")
            speak(welcome)

            self.change_state("IDLE")

            print("\n[JARVIS] Voice assistant is ready!")

            while not self.stop_event.is_set():

                # WAIT FOR WAKE WORD

                detected = detector.wait_for_wake_word(
                    self.stop_event
                )

                if not detected:
                    continue

                if self.stop_event.is_set():
                    break

                # WAKE WORD DETECTED

                print("\n[JARVIS] Conversation activated.")

                self.change_state("SPEAKING")
                speak("Yes, I'm listening.")

                self.change_state("LISTENING")

                # CONTINUOUS CONVERSATION

                while not self.stop_event.is_set():

                    # CAPTURE VOICE

                    user_input = listen(self.stop_event)

                    if self.stop_event.is_set():
                        break

                    # NO SPEECH / TIMEOUT

                    if not user_input:

                        print(
                            "\n[JARVIS] Conversation timed out."
                        )

                        self.change_state("IDLE")
                        break

                    user_text = user_input.lower().strip()

                    # STOP LISTENING COMMAND

                    stop_commands = [
                        "stop listening",
                        "stop listening jarvis",
                        "go to sleep",
                        "sleep jarvis",
                        "jarvis sleep"
                    ]

                    if user_text in stop_commands:

                        response = "Okay. I'll wait for you to call me."

                        print("\nJARVIS:", response)

                        self.change_state("SPEAKING")
                        speak(response)

                        self.change_state("IDLE")

                        print(
                            "\n[JARVIS] Returning to wake-word mode."
                        )

                        break

                    # PROCESS COMMAND

                    should_continue = process_command(
                        user_input,
                        self.change_state
                    )

                    if not should_continue:

                        self.stop_event.set()
                        break

                    # LISTEN AGAIN WITHOUT WAKE WORD

                    if not self.stop_event.is_set():

                        print(
                            "\n[JARVIS] Ready for your next question..."
                        )

                        self.change_state("LISTENING")

        except Exception as error:

            print("\n[JARVIS ERROR]", repr(error))

        finally:

            self.change_state("IDLE")

            print("\n[JARVIS] Voice assistant stopped.")


# =====================================
# APPLICATION ENTRY POINT
# =====================================

def main():

    app = QApplication(sys.argv)

    app.setApplicationName("JARVIS")

    # CREATE HOLOGRAM

    window = JarvisHologram()

    screen = app.primaryScreen().availableGeometry()

    window.move(
        screen.center().x() - window.width() // 2,
        screen.center().y() - window.height() // 2
    )

    # CREATE VOICE THREAD

    voice_thread = JarvisVoiceThread()

    # CONNECT THREAD STATE TO HOLOGRAM

    voice_thread.state_changed.connect(
        window.set_state
    )

    # STOP VOICE THREAD WHEN WINDOW CLOSES

    window.closing.connect(
        voice_thread.request_stop
    )

    voice_thread.finished.connect(
        app.quit
    )

    # START APPLICATION

    window.show()

    voice_thread.start()

    exit_code = app.exec()

    # SAFE SHUTDOWN

    voice_thread.request_stop()

    if voice_thread.isRunning():
        voice_thread.wait(7000)

    sys.exit(exit_code)


if __name__ == "__main__":

    main()
