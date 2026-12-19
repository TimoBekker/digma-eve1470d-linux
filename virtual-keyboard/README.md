# Plasma Keyboard: follow the system layout

The stock `plasma-keyboard` 6.6.6 has its own language selector and keeps its
own `VirtualKeyboardSettings.locale`. Switching the system XKB layout (for
example with Alt+Shift) does not change the on-screen keyboard.

This patch makes Plasma Keyboard listen to KWin's `org.kde.keyboard` D-Bus
interface and apply the matching Qt Virtual Keyboard locale whenever the
system layout changes.

## What the patch changes

- Adds `src/layoutsync.{h,cpp}`, a small `QObject` that listens to
  `org.kde.keyboard /Layouts org.kde.KeyboardLayouts`:
  - `getLayoutsList()` and `getLayout()` at startup;
  - `layoutChanged(uint)` and `layoutListChanged()` signals.
  - It maps XKB layout names to Qt Virtual Keyboard locales (`us` →
    `en_US`, `ru` → `ru_RU`, plus a set of common layouts).
- In `src/main.cpp`, creates the object and exposes it to QML as `layoutSync`.
- In `src/qml/main.qml`, when `layoutSync.locale` changes (and at initial
  startup), sets `VirtualKeyboardSettings.locale` after updating the active
  locales.
- Adds the two source files to `src/CMakeLists.txt`.

The patch is against Plasma Keyboard 6.6.6 and is meant for the KDE Plasma
Wayland session. It preserves the upstream copyright and license headers.
Plasma Keyboard itself is available under its upstream KDE license.

## Build and install

The system `plasma-keyboard` package must be installed (it provides the QML
modules, styles and layouts). Build dependencies used on Ubuntu 26.04:

```sh
sudo apt install build-essential cmake ninja-build extra-cmake-modules pkg-config patch curl \
  qt6-base-dev qt6-base-private-dev qt6-declarative-dev qt6-wayland-dev qt6-wayland-private-dev \
  qt6-virtualkeyboard-dev \
  libkf6coreaddons-dev libkf6i18n-dev libkf6kcmutils-dev libkf6config-dev libkf6crash-dev \
  libwayland-dev wayland-protocols
sudo apt install plasma-keyboard
```

Then, from your normal user account:

```sh
./build-and-install.sh
```

The script downloads the Plasma Keyboard 6.6.6 source, applies
`plasma-keyboard-6.6.6-layout-sync.patch`, builds the `plasma-keyboard` target
and installs:

- `/usr/local/bin/plasma-keyboard-layoutsync`
- `/usr/local/share/applications/org.kde.plasma.keyboard-layoutsync.desktop`

Finally, tell KWin to launch that desktop file:

```sh
./configure-kwin.sh
```

This runs `kwriteconfig6 --notify` for:

```ini
[Wayland]
InputMethod=/usr/local/share/applications/org.kde.plasma.keyboard-layoutsync.desktop
VirtualKeyboardEnabled=true
```

KWin normally restarts the input method when the key changes. If not, toggle
the virtual keyboard in System Settings or log out and back in.

## Enable keyboard languages

The sync works only for locales that Qt Virtual Keyboard has enabled.

Open **System Settings → On-Screen Keyboard** and enable the languages used on
the tablet. For this device those are **English (US)** and **Russian**. As a
file, that is `~/.config/plasmakeyboardrc`:

```ini
[General]
enabledLocales=en_US,ru_RU
```

See [`plasmakeyboardrc.example`](plasmakeyboardrc.example). Plasma Keyboard and
KWin need to reload the keyboard after changing this; the KCM does that
automatically.

## Test

After switching the system layout (Alt+Shift, the layout applet, or
`org.kde.keyboard`), the on-screen keyboard should immediately use that
locale. Check the process:

```sh
ps -ef | grep '[p]lasma-keyboard'
```

It should show `/usr/local/bin/plasma-keyboard-layoutsync`.

## Limitations

- The patch follows **system → keyboard** only. Choosing a language in the
  on-screen keyboard's own popup still changes only the keyboard locale, not
  the system layout.
- If the active XKB layout name is not in the mapping, the current locale is
  left unchanged. Add the mapping in `src/layoutsync.cpp` and rebuild if
  needed.
- The patch is pinned to 6.6.6. Newer Plasma Keyboard versions may need the
  patch rebased.
- This is a locally built, patched keyboard, not an official KDE package.

## Revert

Put the stock desktop entry back and remove the custom files:

```sh
kwriteconfig6 --notify --file kwinrc --group Wayland --key InputMethod \
  /usr/share/applications/org.kde.plasma.keyboard.desktop
sudo rm -f /usr/local/bin/plasma-keyboard-layoutsync \
  /usr/local/share/applications/org.kde.plasma.keyboard-layoutsync.desktop
```

Restart the virtual keyboard or log out/in.
