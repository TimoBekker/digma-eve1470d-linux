# Orientation and auto-rotation

The EVE 1470D has an MXC6655 accelerometer exposed through the `mxc4005` IIO
driver. On this system, `iio-sensor-proxy`'s default buffered IIO path did not
provide `AccelerometerOrientation`, so this repository uses its polling
accelerometer path via a udev rule.

## Install the sensor rule

```sh
sudo apt install iio-sensor-proxy
sudo ./install.sh
```

The script installs
[`udev/81-iio-mxc4005-poll.rules`](udev/81-iio-mxc4005-poll.rules), reloads
udev and restarts `iio-sensor-proxy` when possible. A reboot or replug of the
sensor also works.

Check the service:

```sh
systemctl status iio-sensor-proxy
monitor-sensor --accel
```

The device appears as `mxc4005`; the rule sets
`IIO_SENSOR_PROXY_TYPE=iio-poll-accel` for it.

## KWin auto-rotation

KWin stores a per-output auto-rotation policy. On this tablet it is set to
`InTabletMode`; the output is `DSI-1` in `kwinoutputconfig.json`. KWin enables
tablet mode from touch/keyboard presence. Because the detachable keyboard was
often attached, tablet mode was forced on:

```sh
kwriteconfig6 --file kwinrc --group Input --key TabletMode on
```

`TabletMode` can also be `auto` or `off`. Forcing it on also enables the
touch-oriented Plasma UI, so change this if you prefer the desktop UI while
the keyboard is attached.

The actual auto-rotation policy can be configured in System Settings or with
the included small helper. The helper speaks to KScreen and sets the policy on
all connected outputs.

### Build and run the helper

Install development files:

```sh
sudo apt install build-essential pkg-config qt6-base-dev libkscreen-dev
```

Build and run it from your graphical desktop session:

```sh
g++ -std=c++20 -fPIC tools/setautorotate.cpp -o setautorotate \
    $(pkg-config --cflags --libs Qt6Gui KF6Screen)
./setautorotate tablet
```

`tablet` means `InTabletMode`. Use `always` to force rotation regardless of
tablet mode, and `never` to disable it. The program needs the normal
`XDG_RUNTIME_DIR`, `DBUS_SESSION_BUS_ADDRESS` and `WAYLAND_DISPLAY` of your
desktop session (the values a terminal started from the desktop already has).

### GUI alternative

In System Settings, enable automatic rotation for the built-in display and
select the tablet-mode policy. The helper is only a reproducible command-line
way to set the same KScreen setting.

## Verification

Rotate the tablet and check that KWin rotates the output. The helper prints
the old and new policy. If orientation does not change, check:

- `iio-sensor-proxy` is installed and running;
- the `mxc4005` rule is present under `/etc/udev/rules.d/`;
- `monitor-sensor --accel` reports an orientation;
- KWin's auto-rotation policy for `DSI-1` is `InTabletMode` (or `Always`) and
  tablet mode is actually active.

## Removal

```sh
sudo rm /etc/udev/rules.d/81-iio-mxc4005-poll.rules
sudo udevadm control --reload
sudo systemctl restart iio-sensor-proxy
./setautorotate never
```
