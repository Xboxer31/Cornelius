# Installation

## Reference environment

- Python 3.12.13
- Node.js 24.24.0
- npm 12.2.3
- Docker
- systemd user services

## Preparation

1. Clone Xboxer31/Cornelius.
2. Install Node.js dependencies.
3. Build the frontend.
4. Create the Python perception environment.
5. Install Localive from its pinned upstream commit.
6. Apply the validated Localive patch.
7. Build the VoiceTag Docker image.
8. Download the required models.
9. Configure secrets and local paths.
10. Install systemd services.
11. Validate IPC and wake word.
12. Enroll voice profiles.

## Important

This document is a deployment blueprint.

PACKAGE-02B has not yet validated a clean installation.
Do not use it as an unattended production installer.
