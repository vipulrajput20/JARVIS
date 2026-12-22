
import os
import wave
import io
import sounddevice as sd
import numpy as np

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SAMPLE_RATE = 16000
DURATION = 5


def listen():

    print("\nJARVIS: Listening...")
    print("Speak now!")

    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16"
    )

    sd.wait()

    audio = audio.flatten()

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(audio.tobytes())

    buffer.seek(0)

    print("Processing your voice...")

    try:
        transcription = client.audio.transcriptions.create(
            file=("command.wav", buffer.getvalue(), "audio/wav"),
            model="whisper-large-v3-turbo",
            response_format="text"
        )

        text = transcription.strip()

        print(f"\nYou said: {text}")

        return text

    except Exception as error:
        print("Speech Recognition Error:", error)
        return ""


if __name__ == "__main__":
    listen()
