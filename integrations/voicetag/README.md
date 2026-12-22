# VoiceTag | Jarvis-Cornelius

## Purpose

Local speaker diarization and Resemblyzer-based voice recognition.

## Production reference

- RC1-D-59C
- Python 3.12
- PyTorch CPU 2.5.1
- pyannote.audio 3.3.2
- Resemblyzer 0.1.4

## IPC

Unix socket, framed JSON protocol V3.

Audio:
- PCM signed 16-bit
- Mono
- 16 kHz

The existing server.py implementation is preserved.

## Important

The source currently contains RC1-D-specific paths and
Gregory-specific reference handling.

These must be parameterized and tested before a clean
installation can be considered reproducible.

The Dockerfile is a reconstruction candidate.
Its build has not yet been validated.

Never commit:
- Voice embeddings
- Hugging Face tokens
- Audio recordings
- Runtime logs
