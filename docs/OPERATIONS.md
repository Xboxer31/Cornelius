# Operations

## Services

- jarvis-cornelius.service
- jarvis-perception.service
- localive.service
- VoiceTag Docker

## Health checks

Use deploy/scripts/verify.sh.

## Updates

1. Verify the current Git reference.
2. Validate the candidate.
3. Preserve a rollback reference.
4. Update one component at a time.
5. Validate real wake word and speaker recognition.

## Rollback

Restore the previously validated version and
its compatible configuration.

Never automatically delete biometric data.
