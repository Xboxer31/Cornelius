# RC1-D-60B | Voice Identity Registry

Status: Integrated, inactive.

## Architecture

- Existing Cornelius profile UUIDs
- Resemblyzer V2 embeddings
- float32[256], L2 normalized
- Local registry.json
- Local NumPy .npy files

## Operations

list, get, enroll, replace, disable, remove, validate, recover.

## Protections

- UUID validation
- Strict embedding filenames
- flock serialization
- Atomic registry publication
- Restricted file permissions
- Orphan recovery

## Production

Not connected to VoiceTag, SessionController or ProfileRepository.

RC1-D-59C remains unchanged.

## Next phase

RC1-D-60C: voice enrollment.
