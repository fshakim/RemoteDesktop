#!/usr/bin/env bash
# Pemasangan sekali untuk mode monitor tambahan di Linux.
#
#   sudo bash setup-monitor.sh            pasang
#   sudo bash setup-monitor.sh --remove   copot
#
# Yang dipasang: satu perintah kecil milik root yang hanya bisa menandai port layar eksternal
# sebagai "tersambung" atau mengembalikannya, dan aturan sudo agar akun Anda boleh
# menjalankan perintah ITU SAJA tanpa password.
set -euo pipefail

HELPER=/usr/local/sbin/remotedesktop-connector
SUDOERS=/etc/sudoers.d/remotedesktop

[ "$(id -u)" = 0 ] || { echo "Jalankan dengan sudo: sudo bash setup-monitor.sh"; exit 1; }

if [ "${1:-}" = "--remove" ]; then
    rm -f "$HELPER" "$SUDOERS"
    echo "Sudah dicopot."
    exit 0
fi

USER_NAME=${SUDO_USER:-}
if ! [[ "$USER_NAME" =~ ^[a-z_][a-z0-9_-]*$ ]] || [ "$USER_NAME" = root ]; then
    echo "Jalankan dari akun biasa memakai sudo, bukan langsung sebagai root."
    exit 1
fi

TMP=$(mktemp)
trap 'rm -f "$TMP"' EXIT

cat > "$TMP" <<'HELPER_SCRIPT'
#!/bin/sh
# Dipasang oleh setup-monitor.sh (Remote Desktop). Hanya mengubah status port layar eksternal.
PATH=/usr/sbin:/usr/bin:/sbin:/bin
[ "$#" -eq 2 ] || exit 2
case "$1" in on|detect) ;; *) exit 2 ;; esac
case "$2" in *[!A-Za-z0-9-]*) exit 2 ;; esac
printf '%s' "$2" | grep -Eqx 'card[0-9]+-(HDMI-A|DP|DVI-I|DVI-D|VGA)-[0-9]+' || exit 2
file="/sys/class/drm/$2/status"
[ -f "$file" ] || exit 3
echo "$1" > "$file"
HELPER_SCRIPT
install -d -m 755 /usr/local/sbin
install -o root -g root -m 755 "$TMP" "$HELPER"

printf '%s ALL=(root) NOPASSWD: %s\n' "$USER_NAME" "$HELPER" > "$TMP"
visudo -cf "$TMP" >/dev/null
install -o root -g root -m 440 "$TMP" "$SUDOERS"

echo "Terpasang untuk akun $USER_NAME. Jalankan ulang server Remote Desktop."
