import pyttsx3


def speak(text):

    print("\n[JARVIS TTS] Initializing...")

    try:
        engine = pyttsx3.init("sapi5")

        engine.setProperty("rate", 170)
        engine.setProperty("volume", 1.0)

        print("[JARVIS TTS] Speaking:", text[:80])

        engine.say(str(text))
        engine.runAndWait()
        engine.stop()

        print("[JARVIS TTS] Completed successfully.")

    except Exception as e:
        print("[JARVIS TTS ERROR]", repr(e))