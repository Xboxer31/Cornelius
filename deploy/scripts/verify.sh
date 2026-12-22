#!/bin/sh
set -eu

echo "Jarvis-Cornelius verification"

systemctl --user is-active jarvis-cornelius.service
systemctl --user is-active jarvis-perception.service
systemctl --user is-active localive.service

docker ps --format '{{.Names}} {{.Status}}'

echo "RESULT: SERVICE_INSPECTION_COMPLETE"
echo "VOICE_RECOGNITION_VALIDATED: NO"
