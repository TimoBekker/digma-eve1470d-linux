#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
    echo "Run as root: sudo $0" >&2
    exit 1
fi

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

install -Dm644 "$here/udev/81-iio-mxc4005-poll.rules" \
    /etc/udev/rules.d/81-iio-mxc4005-poll.rules

udevadm control --reload
udevadm trigger --subsystem-match=iio || true
systemctl restart iio-sensor-proxy 2>/dev/null || true

echo "Accelerometer polling rule installed."
echo "If iio-sensor-proxy is not installed: sudo apt install iio-sensor-proxy"
echo "Then configure KWin auto-rotation (see orientation/README.md)."
