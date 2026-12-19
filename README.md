# Digma EVE 1470D (ES1278EW) on Linux

Small set of fixes and helpers for running Linux/KDE Plasma on the
Digma EVE 1470D / ES1278EW 2-in-1 tablet.

Tested on:

- Digma EVE 1470D (ES1278EW), Intel Celeron N4000, 10.1" 1280x800 display
- Silead MSSL1680 touchscreen (`silead_ts`), MXC6655 accelerometer (`mxc4005`)
- Ubuntu 26.04.1, kernel `7.0.0-48-generic`
- KDE Plasma 6.6.7, KWin 6.6.7, `plasma-keyboard` 6.6.6, Qt 6.10.2, KF6 6.24
- KDE Plasma Wayland session

The repository is specific to this hardware/firmware combination. The touch
calibration and the right-click helper, in particular, should not be used
unchanged on another panel without checking the coordinates.

## What is included

| Folder | Fix |
|---|---|
| [`touchscreen/`](touchscreen/README.md) | Extract and install the official Digma Silead firmware, and install the matching udev/libinput calibration. |
| [`orientation/`](orientation/README.md) | Make `iio-sensor-proxy` poll the MXC6655 accelerometer and configure KWin output auto-rotation. |
| [`virtual-keyboard/`](virtual-keyboard/README.md) | A small Plasma Keyboard patch so the on-screen keyboard follows the system XKB layout. |
| [`login-screen/`](login-screen/README.md) | Give the SDDM Wayland greeter its own virtual keyboard and auto-rotation configuration. |
| [`right-click/`](right-click/README.md) | Two-finger-tap right click for applications that do not provide a touch context menu (for example, Dolphin). |

## Install order

Run the commands from the repository root. Individual steps are described in
each folder's README.

```sh
# 1. Touchscreen firmware
#    Obtain SileadTouch.sys from the official Digma driver archive first.
sudo ./touchscreen/firmware/install.sh /path/to/SileadTouch.sys
sudo ./touchscreen/install-udev.sh

# 2. Orientation sensor
sudo apt install iio-sensor-proxy
sudo ./orientation/install.sh
# Then configure KWin auto-rotation, see orientation/README.md.

# 3. Virtual keyboard
#    Install the build dependencies first (see virtual-keyboard/README.md).
./virtual-keyboard/build-and-install.sh
./virtual-keyboard/configure-kwin.sh
# Enable the needed keyboard languages, see virtual-keyboard/README.md.

# 4. SDDM login screen
sudo ./login-screen/install.sh

# 5. Two-finger right click
sudo apt install python3-evdev
sudo ./right-click/install.sh "$USER"
```

A reboot after the firmware and udev changes is recommended.

## Notes and limitations

- **The vendor firmware is not distributed here.** It is proprietary.
  [`touchscreen/firmware/`](touchscreen/firmware/README.md) explains how to
  obtain the official driver from Digma and extract the exact image. Do not
  substitute the widely copied 43,032-byte community firmware; it produced
  incorrect coordinates and unstable multi-touch on this tablet.
- **KDE has no universal touchscreen right click.** KWin deliberately leaves
  long-press/two-finger behavior to applications. Plasma's desktop and widgets
  handle long press themselves, but applications such as Dolphin do not. This
  is discussed in [KDE bug 403806](https://bugs.kde.org/show_bug.cgi?id=403806).
  The helper in `right-click/` therefore emulates a mouse; a pointer briefly
  appears when it injects the click.
- The virtual keyboard patch is against `plasma-keyboard` 6.6.6. A newer
  KDE release may need the patch rebased. It follows the system XKB layout;
  switching language with the keyboard's own popup does not change the system
  layout.
- The SDDM greeter runs KWin as the `sddm` user, with its own configuration in
  `/var/lib/sddm/.config/`. The user's KWin input-method, tablet-mode, and
  output-rotation settings do not apply there. The [`login-screen/`](login-screen/README.md)
  component configures the stock Plasma Keyboard and tablet/auto-rotation for
  that separate session.
- The scripts that modify system files need root. Read them before running.
- The repository authors are not affiliated with Digma or KDE.

## Credits

- The Plasma Keyboard patch is based on
  [KDE Plasma Keyboard](https://invent.kde.org/plasma/plasma-keyboard) 6.6.6.
  The upstream license notices are preserved in the patch and its files.
- The firmware page format used by `touchscreen/firmware/extract_firmware.py`
  is documented by the
  [onitake/gsl-firmware](https://github.com/onitake/gsl-firmware) `scanwindrv`
  tool. The Python extractor here is an independent implementation.
- Firmware source: the official Digma EVE 1470D / ES1278EW Windows driver
  package (`SileadTouch.sys`).

## License

Repository code and documentation are licensed under
[GPL-3.0-or-later](LICENSE), except where a file or the KDE patch retains its
own upstream license. The vendor firmware and driver archive are not part of
this repository and remain under their respective licenses.
