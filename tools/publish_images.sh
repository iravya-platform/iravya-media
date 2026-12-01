#!/usr/bin/env bash
# Usage: tools/publish_images.sh <folder-name e.g. 2026-12-02-bio-mistakes> <img1.jpg> [img2.jpg ...]
# Copies images into media/<folder>/, commits, pushes to main, waits until the
# public raw URLs respond, and prints one raw URL per line.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
NAME="$1"; shift
DEST="$REPO/media/$NAME"
mkdir -p "$DEST"
for f in "$@"; do cp "$f" "$DEST/"; done
cd "$REPO"
git add "media/$NAME"
git -c user.name="IRAVYA Agent" -c user.email="agent@users.noreply.github.com" commit -q -m "media: $NAME" || true
git -c push.negotiate=true push -q origin HEAD:main
BASE="https://raw.githubusercontent.com/iravya-platform/iravya-media/main/media/$NAME"
for f in "$@"; do
  url="$BASE/$(basename "$f")"
  for i in $(seq 1 20); do
    code=$(curl -s -o /dev/null -w '%{http_code}' "$url" || echo 000)
    [ "$code" = "200" ] && break
    sleep 6
  done
  if [ "$code" != "200" ]; then
    echo "ERROR: $url not public (HTTP $code). Is the repo public?" >&2
    exit 2
  fi
  echo "$url"
done
