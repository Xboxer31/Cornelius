# Localive integration

Upstream:
https://github.com/lfpoulain/localive.git

Reference commit:
686fe079e1963853b1afb7df09b48be6769a366e

Local modifications:
localive.patch

## Installation

Clone the upstream repository and check out the reference commit.

Apply the patch using:

    git apply --check localive.patch
    git apply localive.patch

Create a Python 3.12 virtual environment.

Install Localive using its pyproject.toml.

## Configuration

Copy localive.toml.example to localive.toml.

Do not commit the real configuration.

## Runtime

The BC-250 currently uses:

    python -m localive --external-brain --host 0.0.0.0 --port 8787

## Validation

The patch must be applied and the Localive test suite
executed before deployment.

The local patch has not yet been validated against
a fresh clone in PACKAGE-02B.
