
import asyncio
import base64
import functools
import json
import os
import re
import socket
import struct
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import huggingface_hub

def compat(fn):
    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        if "use_auth_token" in kwargs:
            old = kwargs.pop("use_auth_token")
            kwargs.setdefault("token", old)
        return fn(*args, **kwargs)
    return wrapped

huggingface_hub.hf_hub_download = compat(
    huggingface_hub.hf_hub_download
)
huggingface_hub.snapshot_download = compat(
    huggingface_hub.snapshot_download
)

from pyannote.audio import Pipeline
from resemblyzer import VoiceEncoder

torch.set_num_threads(2)

ROOT = Path("/stage")
SOCK = ROOT / "runtime/stream-v3-voicetag.sock"
LOG = ROOT / "logs/voice-results.jsonl"
ID = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")

def record(data):
    data["timestamp_utc"] = datetime.now(
        timezone.utc
    ).isoformat()
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(data, separators=(",", ":")) + "\n")

print("MODEL_LOADING", flush=True)

token = Path("/run/hf-token").read_text().strip()

pipeline = Pipeline.from_pretrained(
    "pyannote/speaker-diarization-3.1",
    use_auth_token=token
)
if pipeline is None:
    raise RuntimeError("Pyannote pipeline unavailable")
pipeline.to(torch.device("cpu"))

encoder = VoiceEncoder(
    weights_fpath="/inputs/pretrained.pt",
    device="cpu"
)

reference = np.load(
    "/inputs/greg.npy",
    allow_pickle=False
).astype(np.float32)

if reference.shape != (256,):
    raise RuntimeError("Invalid Gregory profile")

reference /= np.linalg.norm(reference)

# RC1-D-59C-02B: independent advisory A/B reference.
reference_v2 = np.load(
    "/stage/greg-v2.npy",
    allow_pickle=False
).astype(np.float32)

if reference_v2.shape != (256,) or not np.isfinite(reference_v2).all():
    raise RuntimeError("Invalid V2 reference")

reference_v2 /= np.linalg.norm(reference_v2)

AB_LOG = ROOT / "logs/voice-ab-results.jsonl"
AB_LIMIT = 3
ab_count = 0

print("MODELS_READY", flush=True)

def analyze(pcm, session, seq):
    started = time.perf_counter()

    samples = np.frombuffer(
        pcm, dtype="<i2"
    ).astype(np.float32) / 32768.0

    rms = float(np.sqrt(np.mean(samples ** 2)))

    if rms < 0.005:
        return {
            "version": 3,
            "type": "speaker_result",
            "session_id": session,
            "segment_id": seq,
            "similarity_to_greg": 0.0,
            "similarity_to_previous": None,
            "profile_candidate_id": None,
            "verified": False,
            "decision": "unknown",
            "reason": "low_rms"
        }

    waveform = torch.from_numpy(
        samples.copy()
    ).unsqueeze(0)

    # RC1-D-58H: automatic speaker count, diagnostic only.
    diarization = pipeline(
        {
            "waveform": waveform,
            "sample_rate": 16000
        }
    )

    segments = list(
        diarization.itertracks(yield_label=True)
    )

    speaker_ids = sorted({
        str(speaker)
        for _, _, speaker in segments
    })

    speaker_intervals = [
        {
            "start": round(float(segment.start), 3),
            "end": round(float(segment.end), 3),
            "speaker": str(speaker)
        }
        for segment, _, speaker in segments
    ]

    embedding = encoder.embed_utterance(samples)
    embedding = np.asarray(
        embedding, dtype=np.float32
    )
    embedding /= np.linalg.norm(embedding)

    score = float(np.dot(embedding, reference))

    # RC1-D-59C-07B: V2 on every segment, same embedding as V1.
    score_v2_live = float(np.dot(embedding, reference_v2))

    speech_seconds = sum(
        max(0.0, float(segment.end - segment.start))
        for segment, _, _ in segments
    )

    qualified = (
        rms >= 0.01
        and len(speaker_ids) == 1
        and speech_seconds >= 1.0
    )

    # Zero means rejected audio, not a negative identity vote.
    qualified_score = score_v2_live if qualified else 0.0

    # Same embedding, two references. IPC still uses V1.
    global ab_count

    if ab_count < AB_LIMIT:
        score_v2 = float(np.dot(embedding, reference_v2))

        with AB_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "event": "voice_ab",
                "session_id": session,
                "segment": seq,
                "similarity_v1": round(score, 6),
                "similarity_v2": round(score_v2, 6),
                "delta_v2_v1": round(score_v2 - score, 6),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }) + "\n")

        ab_count += 1

    elapsed = (
        time.perf_counter() - started
    ) * 1000

    record({
        "event": "voice_analysis",
        "session_id": session,
        "segment": seq,
        "similarity_to_greg": round(score, 4),
        "similarity_v2": round(score_v2_live, 4),
        "qualified": qualified,
        "speech_seconds": round(speech_seconds, 3),
        "identity_threshold": 0.78,
        "speaker_change": "not_calibrated",
        "diarization_segments": len(segments),
        "speaker_count_window": len(speaker_ids),
        "speaker_ids_window": speaker_ids,
        "speaker_intervals": speaker_intervals,
        "speaker_scope": "window_only",
        "rms": round(rms, 6),
        "inference_ms": round(elapsed, 2),
        "decision": "unknown"
    })

    return {
        "version": 3,
        "type": "speaker_result",
        "session_id": session,
        "segment_id": seq,
        "similarity_to_greg": qualified_score,
        "similarity_to_previous": None,
        "profile_candidate_id": None,
        "verified": False,
        "decision": "unknown"
    }

async def handle(reader, writer):
    session = None
    buffer = bytearray()
    seq = 0

    try:
        peer = writer.get_extra_info("socket")
        if hasattr(socket, "SO_PEERCRED"):
            uid = struct.unpack(
                "3i",
                peer.getsockopt(
                    socket.SOL_SOCKET,
                    socket.SO_PEERCRED,
                    12
                )
            )[1]
            if uid != os.getuid():
                return

        while True:
            header = await asyncio.wait_for(
                reader.readexactly(4), timeout=30
            )
            size = struct.unpack("!I", header)[0]

            if not 2 <= size <= 2048:
                break

            payload = await reader.readexactly(size)
            req = json.loads(payload)

            sid = req.get("session_id")

            if (
                req.get("version") != 3
                or not isinstance(sid, str)
                or not ID.fullmatch(sid)
            ):
                break

            if session is None:
                session = sid
            elif sid != session:
                break

            if req.get("type") == "end":
                break

            if (
                req.get("type") != "frame"
                or req.get("encoding") != "pcm_s16le"
                or req.get("sample_rate") != 16000
            ):
                break

            pcm = base64.b64decode(
                req.get("pcm_base64", ""),
                validate=True
            )

            if len(pcm) != 1024:
                break

            buffer.extend(pcm)

            # Experimental 4-second window.
            if len(buffer) >= 128000:
                seq += 1
                audio = bytes(buffer[:128000])
                del buffer[:128000]

                result = await asyncio.to_thread(
                    analyze, audio, session, seq
                )

                response = json.dumps(
                    result, separators=(",", ":")
                ).encode()

                writer.write(
                    struct.pack("!I", len(response))
                    + response
                )
                await writer.drain()

    except (
        asyncio.TimeoutError,
        asyncio.IncompleteReadError,
        ConnectionError
    ):
        pass
    except Exception as exc:
        record({
            "event": "sidecar_error",
            "kind": type(exc).__name__,
            "decision": "unknown"
        })
    finally:
        buffer.clear()
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass

async def main():
    SOCK.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)

    if SOCK.exists():
        raise RuntimeError("Socket already exists")

    server = await asyncio.start_unix_server(
        handle, path=str(SOCK)
    )
    os.chmod(SOCK, 0o600)

    print("IPC_V3_READY", flush=True)

    async with server:
        await server.serve_forever()

asyncio.run(main())
