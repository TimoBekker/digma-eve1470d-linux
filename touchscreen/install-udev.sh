#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
    echo "Run as root: sudo $0" >&2
    exit 1
fi

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

install -Dm644 "$here/udev/99-touchscreen.hwdb" /etc/udev/hwdb.d/99-touchscreen.hwdb

systemd-hwdb update
udevadm control --reload
udevadm trigger --subsystem-match=input || true

echo "Touchscreen hwdb installed."
echo "Reboot recommended so the new properties are applied from device probe."
