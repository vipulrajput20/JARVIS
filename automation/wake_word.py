
import sounddevice as sd
import numpy as np

from openwakeword.model import Model


SAMPLE_RATE = 16000
CHUNK_SIZE = 1280
THRESHOLD = 0.5


class WakeWordDetector:

    def __init__(self):

        print("\n[JARVIS] Loading Hey Jarvis model...")

        self.model = Model(
            wakeword_models=["hey_jarvis"],
            inference_framework="onnx"
        )

        print("[JARVIS] Wake word model loaded!")

    def wait_for_wake_word(self, stop_event=None):

        print("\n[JARVIS] Waiting for 'Hey Jarvis'...")

        try:

            with sd.RawInputStream(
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
                    )

                    prediction = self.model.predict(audio)

                    score = max(prediction.values(), default=0)

                    if score >= THRESHOLD:

                        print("\n[JARVIS] WAKE WORD DETECTED!")

                        return True

        except KeyboardInterrupt:
            raise

        except Exception as error:

            print("[WAKE WORD ERROR]", repr(error))
            raise


if __name__ == "__main__":

    detector = WakeWordDetector()

    while True:
        detector.wait_for_wake_word()
