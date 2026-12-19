#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
    echo "Run as root: sudo $0" >&2
    exit 1
fi

sddm_user=${SDDM_USER:-sddm}
locales=${SDDM_KEYBOARD_LOCALES:-en_US,ru_RU}
input_method=${SDDM_INPUT_METHOD:-/usr/share/applications/org.kde.plasma.keyboard.desktop}
rotation_policy=${SDDM_AUTO_ROTATION_POLICY:-Always}

if [[ ! -f "$input_method" ]]; then
    echo "Virtual keyboard desktop file not found: $input_method" >&2
    echo "Install the plasma-keyboard package first." >&2
    exit 1
fi
case "$rotation_policy" in
    Always|InTabletMode|Never) ;;
    *)
        echo "Invalid SDDM_AUTO_ROTATION_POLICY: $rotation_policy" >&2
        exit 1
        ;;
esac
if ! command -v runuser >/dev/null 2>&1; then
    echo "runuser is required for this script." >&2
    exit 1
fi
if ! command -v kwriteconfig6 >/dev/null 2>&1; then
    echo "kwriteconfig6 is required for this script." >&2
    exit 1
fi

passwd_entry=$(getent passwd "$sddm_user" || true)
if [[ -z "$passwd_entry" ]]; then
    echo "SDDM user '$sddm_user' not found." >&2
    exit 1
fi
sddm_home=$(printf '%s\n' "$passwd_entry" | cut -d: -f6)
sddm_config="$sddm_home/.config"

if [[ ! -d "$sddm_config" ]]; then
    echo "SDDM config directory not found: $sddm_config" >&2
    exit 1
fi
if [[ ! -d "$sddm_home" ]]; then
    echo "SDDM home directory not found: $sddm_home" >&2
    exit 1
fi

run_as_sddm() {
    runuser -u "$sddm_user" -- env \
        HOME="$sddm_home" XDG_CONFIG_HOME="$sddm_config" "$@"
}

timestamp=$(date +%Y%m%d-%H%M%S)
for file in kwinrc kwinoutputconfig.json plasmakeyboardrc; do
    if [[ -e "$sddm_config/$file" ]]; then
        cp -a "$sddm_config/$file" "$sddm_config/$file.digma-backup-$timestamp"
    fi
done

# The SDDM Wayland greeter is KWin running as the sddm user. It needs its own
# input method and tablet-mode settings; the logged-in user's KWin config is
# not used there.
run_as_sddm kwriteconfig6 --file kwinrc --group Wayland --key InputMethod "$input_method"
run_as_sddm kwriteconfig6 --file kwinrc --group Wayland --key VirtualKeyboardEnabled true
run_as_sddm kwriteconfig6 --file kwinrc --group Input --key TabletMode on
run_as_sddm kwriteconfig6 --file plasmakeyboardrc --group General \
    --key enabledLocales "$locales"

# KScreen stores the per-output auto-rotation policy in kwinoutputconfig.json.
# Set it to Always so login-screen rotation does not depend on KWin's tablet
# mode detection. If the file does not exist yet, it will be created by the
# greeter on a later run; rerun this script after that if needed.
if [[ -f "$sddm_config/kwinoutputconfig.json" ]]; then
    run_as_sddm python3 - "$sddm_config/kwinoutputconfig.json" "$rotation_policy" <<'PY'
import json
import sys

path, policy = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as handle:
    data = json.load(handle)

changed = False
for section in data:
    if not isinstance(section, dict):
        continue
    for entry in section.get("data", []):
        if isinstance(entry, dict) and "connectorName" in entry:
            if entry.get("autoRotation") != policy:
                entry["autoRotation"] = policy
                changed = True

if changed:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=4)
        handle.write("\n")
PY
else
    echo "Note: $sddm_config/kwinoutputconfig.json does not exist yet." >&2
    echo "      Log in/out once, then rerun this script to set the auto-rotation policy." >&2
fi

echo "SDDM greeter configured:"
echo "  user:           $sddm_user ($sddm_home)"
echo "  input method:   $input_method"
echo "  enabledLocales: $locales"
echo "  autoRotation:   $rotation_policy"
echo
echo "Log out or reboot to test the login screen."
echo "If the greeter's virtual keyboard still does not appear, see login-screen/README.md"
echo "for the SDDM autologin fallback."
