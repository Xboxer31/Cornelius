
import base64
import json
import socket
import struct
import sys
import wave
from pathlib import Path

sock_path = sys.argv[1]
wav_path = sys.argv[2]

with wave.open(wav_path, "rb") as w:
    if (
        w.getnchannels() != 1
        or w.getsampwidth() != 2
        or w.getframerate() != 16000
    ):
        raise SystemExit("STOP: WAV must be PCM16 mono 16k")

    pcm = w.readframes(w.getnframes())

session = "rc1d58f01-test"

with socket.socket(
    socket.AF_UNIX, socket.SOCK_STREAM
) as s:
    s.settimeout(120)
    s.connect(sock_path)

    # Send one 4-second window.
    for offset in range(0, 128000, 1024):
        frame = pcm[offset:offset + 1024]
        if len(frame) < 1024:
            frame = frame.ljust(1024, b"\x00")

        req = {
            "version": 3,
            "type": "frame",
            "session_id": session,
            "encoding": "pcm_s16le",
            "sample_rate": 16000,
            "pcm_base64": base64.b64encode(
                frame
            ).decode()
        }

        body = json.dumps(req).encode()
        s.sendall(
            struct.pack("!I", len(body)) + body
        )

    def recv_exact(n):
        data = b""
        while len(data) < n:
            chunk = s.recv(n - len(data))
            if not chunk:
                raise RuntimeError("IPC connection closed")
            data += chunk
        return data

    length = struct.unpack(
        "!I", recv_exact(4)
    )[0]

    result = json.loads(
        recv_exact(length)
    )

    assert result["version"] == 3
    assert result["type"] == "speaker_result"
    assert result["session_id"] == session
    assert result["decision"] == "unknown"

    print("IPC_RESULT:", result)
    print("RESULT: RC1-D-58F01_IPC_PASS")
