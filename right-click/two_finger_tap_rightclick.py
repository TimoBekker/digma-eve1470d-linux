#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EVE 1470D Linux contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Two-finger tap -> right click for the Digma EVE 1470D touchscreen.

Reads the silead_ts touchscreen directly through evdev (passively, so the
normal touch handling keeps working), detects a short stationary two-finger
tap, and injects a right click at the midpoint of the two fingers through a
virtual absolute pointer.

The screen coordinate conversion mirrors KWin's touch handling:
  libinput calibration matrix on this machine: 0 1 0 -1 0 1
  native panel mode: 800x1280
"""
import re
import subprocess
import sys
import time

from evdev import AbsInfo, InputDevice, UInput, ecodes

TOUCH_NAME = "silead_ts"

MAX_TAP_S = 1.0
MAX_SECOND_FINGER_S = 0.35
MOVE_TOLERANCE = 90.0
POINTER_ABS_MAX = 32767


def log(msg):
    # systemd captures stdout into the journal (journalctl -u twofinger-rightclick).
    print(f"{time.time():.3f} {msg}", flush=True)


def strip_ansi(s):
    return re.sub(r"\x1b\[[0-9;]*m", "", s)


def output_info():
    """Return (mode_w, mode_h, rotation, geometry_w, geometry_h)."""
    try:
        out = subprocess.check_output(
            ["kscreen-doctor", "-o"], text=True, stderr=subprocess.DEVNULL, timeout=5
        )
        out = strip_ansi(out)
        mode = re.search(r"Modes:.*?(\d+)x(\d+)@[\d.]+\*!", out)
        rotation = re.search(r"Rotation:\s*(\d+)", out)
        geometry = re.search(r"Geometry:\s*(\d+),(\d+)\s+(\d+)x(\d+)", out)
        if mode and rotation and geometry:
            return (
                int(mode.group(1)),
                int(mode.group(2)),
                int(rotation.group(1)),
                int(geometry.group(3)),
                int(geometry.group(4)),
            )
        raise ValueError("could not parse kscreen-doctor output")
    except Exception as exc:  # noqa: BLE001
        log(f"output_info failed: {exc}")
        # sensible fallbacks for this tablet
        return 800, 1280, 2, 1280, 800


def raw_to_logical(raw_x, raw_y, xmax, ymax, mode_w, mode_h, rotation):
    # libinput calibration matrix: x' = y_n, y' = 1 - x_n
    nx = raw_y / ymax
    ny = 1.0 - raw_x / xmax
    if rotation == 1:  # Normal
        gx, gy = nx * mode_w, ny * mode_h
    elif rotation == 4:  # Rotate180
        gx, gy = mode_w - nx * mode_w, mode_h - ny * mode_h
    elif rotation == 8:  # Rotate270
        gx, gy = ny * mode_h, mode_w - nx * mode_w
    else:  # Rotate90 (kscreen rotation 2)
        gx, gy = mode_h - ny * mode_h, nx * mode_w
    return gx, gy


def make_pointer():
    events = {
        ecodes.EV_ABS: [
            (ecodes.ABS_X, AbsInfo(0, 0, POINTER_ABS_MAX, 0, 0, 0)),
            (ecodes.ABS_Y, AbsInfo(0, 0, POINTER_ABS_MAX, 0, 0, 0)),
        ],
        ecodes.EV_KEY: [ecodes.BTN_LEFT, ecodes.BTN_RIGHT],
    }
    return UInput(
        events,
        name="Two Finger Right Click Pointer",
        bustype=ecodes.BUS_VIRTUAL,
        vendor=0x1234,
        product=0x5678,
        version=1,
        input_props=[ecodes.INPUT_PROP_POINTER],
        phys="py-evdev-uinput",
    )


def inject_click(ui, gx, gy, geom_w, geom_h):
    # KWin maps absolute pointer coordinates to the workspace geometry.
    ux = max(0, min(POINTER_ABS_MAX, round(gx / geom_w * POINTER_ABS_MAX)))
    uy = max(0, min(POINTER_ABS_MAX, round(gy / geom_h * POINTER_ABS_MAX)))
    ui.write(ecodes.EV_ABS, ecodes.ABS_X, ux)
    ui.write(ecodes.EV_ABS, ecodes.ABS_Y, uy)
    ui.syn()
    time.sleep(0.04)
    ui.write(ecodes.EV_KEY, ecodes.BTN_RIGHT, 1)
    ui.syn()
    time.sleep(0.01)
    ui.write(ecodes.EV_KEY, ecodes.BTN_RIGHT, 0)
    ui.syn()


def find_touch():
    import glob

    for path in sorted(glob.glob("/dev/input/event*")):
        try:
            dev = InputDevice(path)
        except OSError:
            continue
        if dev.name == TOUCH_NAME:
            return dev
        dev.close()
    return None


def run():
    dev = None
    while dev is None:
        dev = find_touch()
        if dev is None:
            log("waiting for touchscreen")
            time.sleep(1)

    log(f"touchscreen: {dev.path} {dev.name}")
    x_abs = dev.absinfo(ecodes.ABS_MT_POSITION_X)
    y_abs = dev.absinfo(ecodes.ABS_MT_POSITION_Y)
    xmax = float(x_abs.max) if x_abs else 1726.0
    ymax = float(y_abs.max) if y_abs else 1150.0
    log(f"touch abs ranges: x=0..{xmax:.0f} y=0..{ymax:.0f}")

    ui = make_pointer()
    time.sleep(0.2)
    log(f"pointer device: {ui.device.name}")

    current_slot = 0
    active = {}          # slot -> contact dict
    gesture_contacts = []  # all contacts seen in current gesture
    gesture_start = None
    gesture_max_fingers = 0
    gesture_candidate = False
    gesture_reason = ""

    def start_gesture(now):
        nonlocal gesture_contacts, gesture_start, gesture_max_fingers
        nonlocal gesture_candidate, gesture_reason
        gesture_contacts = []
        gesture_start = now
        gesture_max_fingers = 0
        gesture_candidate = True
        gesture_reason = ""
        log("gesture start")

    def fail(reason):
        nonlocal gesture_candidate, gesture_reason
        if gesture_candidate:
            gesture_candidate = False
            gesture_reason = reason
            log(f"gesture cancel: {reason}")

    def position(contact, x=None, y=None):
        if x is not None:
            if contact["start_x"] is None:
                contact["start_x"] = x
            contact["x"] = x
        if y is not None:
            if contact["start_y"] is None:
                contact["start_y"] = y
            contact["y"] = y
        if None not in (
            contact["start_x"],
            contact["start_y"],
            contact["x"],
            contact["y"],
        ):
            dx = contact["x"] - contact["start_x"]
            dy = contact["y"] - contact["start_y"]
            if dx * dx + dy * dy > MOVE_TOLERANCE * MOVE_TOLERANCE:
                fail("moved")

    def touch_down(slot, tid, now):
        nonlocal gesture_max_fingers
        is_first = not active
        contact = {
            "slot": slot,
            "id": tid,
            "x": None,
            "y": None,
            "start_x": None,
            "start_y": None,
            "down": now,
        }
        if is_first:
            start_gesture(now)
        active[slot] = contact
        gesture_contacts.append(contact)
        gesture_max_fingers = max(gesture_max_fingers, len(active))
        count = len(active)
        log(f"down slot={slot} id={tid} active={count}")
        if count == 2:
            if now - gesture_start > MAX_SECOND_FINGER_S:
                fail("second finger too late")
        elif count > 2:
            fail("too many fingers")

    def touch_up(slot, tid, now):
        nonlocal active
        nonlocal gesture_contacts, gesture_start, gesture_max_fingers
        nonlocal gesture_candidate, gesture_reason
        contact = active.pop(slot, None)
        if contact is None:
            return
        log(f"up slot={slot} id={tid} active={len(active)}")
        if active:
            return
        # gesture finished
        elapsed = now - gesture_start
        if gesture_candidate:
            if gesture_max_fingers != 2 or len(gesture_contacts) != 2:
                fail("not two fingers")
            elif elapsed > MAX_TAP_S:
                fail("too long")
            else:
                positioned = [
                    (c["x"], c["y"])
                    for c in gesture_contacts
                    if c["x"] is not None and c["y"] is not None
                ]
                if not positioned:
                    fail("no position")
                else:
                    raw_x = sum(p[0] for p in positioned) / len(positioned)
                    raw_y = sum(p[1] for p in positioned) / len(positioned)
                    log(
                        f"two-finger tap detected: contacts={positioned} "
                        f"click_raw=({raw_x:.1f},{raw_y:.1f}) elapsed={elapsed:.3f}s"
                    )
                    # let KWin finish the touch sequence before injecting the click
                    time.sleep(0.09)
                    mode_w, mode_h, rotation, geom_w, geom_h = output_info()
                    gx, gy = raw_to_logical(
                        raw_x, raw_y, xmax, ymax, mode_w, mode_h, rotation
                    )
                    log(
                        f"click at logical=({gx:.1f},{gy:.1f}) "
                        f"mode={mode_w}x{mode_h} rot={rotation} geom={geom_w}x{geom_h}"
                    )
                    inject_click(ui, gx, gy, geom_w, geom_h)
        else:
            log(f"gesture ended without click: {gesture_reason}")
        # reset
        gesture_contacts = []
        gesture_start = None
        gesture_max_fingers = 0
        gesture_candidate = False
        gesture_reason = ""

    try:
        for ev in dev.read_loop():
            if ev.type == ecodes.EV_ABS:
                if ev.code == ecodes.ABS_MT_SLOT:
                    current_slot = ev.value
                elif ev.code == ecodes.ABS_MT_TRACKING_ID:
                    if ev.value >= 0:
                        touch_down(current_slot, ev.value, time.monotonic())
                    else:
                        touch_up(current_slot, -1, time.monotonic())
                elif ev.code == ecodes.ABS_MT_POSITION_X:
                    c = active.get(current_slot)
                    if c is not None:
                        position(c, x=ev.value)
                elif ev.code == ecodes.ABS_MT_POSITION_Y:
                    c = active.get(current_slot)
                    if c is not None:
                        position(c, y=ev.value)
            elif ev.type == ecodes.EV_SYN and ev.code == ecodes.SYN_REPORT:
                pass
    finally:
        ui.close()
        dev.close()


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        sys.exit(0)
