# Touchscreen

The stock Linux `silead_ts` driver handles the MSSL1680, but the tablet needs
the correct firmware and the matching input calibration.

## 1. Firmware

Follow [`firmware/README.md`](firmware/README.md). In short:

```sh
sudo ./firmware/install.sh /path/to/SileadTouch.sys
```

The script extracts the firmware from the official Digma Windows driver,
checks its SHA-256, backs up an existing image, and installs
`/lib/firmware/silead/mssl1680.fw`.

Do not use the 43,032-byte community firmware that is often recommended for
this panel; it caused bad coordinates and unstable multi-touch in testing. The
official firmware is 39,336 bytes, SHA-256:

```text
14253f20cea2e055949755b5b8121b27d58a713d16ac571e04b52afe817f515e
```

## 2. Calibration

Install the udev hwdb file:

```sh
sudo ./install-udev.sh
```

That copies [`udev/99-touchscreen.hwdb`](udev/99-touchscreen.hwdb) to
`/etc/udev/hwdb.d/`, updates the hwdb, and reloads udev. A reboot is
recommended.

The file sets:

- touch axis ranges `0..1726` and `0..1150` for both the single-touch and MT
  axes;
- `LIBINPUT_CALIBRATION_MATRIX=0 1 0 -1 0 1`.

These values are specific to this panel and firmware. Use them only after
installing the official firmware image above.

## Verification

After a reboot:

```sh
sha256sum /lib/firmware/silead/mssl1680.fw
sudo libinput list-devices | sed -n '/silead_ts/,/^$/p'
```

The installed firmware hash should match the official hash above, and
`libinput` should list the device with `Capabilities: touch` and the
calibration matrix shown above.

If the touchscreen works but the calibration is still wrong, do not edit the
right-click helper constants. Re-check the firmware version and the hwdb
values first; the helper assumes this exact calibrated coordinate system.
