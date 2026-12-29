
import os
import io
import time
import wave

import sounddevice as sd
import numpy as np

from groq import Groq
from dotenv import load_dotenv


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SAMPLE_RATE = 16000
BLOCK_DURATION = 0.1

SILENCE_DURATION = 1.2
START_TIMEOUT = 8
MAX_RECORDING_DURATION = 15

SPEECH_THRESHOLD = 450


def listen(stop_event=None):

    print("\n[JARVIS] Listening...")
    print("Speak now!")

    audio_frames = []

    speech_started = False

    silence_start = None
    recording_start = None

    block_size = int(SAMPLE_RATE * BLOCK_DURATION)

    try:

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=block_size
        ) as stream:

            start_time = time.monotonic()

            while True:

                if stop_event and stop_event.is_set():
                    return ""

                audio, overflowed = stream.read(block_size)

                audio = audio.flatten()

                rms = np.sqrt(
                    np.mean(audio.astype(np.float32) ** 2)
                )

                current_time = time.monotonic()

                # WAIT FOR SPEECH

                if not speech_started:

                    if rms >= SPEECH_THRESHOLD:

                        speech_started = True

                        recording_start = current_time

                        print("\n[JARVIS] Speech detected!")

                        audio_frames.append(audio.copy())

                    elif current_time - start_time >= START_TIMEOUT:

                        print("\n[JARVIS] Listening timeout.")

                        return ""

                # RECORD SPEECH

                else:

                    audio_frames.append(audio.copy())

                    if rms < SPEECH_THRESHOLD:

                        if silence_start is None:
                            silence_start = current_time

                        elif (
                            current_time - silence_start
                            >= SILENCE_DURATION
                        ):

                            print(
                                "\n[JARVIS] Speech completed."
                            )

                            break

                    else:

                        silence_start = None

                    # MAXIMUM RECORDING TIME

                    if (
                        current_time - recording_start
                        >= MAX_RECORDING_DURATION
                    ):

                        print(
                            "\n[JARVIS] Maximum recording reached."
                        )

                        break

    except Exception as error:

        print("\n[JARVIS AUDIO ERROR]", repr(error))

        return ""

    if not audio_frames:
        return ""

    audio_data = np.concatenate(audio_frames)

    buffer = io.BytesIO()

    try:

        with wave.open(buffer, "wb") as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)

            wav.writeframes(audio_data.tobytes())

        buffer.seek(0)

        print("\n[JARVIS] Processing speech...")

        transcription = client.audio.transcriptions.create(
            file=(
                "command.wav",
                buffer.getvalue(),
                "audio/wav"
            ),
            model="whisper-large-v3-turbo",
            response_format="text"
        )

        text = transcription.strip()

        print(f"\nYou said: {text}")

        return text

    except Exception as error:

        print(
            "\n[JARVIS SPEECH RECOGNITION ERROR]",
            repr(error)
        )

        return ""


if __name__ == "__main__":

    listen()
