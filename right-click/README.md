# Two-finger tap right click

KWin has no generic, system-level right click for touchscreens. Plasma's own
desktop and widgets handle a long press themselves, but ordinary applications
such as Dolphin do not, so a folder's context menu cannot be reached by touch.
This is discussed in [KDE bug 403806](https://bugs.kde.org/show_bug.cgi?id=403806).

This service adds a two-finger tap → right click for the Silead touchscreen.
It is deliberately small and does not grab the touchscreen: normal touch
events still reach the compositor and applications.

## Gesture

- Touch the screen with exactly two fingers.
- The second finger must land within 0.35 s of the first.
- Both fingers must be lifted within 1.0 s of the first contact.
- Each finger may move at most 90 device units from where it landed.
- The right click is injected at the **midpoint between the two contacts**.
- Three or more fingers cancel the gesture.

The constants are at the top of `two_finger_tap_rightclick.py` if you need to
tune them.

## How it works

- Reads `/dev/input/event*` for the device named `silead_ts` with `evdev`,
  without EVIOCGRAB, so KWin still receives the same events.
- Tracks the MT slots and computes the midpoint from the two contacts.
- Converts raw touch coordinates to logical screen coordinates using the same
  libinput calibration and the current KWin output rotation (read with
  `kscreen-doctor`).
- Creates a virtual absolute pointer and sends absolute motion to that screen
  point, followed by `BTN_RIGHT` down/up. KWin places the pointer there and
  the focused application opens its context menu at that position.
- Waits briefly after the fingers are lifted so KWin can finish its touch
  sequence and update pointer focus before the click.

Because this is an injected mouse click, the pointer appears briefly at the
click location. That is inherent to a generic application-level right click
without reworking every application.

The default coordinates are for the Digma EVE 1470D with the official
firmware and the calibrated axis ranges installed by
[`../touchscreen/`](../touchscreen/README.md).

## Requirements

- Ubuntu/Debian with systemd and KDE Plasma Wayland
- `python3-evdev`
- `kscreen-doctor` (from KScreen)
- root only for the service (it reads `/dev/input` and writes `/dev/uinput`)

```sh
sudo apt install python3-evdev
# kscreen-doctor is normally present with KDE; install the KScreen utilities if not.
```

## Install

```sh
sudo ./install.sh "$USER"
```

Run it from your desktop terminal, or run `sudo ./install.sh` without an
argument (the script uses `SUDO_USER`). The script detects the desktop user's
UID and installs a systemd unit with the matching

- `XDG_RUNTIME_DIR=/run/user/<uid>`
- `DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/<uid>/bus`

It installs the helper to `/usr/local/bin/two_finger_tap_rightclick.py`,
enables the unit and starts it.

The service logs to the systemd journal:

```sh
journalctl -u twofinger-rightclick -f
```

The virtual pointer appears in input-device lists as
`Two Finger Right Click Pointer`; this is expected.

## Test

Tap two fingers close together on a folder in Dolphin. The context menu
should open between the two fingers. Normal single-finger touches still work
as before.

If it does not:

- check `journalctl -u twofinger-rightclick -f` for a detected tap and a
  logical click coordinate;
- confirm `libinput list-devices` shows `silead_ts` with `Capabilities: touch`;
- confirm the current output rotation and geometry reported by
  `kscreen-doctor -o` are correct;
- make sure a real mouse is not being moved at the same moment; a physical
  mouse would move the pointer away from the injected position.

## Uninstall

```sh
sudo systemctl disable --now twofinger-rightclick.service
sudo rm /etc/systemd/system/twofinger-rightclick.service \
  /usr/local/bin/two_finger_tap_rightclick.py
sudo systemctl daemon-reload
```

## License

The helper is licensed under GPL-3.0-or-later.
