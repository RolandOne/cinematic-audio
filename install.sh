#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
for tool in python3 ffmpeg ffprobe; do
  command -v "$tool" >/dev/null || { echo "Install $tool first" >&2; exit 1; }
done
case "${1:-both}" in
  both) set -- .agents .claude ;;
  codex) set -- .agents ;;
  claude) set -- .claude ;;
  *) echo 'Usage: sh install.sh [both|codex|claude]' >&2; exit 2 ;;
esac
for agent do
  dest="$HOME/$agent/skills/cinematic-audio"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    [ "$(readlink "$dest" || true)" = "$root" ] || { echo "Existing installation at $dest" >&2; exit 1; }
  fi
done
python3 -m venv "$root/.venv"
"$root/.venv/bin/python" -m pip install -r "$root/requirements.txt"
for agent do
  dest="$HOME/$agent/skills/cinematic-audio"
  mkdir -p "$(dirname "$dest")"
  [ -L "$dest" ] || ln -s "$root" "$dest"
  echo "$dest → $root"
done
