
import pyttsx3
import threading
import time


class JarvisVoice:

    def __init__(self):

        self.engine = None
        self.lock = threading.Lock()

        self.stop_event = threading.Event()

        self.is_speaking = False

    def speak(self, text):

        with self.lock:

            self.stop_event.clear()
            self.is_speaking = True

            try:

                print("\n[JARVIS TTS] Initializing...")

                self.engine = pyttsx3.init("sapi5")

                self.engine.setProperty("rate", 170)
                self.engine.setProperty("volume", 1.0)

                print(
                    "[JARVIS TTS] Speaking:",
                    str(text)[:80]
                )

                self.engine.say(str(text))

                self.engine.startLoop(False)

                while self.engine.isBusy():

                    if self.stop_event.is_set():

                        print("\n[JARVIS TTS] Interrupted!")

                        self.engine.stop()
                        break

                    self.engine.iterate()

                    time.sleep(0.01)

                self.engine.endLoop()

                if not self.stop_event.is_set():

                    print("[JARVIS TTS] Completed.")

            except Exception as error:

                print(
                    "[JARVIS TTS ERROR]",
                    repr(error)
                )

                try:

                    if self.engine:
                        self.engine.stop()

                except Exception:
                    pass

            finally:

                self.is_speaking = False
                self.engine = None

    def interrupt(self):

        if self.is_speaking:

            print("\n[JARVIS] Interrupt requested!")

            self.stop_event.set()


# =====================================
# GLOBAL VOICE ASSISTANT
# =====================================

jarvis_voice = JarvisVoice()


def speak(text):

    jarvis_voice.speak(text)


def stop_speaking():

    jarvis_voice.interrupt()
