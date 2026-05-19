#!/usr/bin/env bash
# Run SSH commands on meerya.local. Uses SSH keys if set up; otherwise sshpass if MEERYA_SSH_PASSWORD is set.
# Usage:  ./meerya-ssh.sh 'command'   or   ./meerya-ssh.sh   (interactive shell)

set -e
HOST="${MEERYA_SSH_HOST:-meerya@meerya.local}"

if [[ -n "${MEERYA_SSH_PASSWORD:-}" ]]; then
  exec sshpass -p "$MEERYA_SSH_PASSWORD" ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 "$HOST" "$@"
else
  exec ssh -o ConnectTimeout=10 "$HOST" "$@"
fi
