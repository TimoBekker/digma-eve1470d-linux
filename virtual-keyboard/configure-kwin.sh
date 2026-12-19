#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

if ! command -v kwriteconfig6 >/dev/null 2>&1; then
    echo "kwriteconfig6 not found; configure the virtual keyboard in System Settings instead." >&2
    exit 1
fi

kwriteconfig6 --notify --file kwinrc --group Wayland --key InputMethod \
    /usr/local/share/applications/org.kde.plasma.keyboard-layoutsync.desktop
kwriteconfig6 --notify --file kwinrc --group Wayland --key VirtualKeyboardEnabled true

echo "KWin is now configured to launch /usr/local/bin/plasma-keyboard-layoutsync."
echo "If the virtual keyboard does not restart immediately, toggle it in System Settings."
