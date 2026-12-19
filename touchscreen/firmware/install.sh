#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
    echo "Run as root: sudo $0 <SileadTouch.sys | firmware_00.fw>" >&2
    exit 1
fi

if [[ $# -ne 1 ]]; then
    echo "Usage: sudo $0 <SileadTouch.sys | firmware_00.fw>" >&2
    exit 1
fi

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
input=$1
destination=/lib/firmware/silead/mssl1680.fw
expected=14253f20cea2e055949755b5b8121b27d58a713d16ac571e04b52afe817f515e

tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

fwfile=
if [[ -f "$input" ]] && \
   [[ "$(sha256sum "$input" | awk '{print $1}')" == "$expected" ]]; then
    fwfile=$input
else
    fwfile=$(python3 "$here/extract_firmware.py" "$input" \
        --out-dir "$tmpdir" --expect-sha256 "$expected")
fi

if [[ -z "$fwfile" || ! -f "$fwfile" ]]; then
    echo "Could not obtain the official Digma firmware (SHA-256 $expected)." >&2
    exit 1
fi

if [[ -e "$destination" ]]; then
    backup="${destination}.bak.$(date +%Y%m%d-%H%M%S)"
    cp -a "$destination" "$backup"
    echo "Backed up existing firmware to $backup"
fi

install -Dm644 "$fwfile" "$destination"
echo "Installed $destination"
sha256sum "$destination"
echo
echo "Reboot to let silead_ts load the new firmware."
echo "If your driver is loaded from initramfs, run:"
echo "  sudo update-initramfs -u -k all"
