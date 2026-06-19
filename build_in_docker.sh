#!/usr/bin/env bash
# Build the Linux standalone executable using Docker (Linux/macOS hosts).
# Result: dist/outlook-mail-bot
set -euo pipefail
cd "$(dirname "$0")"

image="outlook-mail-bot-build"
container="omb-extract"

if ! docker version >/dev/null 2>&1; then
    echo "ERROR: Docker is not running. Start Docker and try again." >&2
    exit 1
fi

echo "Building Linux binary inside Docker..."
docker build -f Dockerfile.build -t "$image" .

docker rm -f "$container" >/dev/null 2>&1 || true
docker create --name "$container" "$image" >/dev/null
mkdir -p dist
docker cp "${container}:/app/dist/outlook-mail-bot" "dist/outlook-mail-bot"
docker rm "$container" >/dev/null

echo
echo "Done. Linux executable: dist/outlook-mail-bot"
echo "Ship that single file. Users run it with: chmod +x outlook-mail-bot && ./outlook-mail-bot"
