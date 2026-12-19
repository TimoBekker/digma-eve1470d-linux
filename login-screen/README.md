# SDDM login screen: virtual keyboard and auto-rotation

The SDDM greeter is not your Plasma session. With the Kubuntu Wayland setup
it runs KWin as the dedicated `sddm` user, using `/var/lib/sddm/.config/`.
The user's KWin settings (input method, tablet mode, output rotation) do not
apply there. That is why the login screen initially had no touch keyboard and
stayed in the native portrait orientation.

## Fix

[`install.sh`](install.sh) configures the greeter's KWin:

- `[Wayland] InputMethod` points at the stock Plasma Keyboard desktop file;
- `[Wayland] VirtualKeyboardEnabled=true`;
- `[Input] TabletMode=on`;
- the sddm user's `plasmakeyboardrc` has both English and Russian enabled;
- every output in the sddm user's `kwinoutputconfig.json` gets the
  `autoRotation` policy (default `Always`) so login-screen rotation does not
  depend on tablet-mode detection.

The emulated keyboard is **stock** `plasma-keyboard`, not the layout-sync
build from `../virtual-keyboard/`. The login screen therefore gets the
normal on-screen keyboard with its own language selector. The layout-sync
build remains active in the logged-in Plasma session.

Run:

```sh
sudo ./install.sh
```

Optional environment variables:

```sh
sudo SDDM_KEYBOARD_LOCALES=en_US,ru_RU \
     SDDM_AUTO_ROTATION_POLICY=Always \
     ./install.sh
```

The script backs up the affected files as
`kwinrc.digma-backup-<timestamp>`, `kwinoutputconfig.json.digma-backup-<timestamp>`,
and `plasmakeyboardrc.digma-backup-<timestamp>`.

Then log out or reboot. At the login screen:

- the **Virtual Keyboard** button in the greeter footer should focus the
  password field and open the on-screen keyboard;
- the screen should rotate according to the accelerometer.

The system-wide `iio-sensor-proxy` service and the rule from
[`../orientation/`](../orientation/README.md) must already be working;
the greeter uses the same sensor service.

## Requirements

- SDDM's Kubuntu/Breeze Wayland greeter with `kwin_wayland` as
  `CompositorCommand` (the current `/etc/sddm.conf.d/10-wayland.conf`);
- `plasma-keyboard` and `qml6-module-qtquick-virtualkeyboard` installed;
- `iio-sensor-proxy` active.

If the greeter KWin runs as another user, pass it with `SDDM_USER=<name>`.
The default is `sddm`. If the output config file does not exist yet, log in
and out once and rerun the script.

## Troubleshooting

Check the greeter session and logs:

```sh
ps -ef | grep -E 'sddm|plasma-keyboard'
sudo journalctl -b | grep -iE 'sddm-greeter|virtualkeyboard|qml'
```

In the greeter KWin's D-Bus session (run as `sddm`), check the virtual
keyboard service:

```sh
sudo runuser -u sddm -- env \
  XDG_RUNTIME_DIR=/run/user/$(id -u sddm) \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u sddm)/bus \
  busctl --user get-property org.kde.KWin /VirtualKeyboard org.kde.kwin.VirtualKeyboard available
```

It should report `true`.

### Autologin fallback

If a hardware keyboard is not available and the greeter still cannot be used
by touch, a single-user tablet can skip the greeter with SDDM autologin:

```ini
# /etc/sddm.conf.d/90-autologin.conf
[Autologin]
User=<username>
Session=plasma
```

This removes the password prompt at boot and should only be used when that
trade-off is acceptable. It does not fix the lock screen or multi-user login.

## Revert

Restore the most recent `.digma-backup-*` copies in `/var/lib/sddm/.config/`,
or set the KWin input method back to empty and `TabletMode` back to `auto`.
Log out/reboot afterwards.
