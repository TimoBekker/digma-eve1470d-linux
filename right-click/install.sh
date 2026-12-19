#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
    echo "Run as root: sudo $0 [desktop-user]" >&2
    exit 1
fi

desktop_user=${1:-${SUDO_USER:-}}
if [[ -z "$desktop_user" || "$desktop_user" == "root" ]]; then
    echo "Usage: sudo $0 <desktop-user>" >&2
    echo "Example: sudo $0 $USER" >&2
    exit 1
fi

if ! id "$desktop_user" >/dev/null 2>&1; then
    echo "Unknown user: $desktop_user" >&2
    exit 1
fi

uid=$(id -u "$desktop_user")
runtime_dir="/run/user/$uid"
wayland_display=${WAYLAND_DISPLAY:-wayland-0}

if [[ ! -d "$runtime_dir" ]]; then
    echo "Warning: $runtime_dir does not exist (is $desktop_user logged in?)" >&2
fi
if ! command -v kscreen-doctor >/dev/null 2>&1; then
    echo "Warning: kscreen-doctor not found; screen rotation detection may fail." >&2
    echo "         Install the package providing kscreen-doctor if needed." >&2
fi
if ! python3 -c 'import evdev' >/dev/null 2>&1; then
    echo "The python3-evdev package is required." >&2
    echo "Install it with: sudo apt install python3-evdev" >&2
    exit 1
fi

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

install -Dm755 "$here/two_finger_tap_rightclick.py" \
    /usr/local/bin/two_finger_tap_rightclick.py

sed \
    -e "s|@RUNTIME_DIR@|$runtime_dir|g" \
    -e "s|@WAYLAND_DISPLAY@|$wayland_display|g" \
    "$here/twofinger-rightclick.service.in" \
    > /etc/systemd/system/twofinger-rightclick.service

systemctl daemon-reload
systemctl enable twofinger-rightclick.service
systemctl restart twofinger-rightclick.service

echo "Installed and started twofinger-rightclick.service for $desktop_user."
echo "Check logs with: journalctl -u twofinger-rightclick -f"
