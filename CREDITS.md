# Credits

- **KDE Plasma Keyboard 6.6.6** — the virtual-keyboard layout sync patch is
  based on KDE's Plasma Keyboard source, distributed under its upstream
  licenses. Upstream copyright and license notices are preserved in the patch
  and in the patched files. Source:
  <https://invent.kde.org/plasma/plasma-keyboard>.
- **onitake/gsl-firmware** — documentation of the Windows Silead driver's
  firmware page format and its `scanwindrv` tool. The Python extractor in
  `touchscreen/firmware/extract_firmware.py` is an independent implementation.
  Source: <https://github.com/onitake/gsl-firmware>.
- **Digma** — the official EVE 1470D / ES1278EW Windows driver package, from
  which the official touchscreen firmware can be extracted. The firmware is
  not redistributed here.
- **KDE bug 403806** — discussion of touchscreen right-click behavior in KWin:
  <https://bugs.kde.org/show_bug.cgi?id=403806>.
- **Linux input stack** — `silead_ts`, `mxc4005`, `libinput`, `iio-sensor-proxy`,
  `python-evdev`, KScreen and the KDE Frameworks projects used by the scripts.
