# RC1-D-59C | Voice Identity Production Baseline

Status: Production validated, 22 December 2026.

## 1. Purpose

RC1-D-59C integrates voice-based identification into Jarvis-Cornelius.

The current implementation recognizes the enrolled Gregory profile
using VoiceTag, Resemblyzer V2 and session-scoped confirmation.

It does not yet implement multi-user voice enrollment.

## 2. Architecture

Wake word
-> Cornelius audio session
-> VoiceTag IPC V3
-> Resemblyzer V2 similarity
-> SessionController.confirmVoiceProfile()
-> Personal profile
-> Live instructions and tools
-> Personal memory attribution

The original perception audio path remains independent.

## 3. Production components

- jarvis-cornelius.service
- jarvis-perception.service
- localive.service
- rc1d58f01-voicetag Docker container

VoiceTag image:
jarvis-voicetag:rc1d58d-mpl

IPC socket:
/home/greg/rc1d58-voicetag/rc1d58f01/runtime/stream-v3-voicetag.sock

Activation:
RC1D58F_VOICETAG_SHADOW=1

The Node.js start script loads .env using:
node --env-file-if-exists=.env --import tsx server/index.ts

## 4. Voice recognition

Current profile:
Gregory

Profile ID:
82cf5b20-d98c-43e1-8c45-a74b02af0585

Recognition:
- Resemblyzer V2
- Similarity threshold: 0.78
- Confirmation: at least two positive observations
- Rolling window: three observations
- Zero/silent scores excluded
- Stale segment identifiers ignored
- Confirmation scoped to the active interaction

These parameters were validated for the current Gregory enrollment.
They are not calibrated for multiple household users.

Voice identity must not be treated as strong authentication
for security-sensitive actions.

## 5. Personalization and memory

After voice confirmation, Cornelius:
- Selects the existing personal profile.
- Updates Live instructions.
- Updates profile-specific tools.
- Associates eligible conversation turns with the profile.

Memory attribution remains subject to session and overlap checks.

Unknown or unconfirmed speech must not gain access
to private personal memories.

## 6. Validation

Production validation, 22 December 2026:

- Voice similarity: 0.8446, 0.8316, 0.8185
- Profile confirmed after two observations.
- Personal Live instructions loaded.
- Profile tools refreshed.
- memory_binding=true.
- One conversation turn retained.
- Two turns unattributed.
- Zero overlapping turns.

The complete retrieval of personal memories
during the first assistant response remains unverified.

## 7. Legacy components

The following audio connections were removed from
server/hardware.ts during P05:

- RC1-D-46 ContinuousShadow
- RC1-D-57L Audio Diagnostics

Their standalone processes were stopped during P06.

Six experimental RC1-D-58D Docker containers were removed.
The production VoiceTag container was preserved.

Eight historical Cornelius workspaces were deleted.

Legacy Speaker V2 code in server/live/transport.ts
remains conditionally gated and is not part of the
validated VoiceTag identity path.

## 8. Operations

Check services:

    systemctl --user is-active jarvis-cornelius.service
    systemctl --user is-active jarvis-perception.service
    systemctl --user is-active localive.service

Check VoiceTag:

    docker ps --filter name=rc1d58f01-voicetag

Check recent identity events:

    journalctl --user -u jarvis-cornelius.service --since "10 minutes ago" --no-pager -o cat | grep 'voice_profile_binding'

Expected successful identity event:
- profile=Gregory
- memory_binding=true
- positive_votes >= 2

## 9. Deployment baseline

Branch:
jarvis-security

Remote:
https://github.com/Xboxer31/Cornelius.git

Consolidated server/hardware.ts SHA-256:
a2b60237c7849d6db74f53969a5288ee67202cdb1c5b87e8be1d8ee00eef3f26

P05B deployment:
successful, service active.

P05C:
functional voice recognition confirmed.

Git commit and publication:
pending P08.

## 10. Limitations

- Only Gregory is enrolled in the validated identity path.
- Profile identification may occur after the first user utterance.
- Some early turns remain unattributed.
- VoiceTag Docker restart policy is currently no.
- Multi-user enrollment is not implemented.
- Facial recognition remains in the existing fork.
- RC1-D-60 will replace facial recognition with voice recognition.

## 11. Security and repository hygiene

Never commit:
- .env files or credentials
- Hugging Face tokens
- Personal voice embeddings
- Audio recordings
- Personal memories
- Runtime sockets and logs

Production biometric data must remain local.
