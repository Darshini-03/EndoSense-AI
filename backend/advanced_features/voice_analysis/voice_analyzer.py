
import wave
import numpy as np

def analyze_voice(audio_path):
    """
    Extract basic audio characteristics from WAV files.
    Does not estimate hormone levels or diagnose disease.
    """

    with wave.open(audio_path, "rb") as audio:
        channels = audio.getnchannels()
        sample_rate = audio.getframerate()
        frames = audio.readframes(audio.getnframes())
        sample_width = audio.getsampwidth()

    if sample_width != 2:
        raise ValueError("Please provide a 16-bit PCM WAV file.")

    signal = np.frombuffer(frames, dtype=np.int16).astype(float)

    if channels > 1:
        signal = signal.reshape(-1, channels).mean(axis=1)

    if len(signal) == 0:
        raise ValueError("Audio file is empty.")

    duration = len(signal) / sample_rate
    volume = float(np.sqrt(np.mean(signal ** 2)))

    frame_size = int(sample_rate * 0.03)
    rms_values = []

    for start in range(0, len(signal), frame_size):
        frame = signal[start:start + frame_size]
        if len(frame):
            rms_values.append(
                float(np.sqrt(np.mean(frame ** 2)))
            )

    return {
        "status": "voice_analysis_completed",
        "duration_seconds": round(duration, 2),
        "sample_rate": sample_rate,
        "average_volume": round(volume, 2),
        "average_frame_energy": round(
            float(np.mean(rms_values)), 2
        ),
        "disclaimer": (
            "Audio characteristics only. This feature does not "
            "measure hormones or diagnose medical conditions."
        )
    }
