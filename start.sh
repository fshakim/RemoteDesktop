#!/usr/bin/env bash
# Menyiapkan virtualenv saat pertama kali, lalu menjalankan server.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
# venv disimpan di home, bukan di folder proyek (drive NTFS/dipakai bersama Windows)
VENV="${XDG_DATA_HOME:-$HOME/.local/share}/remotedesktop/venv"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
if ! cmp -s requirements.txt "$VENV/requirements.installed"; then
    "$VENV/bin/pip" install -r requirements.txt
    cp requirements.txt "$VENV/requirements.installed"
fi
exec "$VENV/bin/python" server.py "$@"
