#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

version=6.6.6
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

for tool in curl tar patch cmake ninja; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "Missing build tool: $tool" >&2
        echo "Install the development dependencies listed in README.md." >&2
        exit 1
    fi
done

if [[ ${EUID:-$(id -u)} -eq 0 ]]; then
    SUDO=()
else
    SUDO=(sudo)
fi

workdir=$(mktemp -d /tmp/plasma-keyboard-build.XXXXXX)
trap 'rm -rf "$workdir"' EXIT

source_url="https://codeload.github.com/KDE/plasma-keyboard/tar.gz/refs/tags/v${version}"
mkdir -p "$workdir/source"
curl -fLsS --retry 3 --max-time 300 \
    -o "$workdir/plasma-keyboard-${version}.tar.gz" "$source_url"
tar -xzf "$workdir/plasma-keyboard-${version}.tar.gz" \
    -C "$workdir/source" --strip-components=1

cd "$workdir/source"
patch -p1 < "$here/plasma-keyboard-${version}-layout-sync.patch"

cmake -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local \
    -S . -B build
ninja -C build plasma-keyboard

"${SUDO[@]}" install -Dm755 build/bin/plasma-keyboard \
    /usr/local/bin/plasma-keyboard-layoutsync
"${SUDO[@]}" install -Dm644 \
    "$here/org.kde.plasma.keyboard-layoutsync.desktop" \
    /usr/local/share/applications/org.kde.plasma.keyboard-layoutsync.desktop

echo
echo "Installed /usr/local/bin/plasma-keyboard-layoutsync."
echo "Next: run ./configure-kwin.sh from your desktop session."
echo "Then enable the needed languages in System Settings -> Virtual Keyboard"
echo "(or use plasmakyboardrc.example)."
