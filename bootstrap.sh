#!/usr/bin/env bash
# claude-fuel one-line installer.
#   curl -fsSL https://raw.githubusercontent.com/JimNewaz/claude-fuel/main/bootstrap.sh | bash
#
# Clones (or updates) claude-fuel into a stable location and runs install.sh.
# No manual git clone needed; safe to re-run to update.
set -euo pipefail

REPO="${CLAUDE_FUEL_REPO:-https://github.com/JimNewaz/claude-fuel.git}"
BRANCH="${CLAUDE_FUEL_BRANCH:-main}"
DIR="${CLAUDE_FUEL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/claude-fuel}"

say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }

command -v git >/dev/null 2>&1 || { echo "git is required"; exit 1; }

if [ -d "$DIR/.git" ]; then
  say "Updating existing install in $DIR"
  git -C "$DIR" fetch --quiet origin "$BRANCH"
  git -C "$DIR" checkout --quiet "$BRANCH"
  git -C "$DIR" reset --hard --quiet "origin/$BRANCH"
else
  say "Cloning into $DIR"
  rm -rf "$DIR"
  git clone --quiet --branch "$BRANCH" "$REPO" "$DIR"
fi

say "Running installer…"
exec bash "$DIR/install.sh"
