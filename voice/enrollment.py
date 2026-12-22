
"""RC1-D-60C | Voice enrollment engine. Staging only."""

import math
import numpy as np

SAMPLE_RATE = 16000
MIN_SECONDS = 5
MAX_SECONDS = 10


def validate_audio(pcm):
    if not isinstance(pcm, bytes) or len(pcm) % 2:
        raise ValueError("Invalid PCM")

    samples = np.frombuffer(pcm, dtype="<i2")

    if not SAMPLE_RATE * MIN_SECONDS <= samples.size <= SAMPLE_RATE * MAX_SECONDS:
        raise ValueError("Invalid duration")

    audio = samples.astype(np.float32) / 32768.0

    rms = float(np.sqrt(np.mean(audio * audio)))

    if not math.isfinite(rms) or rms < 0.005:
        raise ValueError("Audio too quiet")

    if float(np.max(np.abs(audio))) >= 0.999:
        raise ValueError("Clipping detected")

    return audio


def generate_embedding(pcm, encoder):
    audio = validate_audio(pcm)

    vector = np.asarray(
        encoder.embed_utterance(audio),
        dtype=np.float32
    )

    if vector.shape != (256,) or not np.isfinite(vector).all():
        raise ValueError("Invalid embedding")

    norm = float(np.linalg.norm(vector))

    if norm <= 0:
        raise ValueError("Zero embedding")

    return (vector / norm).astype(np.float32)
