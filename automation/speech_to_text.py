
import os
import io
import time
import wave

import sounddevice as sd
import numpy as np

from collections import deque
from groq import Groq
from dotenv import load_dotenv


# =====================================
# CONFIGURATION
# =====================================

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SAMPLE_RATE = 16000
MIC_DEVICE = 1

BLOCK_DURATION = 0.1
BLOCK_SIZE = int(SAMPLE_RATE * BLOCK_DURATION)

SILENCE_DURATION = 1.5
START_TIMEOUT = 12
MAX_RECORDING_DURATION = 25

MIN_SPEECH_THRESHOLD = 100
START_NOISE_MULTIPLIER = 1.25
END_NOISE_MULTIPLIER = 1.05

# Interruption configuration
INTERRUPT_MIN_THRESHOLD = 180
INTERRUPT_NOISE_MULTIPLIER = 1.5
INTERRUPT_CALIBRATION_BLOCKS = 8
INTERRUPT_REQUIRED_BLOCKS = 3
INTERRUPT_END_MULTIPLIER = 0.65


# =====================================
# AUDIO PROCESSING
# =====================================

def calculate_rms(audio):

    return float(np.sqrt(
        np.mean(audio.astype(np.float32) ** 2)
    ))


def calibrate_microphone(stream, duration=1.0):

    print("\n[JARVIS] Adjusting microphone sensitivity...")

    noise_levels = []

    for _ in range(int(duration / BLOCK_DURATION)):

        audio, _ = stream.read(BLOCK_SIZE)

        noise_levels.append(
            calculate_rms(audio.flatten())
        )

    noise_level = float(np.median(noise_levels))

    start_threshold = max(
        MIN_SPEECH_THRESHOLD,
        noise_level * START_NOISE_MULTIPLIER
    )

    end_threshold = max(
        MIN_SPEECH_THRESHOLD * 0.8,
        noise_level * END_NOISE_MULTIPLIER
    )

    print(f"[JARVIS] Noise level: {noise_level:.1f}")
    print(f"[JARVIS] Speech start threshold: {start_threshold:.1f}")
    print(f"[JARVIS] Speech end threshold: {end_threshold:.1f}")

    return start_threshold, end_threshold


# =====================================
# GROQ SPEECH RECOGNITION
# =====================================

def transcribe_audio(audio_frames):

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
            file=("command.wav", buffer.getvalue(), "audio/wav"),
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


# =====================================
# NORMAL LISTENING
# =====================================

def listen(stop_event=None):

    print("\n[JARVIS] Listening...")
    print("Speak now!")

    audio_frames = []
    pre_audio = deque(maxlen=5)

    speech_started = False
    silence_start = None
    recording_start = None
    consecutive_voice_blocks = 0

    try:

        with sd.InputStream(
            device=MIC_DEVICE,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=BLOCK_SIZE
        ) as stream:

            print(f"[JARVIS] Using microphone device: {MIC_DEVICE}")

            start_time = time.monotonic()

            start_threshold, end_threshold = calibrate_microphone(stream)

            last_debug = time.monotonic()
            peak_rms = 0.0

            while True:

                if stop_event and stop_event.is_set():
                    return ""

                audio, overflowed = stream.read(BLOCK_SIZE)

                audio = audio.flatten()

                rms = calculate_rms(audio)
                current_time = time.monotonic()

                if not speech_started:

                    pre_audio.append(audio.copy())

                    peak_rms = max(peak_rms, rms)

                    if rms >= start_threshold:
                        consecutive_voice_blocks += 1
                    else:
                        consecutive_voice_blocks = 0

                    if current_time - last_debug >= 1.0:

                        print(
                            f"\r[JARVIS] Mic RMS: {rms:.1f} | "
                            f"Peak: {peak_rms:.1f}",
                            end="",
                            flush=True
                        )

                        last_debug = current_time

                    if consecutive_voice_blocks >= 2:

                        speech_started = True
                        recording_start = current_time

                        print("\n\n[JARVIS] Speech detected!")

                        audio_frames.extend(list(pre_audio))
                        pre_audio.clear()

                    elif current_time - start_time >= START_TIMEOUT + 1.0:

                        print("\n[JARVIS] Listening timeout.")

                        return ""

                else:

                    audio_frames.append(audio.copy())

                    if rms < end_threshold:

                        if silence_start is None:
                            silence_start = current_time

                        elif current_time - silence_start >= SILENCE_DURATION:

                            print("\n[JARVIS] Speech completed.")

                            break

                    else:
                        silence_start = None

                    if current_time - recording_start >= MAX_RECORDING_DURATION:

                        print("\n[JARVIS] Maximum recording reached.")

                        break

    except Exception as error:

        print("\n[JARVIS AUDIO ERROR]", repr(error))

        return ""

    return transcribe_audio(audio_frames)


# =====================================
# INTERRUPTION CALIBRATION
# =====================================

def calibrate_interruption(stream):

    print("\n[JARVIS] Calibrating microphone background...")

    levels = []

    for _ in range(INTERRUPT_CALIBRATION_BLOCKS):

        audio, _ = stream.read(BLOCK_SIZE)

        levels.append(
            calculate_rms(audio.flatten())
        )

    median_level = float(np.median(levels))
    upper_level = float(np.percentile(levels, 75))

    threshold = max(
        INTERRUPT_MIN_THRESHOLD,
        median_level * INTERRUPT_NOISE_MULTIPLIER,
        upper_level * 1.7
    )

    print(
        f"[JARVIS] Background RMS: {median_level:.1f} | "
        f"Interrupt threshold: {threshold:.1f}"
    )

    return threshold


# =====================================
# VOICE INTERRUPTION
# =====================================

def listen_for_interruption(
    stop_event,
    interrupt_callback,
    ready_event=None
):

    print("\n[JARVIS] Preparing interruption monitor...")

    audio_frames = []
    pre_audio = deque(maxlen=8)

    speech_started = False
    silence_start = None
    recording_start = None
    consecutive_voice_blocks = 0

    try:

        with sd.InputStream(
            device=MIC_DEVICE,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=BLOCK_SIZE
        ) as stream:

            print(
                f"[JARVIS] Interruption microphone: {MIC_DEVICE}"
            )

            # IMPORTANT:
            # Complete calibration before JARVIS starts speaking.
            interrupt_threshold = calibrate_interruption(stream)

            end_threshold = max(
                100,
                interrupt_threshold * INTERRUPT_END_MULTIPLIER
            )

            print(
                f"[JARVIS] Interrupt threshold: "
                f"{interrupt_threshold:.1f}"
            )

            print("[JARVIS] Interruption detection active.")

            # Tell main.py that microphone calibration is complete.
            if ready_event:
                ready_event.set()

            while True:

                if stop_event.is_set() and not speech_started:
                    return ""

                audio, overflowed = stream.read(BLOCK_SIZE)

                audio = audio.flatten()

                rms = calculate_rms(audio)
                current_time = time.monotonic()

                if not speech_started:

                    pre_audio.append(audio.copy())

                    if rms >= interrupt_threshold:
                        consecutive_voice_blocks += 1
                    else:
                        consecutive_voice_blocks = 0

                    if consecutive_voice_blocks >= INTERRUPT_REQUIRED_BLOCKS:

                        speech_started = True
                        recording_start = current_time

                        print("\n[JARVIS] USER INTERRUPTED!")

                        audio_frames.extend(list(pre_audio))
                        pre_audio.clear()

                        # Stop JARVIS speech immediately.
                        interrupt_callback()

                else:

                    audio_frames.append(audio.copy())

                    if rms < end_threshold:

                        if silence_start is None:
                            silence_start = current_time

                        elif current_time - silence_start >= SILENCE_DURATION:

                            print(
                                "\n[JARVIS] Interrupted command completed."
                            )

                            break

                    else:
                        silence_start = None

                    if current_time - recording_start >= MAX_RECORDING_DURATION:

                        print(
                            "\n[JARVIS] Maximum interruption recording reached."
                        )

                        break

    except Exception as error:

        print("\n[JARVIS INTERRUPTION ERROR]", repr(error))

        if ready_event:
            ready_event.set()

        return ""

    return transcribe_audio(audio_frames)


# =====================================
# STANDALONE TEST
# =====================================

if __name__ == "__main__":

    listen()
