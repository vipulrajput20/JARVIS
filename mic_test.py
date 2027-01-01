import sounddevice as sd
import numpy as np

devices = [1, 5, 9, 15, 16]

for device in devices:
    print("\n--------------------------------")
    print("Testing device:", device)
    print(sd.query_devices(device)["name"])
    print("Ab 3 seconds tak continuously bolo...")

    try:
        audio = sd.rec(
            48000,
            samplerate=16000,
            channels=1,
            dtype="int16",
            device=device
        )

        sd.wait()

        audio = audio.astype(np.float32)

        peak = np.max(np.abs(audio))
        rms = np.sqrt(np.mean(audio ** 2))

        print("Peak:", round(float(peak), 1))
        print("RMS:", round(float(rms), 1))

    except Exception as error:
        print("ERROR:", error)

print("\nMIC TEST COMPLETE")