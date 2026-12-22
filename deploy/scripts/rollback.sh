#!/bin/sh
set -eu

echo "Rollback requires a previously validated Git reference."
echo "Do not overwrite production data or biometric files."
echo "No automatic rollback is performed by this script."

exit 1
