
import time
from pathlib import Path
from collections import deque

import sounddevice as sd
import numpy as np
import openwakeword

from openwakeword.model import Model


# =====================================
# CONFIGURATION
# =====================================

SAMPLE_RATE = 16000
CHUNK_SIZE = 1280
MIC_DEVICE = 1

THRESHOLD = 0.5
DETECTION_WINDOW = 5
REQUIRED_DETECTIONS = 2

DEBUG_INTERVAL = 2.0
COOLDOWN = 1.5


# =====================================
# OFFICIAL MODEL PATH
# =====================================

BASE_DIR = Path(openwakeword.__file__).parent

MODEL_PATH = (
    BASE_DIR
    / "resources"
    / "models"
    / "hey_jarvis_v0.1.onnx"
)


class WakeWordDetector:

    def __init__(self):

        print("\n[JARVIS] Loading official Hey Jarvis model...")

        if not MODEL_PATH.is_file():
            raise FileNotFoundError(
                f"Hey Jarvis model missing: {MODEL_PATH}"
            )

        print("[JARVIS] Model:", MODEL_PATH)
        print("[JARVIS] Microphone device:", MIC_DEVICE)

        self.model = Model(
            wakeword_models=[str(MODEL_PATH)],
            inference_framework="onnx"
        )

        print("[JARVIS] Loaded models:", list(self.model.models.keys()))
        print("[JARVIS] Wake word system ready!")

        self.cooldown_until = 0.0

    def wait_for_wake_word(self, stop_event=None):

        print("\n[JARVIS] Standby mode...")
        print("[JARVIS] Listening for 'Hey Jarvis'...")

        detections = deque(maxlen=DETECTION_WINDOW)

        last_debug_time = time.monotonic()
        peak_score = 0.0

        try:

            with sd.RawInputStream(
                device=MIC_DEVICE,
                samplerate=SAMPLE_RATE,
                blocksize=CHUNK_SIZE,
                dtype="int16",
                channels=1
            ) as stream:

                while True:

                    if stop_event and stop_event.is_set():
                        return False

                    audio_data, overflowed = stream.read(CHUNK_SIZE)

                    if stop_event and stop_event.is_set():
                        return False

                    audio = np.frombuffer(
                        audio_data,
                        dtype=np.int16
                    ).copy()

                    if len(audio) != CHUNK_SIZE:
                        continue

                    if time.monotonic() < self.cooldown_until:
                        continue

                    prediction = self.model.predict(audio)

                    score = float(
                        prediction.get("hey_jarvis_v0.1", 0.0)
                    )

                    peak_score = max(peak_score, score)

                    detections.append(score >= THRESHOLD)

                    current_time = time.monotonic()

                    if current_time - last_debug_time >= DEBUG_INTERVAL:

                        print(
                            f"\r[JARVIS] Current: {score:.3f} | "
                            f"Peak: {peak_score:.3f}",
                            end="",
                            flush=True
                        )

                        peak_score = 0.0
                        last_debug_time = current_time

                    if sum(detections) >= REQUIRED_DETECTIONS:

                        print("\n\n[JARVIS] WAKE WORD DETECTED!")

                        self.model.reset()
                        detections.clear()

                        self.cooldown_until = (
                            time.monotonic() + COOLDOWN
                        )

                        return True

        except KeyboardInterrupt:
            raise

        except Exception as error:

            print("\n[WAKE WORD ERROR]", repr(error))
            raise


if __name__ == "__main__":

    detector = WakeWordDetector()

    while True:

        detected = detector.wait_for_wake_word()

        if detected:
            print("\n[JARVIS] Activation successful!")
