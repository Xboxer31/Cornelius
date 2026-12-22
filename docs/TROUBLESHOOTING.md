# Troubleshooting

## Wake word unavailable

Check jarvis-perception.service and the ONNX model.

## Speaker unknown

Check VoiceTag, IPC V3, audio quality and similarity scores.

## Voice enrollment fails

Inspect controlled error categories:
- AUDIO_TOO_QUIET
- AUDIO_CLIPPED
- INVALID_PCM_SIZE
- ENROLLMENT_FAILED

## VoiceTag socket

Check for stale Unix sockets only after verifying
that no active process owns the socket.

## Localive unavailable

Check localive.service, port 8787 and its local configuration.
