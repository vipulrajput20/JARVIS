
import sys
import threading

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread, Signal

from interface.hologram import JarvisHologram

from core.brain import get_ai_response
from core.voice import speak, stop_speaking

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

from automation.speech_to_text import (
    listen,
    listen_for_interruption
)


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
# WEB SEARCH DETECTION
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
# INTERRUPTIBLE SPEECH
# =====================================

def speak_with_interruption(response):

    monitor_stop = threading.Event()
    ready_event = threading.Event()

    interruption_result = {
        "text": ""
    }

    def monitor_microphone():

        interruption_result["text"] = listen_for_interruption(
            monitor_stop,
            stop_speaking,
            ready_event
        )

    monitor_thread = threading.Thread(
        target=monitor_microphone,
        daemon=True
    )

    monitor_thread.start()

    # Wait until microphone is ready

    ready_event.wait(timeout=3)

    try:

        speak(response)

    finally:

        monitor_stop.set()

        monitor_thread.join(timeout=25)

    return interruption_result["text"]


# =====================================
# PROCESS USER COMMAND
# =====================================

def process_command(user_input, change_state):

    global conversation_history

    current_input = user_input

    while True:

        if current_input.lower().strip() in [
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

        command_response = handle_command(current_input)

        if command_response is not None:

            response = command_response

        # STEP 2: WEB SEARCH

        elif should_search_web(current_input):

            print("\n[JARVIS] Current information detected.")

            response = web_search_command(current_input)

        # STEP 3: NORMAL AI RESPONSE

        else:

            response = get_ai_response(
                current_input,
                conversation_history
            )

        print("\nJARVIS:", response)

        # =================================
        # SPEAK WITH INTERRUPTION MONITOR
        # =================================

        change_state("SPEAKING")

        interrupted_text = speak_with_interruption(
            str(response)
        )

        # SAVE CURRENT CONVERSATION

        save_message("user", current_input)
        save_message("assistant", str(response))

        conversation_history.append({
            "role": "user",
            "content": current_input
        })

        conversation_history.append({
            "role": "assistant",
            "content": str(response)
        })

        conversation_history = conversation_history[-20:]

        # =================================
        # PROCESS INTERRUPTED COMMAND
        # =================================

        if interrupted_text:

            print(
                "\n[JARVIS] Processing interruption:",
                interrupted_text
            )

            current_input = interrupted_text

            continue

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

        stop_speaking()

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

                detected = detector.wait_for_wake_word(
                    self.stop_event
                )

                if not detected:
                    continue

                if self.stop_event.is_set():
                    break

                print("\n[JARVIS] Conversation activated.")

                self.change_state("SPEAKING")
                speak("Yes, I'm listening.")

                self.change_state("LISTENING")

                while not self.stop_event.is_set():

                    user_input = listen(self.stop_event)

                    if self.stop_event.is_set():
                        break

                    if not user_input:

                        print(
                            "\n[JARVIS] Conversation timed out."
                        )

                        self.change_state("IDLE")
                        break

                    user_text = user_input.lower().strip()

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

                    should_continue = process_command(
                        user_input,
                        self.change_state
                    )

                    if not should_continue:

                        self.stop_event.set()
                        break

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

    window = JarvisHologram()

    screen = app.primaryScreen().availableGeometry()

    window.move(
        screen.center().x() - window.width() // 2,
        screen.center().y() - window.height() // 2
    )

    voice_thread = JarvisVoiceThread()

    voice_thread.state_changed.connect(
        window.set_state
    )

    window.closing.connect(
        voice_thread.request_stop
    )

    voice_thread.finished.connect(
        app.quit
    )

    window.show()

    voice_thread.start()

    exit_code = app.exec()

    voice_thread.request_stop()

    if voice_thread.isRunning():
        voice_thread.wait(7000)

    sys.exit(exit_code)


if __name__ == "__main__":

    main()
