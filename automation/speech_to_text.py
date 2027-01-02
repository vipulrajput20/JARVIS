
import os
import io
import re
import time
import wave
import unicodedata
import threading

import sounddevice as sd
import numpy as np

from collections import deque
from groq import Groq
from dotenv import load_dotenv


# =====================================================
# CONFIGURATION
# =====================================================

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")

if not API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env file.")

client = Groq(api_key=API_KEY)

SAMPLE_RATE = 16000
MIC_DEVICE = 1

BLOCK_DURATION = 0.1
BLOCK_SIZE = int(SAMPLE_RATE * BLOCK_DURATION)

SILENCE_DURATION = 1.2
START_TIMEOUT = 12
MAX_RECORDING_DURATION = 25

MIN_SPEECH_THRESHOLD = 85
START_NOISE_MULTIPLIER = 2.0
END_NOISE_MULTIPLIER = 1.35

INTERRUPT_MIN_THRESHOLD = 150
INTERRUPT_NOISE_MULTIPLIER = 2.0
INTERRUPT_CALIBRATION_BLOCKS = 12
INTERRUPT_REQUIRED_BLOCKS = 3
INTERRUPT_END_MULTIPLIER = 0.65

WHISPER_MODEL = "whisper-large-v3"
CHAT_MODEL = "openai/gpt-oss-120b"

TRANSCRIPTION_PROMPT = (
    "Accurately transcribe the speaker. "
    "The speaker may speak English, Hindi or Hinglish. "
    "Hinglish is Hindi and English mixed naturally. "
    "Preserve the original spoken language. "
    "Keep English technical terms in English. "
    "Do not translate. "
    "Do not invent words. "
    "Do not repeat sentences."
)

# =====================================================
# AUDIO UTILITIES
# =====================================================

def calculate_rms(audio):

    audio = np.asarray(audio, dtype=np.float32)

    if audio.size == 0:
        return 0.0

    return float(np.sqrt(np.mean(audio ** 2)))


def calculate_peak(audio):

    if len(audio) == 0:
        return 0.0

    return float(np.max(np.abs(audio.astype(np.float32))))


def calibrate_microphone(stream, duration=1.2):

    print("\n[JARVIS] Adjusting microphone sensitivity...")

    levels = []

    for _ in range(max(1, int(duration / BLOCK_DURATION))):

        audio, _ = stream.read(BLOCK_SIZE)

        levels.append(calculate_rms(audio.flatten()))

    # Median is more resistant to sudden noise spikes.
    noise_level = float(np.median(levels))

    # Avoid extreme thresholds caused by one noisy calibration.
    noise_level = min(noise_level, 500.0)

    start_threshold = max(
        MIN_SPEECH_THRESHOLD,
        noise_level * START_NOISE_MULTIPLIER
    )

    end_threshold = max(
        60.0,
        noise_level * END_NOISE_MULTIPLIER
    )

    # End threshold must remain below start threshold.
    end_threshold = min(
        end_threshold,
        start_threshold * 0.85
    )

    print(f"[JARVIS] Noise level: {noise_level:.1f}")
    print(f"[JARVIS] Speech start threshold: {start_threshold:.1f}")
    print(f"[JARVIS] Speech end threshold: {end_threshold:.1f}")

    return start_threshold, end_threshold


# =====================================================
# SCRIPT DETECTION
# =====================================================

def contains_non_roman_script(text):

    for char in text:

        if not char.isalpha():
            continue

        name = unicodedata.name(char, "")

        if not name.startswith("LATIN"):
            return True

    return False


def _contains_urdu_script(text):

    for char in text:

        code = ord(char)

        if (
            0x0600 <= code <= 0x06FF
            or 0x0750 <= code <= 0x077F
            or 0x08A0 <= code <= 0x08FF
        ):
            return True

    return False


def _contains_devanagari_script(text):

    return any(
        0x0900 <= ord(char) <= 0x097F
        for char in text
    )


# =====================================================
# TEXT CLEANING
# =====================================================

def clean_transcription(text):

    if not text:
        return ""

    text = " ".join(text.split()).strip()

    # Remove surrounding quotation marks.
    text = text.strip("\"'“”‘’")

    # Remove accidental repeated identical sentences.
    sentences = re.split(r"(?<=[.!?])\s+", text)

    cleaned_sentences = []
    
    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        if (
            cleaned_sentences
            and sentence.casefold()
            == cleaned_sentences[-1].casefold()
        ):
            continue

        cleaned_sentences.append(sentence)

    text = " ".join(cleaned_sentences).strip()

    return text


# =====================================================
# ROMAN SCRIPT NORMALIZATION
# =====================================================

def normalize_transcription(text):

    text = clean_transcription(text)

    if not text:
        return ""

    if not contains_non_roman_script(text):
        return text

    print("[JARVIS] Converting transcription to Roman script...")

    system_prompt = """
You are a multilingual speech transcription normalizer.

Convert the given speech transcription into Roman alphabet.

The speaker may use Hindi, Hinglish, Urdu, Bengali or English.

RULES:

1. Devanagari Hindi must become Roman Hindi.
2. Urdu script must become Roman Urdu/Hindi.
3. Bengali script must become Roman Bengali when Bengali is spoken.
4. Never translate the spoken sentence.
5. Preserve English technical words and application names.
6. Do not answer questions.
7. Do not add explanations.
8. Do not invent words.
9. Preserve the original meaning.
10. Output ONLY Roman alphabet text.
11. Never output Devanagari, Bengali, Arabic or Urdu script.

Examples:

मुझे Python सीखना है।
Mujhe Python seekhna hai.

जार्विस क्रोम खोलो।
Jarvis Chrome kholo.

आज मौसम कैसा है?
Aaj mausam kaisa hai?

मुझे machine learning सीखनी है।
Mujhe machine learning seekhni hai.

Open Chrome and search Python tutorial.
Open Chrome and search Python tutorial.
"""

    try:

        response = client.chat.completions.create(

            model=CHAT_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": text
                }
            ],

            temperature=0,
            max_completion_tokens=1024
        )

        normalized = response.choices[0].message.content

        if not normalized:
             print("[JARVIS] Normalizer returned empty response.")
             return text

        normalized = clean_transcription(normalized)

        # Never allow non-Roman script into terminal output.
        if contains_non_roman_script(normalized):
           print("[JARVIS] Normalization validation failed.")
           print("[JARVIS] Raw normalizer output:", repr(normalized))
           return text

        return normalized

    except Exception as error:

        print(
            "[JARVIS] Normalization error:",
            repr(error)
        )

        # Do not return non-Roman text.
        if contains_non_roman_script(text):
            return ""

        return text


# =====================================================
# GROQ WHISPER
# =====================================================

def _request_transcription(audio_bytes, language=None):

    options = {

        "file": (
            "command.wav",
            audio_bytes,
            "audio/wav"
        ),

        "model": WHISPER_MODEL,

        "prompt": TRANSCRIPTION_PROMPT,

        "response_format": "text",

        "temperature": 0.0
    }

    if language:
        options["language"] = language

    result = client.audio.transcriptions.create(**options)

    return (
        result.strip()
        if isinstance(result, str)
        else str(result).strip()
    )


def transcribe_audio(audio_frames):

    if not audio_frames:
        return ""

    try:

        audio_data = np.concatenate(audio_frames)

        if len(audio_data) == 0:
            return ""

        duration = len(audio_data) / SAMPLE_RATE

        if duration < 0.4:
            print("[JARVIS] Recording too short.")
            return ""

        buffer = io.BytesIO()

        with wave.open(buffer, "wb") as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)

            wav.writeframes(
                audio_data.astype(np.int16).tobytes()
            )

        audio_bytes = buffer.getvalue()

        print("\n[JARVIS] Processing speech...")

        # First attempt: automatic language detection.
        text = _request_transcription(audio_bytes)

        if not text:
            return ""

        # If Whisper returns Urdu script, try Hindi recognition.
        if _contains_urdu_script(text):

            print(
                "[JARVIS] Retrying Hindi recognition..."
            )

            try:

                retry_text = _request_transcription(
                    audio_bytes,
                    language="hi"
                )

                if retry_text:
                    text = retry_text

            except Exception as retry_error:

                print(
                    "[JARVIS] Hindi retry failed:",
                    repr(retry_error)
                )

        text = clean_transcription(text)

        if not text:
            return ""

        # Ignore common empty-audio hallucinations.
        if text.casefold() in {
            "end",
            "thank you",
            "thanks for watching",
            "subscribe",
            "bye bye"
        }:
            print("[JARVIS] Ignoring likely hallucination.")
            return ""

        # Convert non-Roman scripts.
        text = normalize_transcription(text)

        if not text:
            return ""

        print(f"\nYou said: {text}")

        return text

    except Exception as error:

        print(
            "\n[JARVIS SPEECH RECOGNITION ERROR]",
            repr(error)
        )

        return ""


# =====================================================
# NORMAL LISTENING
# =====================================================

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

            print(
                f"[JARVIS] Using microphone device: {MIC_DEVICE}"
            )

            start_time = time.monotonic()

            start_threshold, end_threshold = (
                calibrate_microphone(stream)
            )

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

                        audio_frames.extend(
                            list(pre_audio)
                        )

                        pre_audio.clear()

                else:

                    audio_frames.append(audio.copy())

                    if rms < end_threshold:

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

                    if (
                        current_time - recording_start
                        >= MAX_RECORDING_DURATION
                    ):

                        print(
                            "\n[JARVIS] Maximum recording reached."
                        )

                        break

                if (
                    not speech_started
                    and current_time - start_time >= START_TIMEOUT
                ):

                    print("\n[JARVIS] Listening timeout.")
                    return ""

    except Exception as error:

        print("\n[JARVIS AUDIO ERROR]", repr(error))
        return ""

    return transcribe_audio(audio_frames)


# =====================================================
# INTERRUPTION CALIBRATION
# =====================================================

def calibrate_interruption(stream):

    print(
        "\n[JARVIS] Calibrating microphone background..."
    )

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


# =====================================================
# VOICE INTERRUPTION
# =====================================================

def listen_for_interruption(
    stop_event,
    interrupt_callback,
    ready_event=None
):

    print(
        "\n[JARVIS] Preparing interruption monitor..."
    )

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

            interrupt_threshold = calibrate_interruption(
                stream
            )

            end_threshold = max(
                80,
                interrupt_threshold * INTERRUPT_END_MULTIPLIER
            )

            print(
                f"[JARVIS] Interrupt threshold: "
                f"{interrupt_threshold:.1f}"
            )

            print(
                "[JARVIS] Interruption detection active."
            )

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

                    if (
                        consecutive_voice_blocks
                        >= INTERRUPT_REQUIRED_BLOCKS
                    ):

                        speech_started = True

                        recording_start = current_time

                        print(
                            "\n[JARVIS] USER INTERRUPTED!"
                        )

                        audio_frames.extend(
                            list(pre_audio)
                        )

                        pre_audio.clear()

                        # Stop JARVIS speech immediately.
                        interrupt_callback()

                else:

                    audio_frames.append(audio.copy())

                    if rms < end_threshold:

                        if silence_start is None:
                            silence_start = current_time

                        elif (
                            current_time - silence_start
                            >= SILENCE_DURATION
                        ):

                            print(
                                "\n[JARVIS] Interrupted command completed."
                            )

                            break

                    else:
                        silence_start = None

                    if (
                        current_time - recording_start
                        >= MAX_RECORDING_DURATION
                    ):

                        print(
                            "\n[JARVIS] Maximum interruption "
                            "recording reached."
                        )

                        break

    except Exception as error:

        print(
            "\n[JARVIS INTERRUPTION ERROR]",
            repr(error)
        )

        if ready_event:
            ready_event.set()

        return ""

    return transcribe_audio(audio_frames)


# =====================================================
# STANDALONE TEST
# =====================================================

if __name__ == "__main__":

    print("\n================================")
    print("       J.A.R.V.I.S. STT TEST")
    print("================================")

    while True:

        recognized_text = listen()

        if recognized_text:

            print(
                f"\n[JARVIS TEST] Recognized: {recognized_text}"
            )

        else:

            print(
                "\n[JARVIS TEST] No speech recognized."
            )
