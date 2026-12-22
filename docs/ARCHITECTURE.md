# Jarvis-Cornelius | Architecture

## Components

1. Cornelius Core: sessions, profiles, administration.
2. Perception: wake word, audio and camera.
3. VoiceTag: speaker diarization and Resemblyzer.
4. Localive: local voice services.
5. Voice Identity Registry: biometric references.
6. Personal Memory: profile-scoped memories.
7. Web Administration: configuration and enrollment.

## Validated production flow

Wake word
-> Cornelius session
-> VoiceTag IPC V3
-> Resemblyzer similarity
-> confirmed Gregory profile
-> personalized context and memory.

## Experimental multi-user flow

Voice enrollment
-> local biometric registry
-> Shadow comparison
-> advisory result.

Automatic multi-user profile selection is not enabled.

## Camera

Facial recognition remains present.
Its replacement is part of RC1-D-60.
