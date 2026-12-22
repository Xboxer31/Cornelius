#!/bin/sh
set -eu

echo "Jarvis-Cornelius deployment preparation"

command -v node >/dev/null
command -v npm >/dev/null
command -v python3 >/dev/null
command -v docker >/dev/null
command -v git >/dev/null

echo "Node:"
node --version

echo "npm:"
npm --version

echo "Python:"
python3 --version

echo "Docker:"
docker --version

echo "RESULT: PREPARATION_CHECK_PASS"
echo "INSTALLATION_PERFORMED: NO"
