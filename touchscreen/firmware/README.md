# Official Silead firmware

The `silead_ts` driver loads `/lib/firmware/silead/mssl1680.fw`. The firmware
that produced correct touch coordinates on this tablet comes from the Windows
driver package published by Digma for the EVE 1470D / ES1278EW.

## Expected image

| Item | Value |
|---|---|
| File | `mssl1680.fw` |
| Size | 39,336 bytes |
| SHA-256 | `14253f20cea2e055949755b5b8121b27d58a713d16ac571e04b52afe817f515e` |

Do **not** use the 43,032-byte image from the commonly linked
`edward-p/mssl1680-firmware` repository. On this tablet it produced badly
mapped coordinates and unstable/ghost multi-touch. The file is not
interchangeable.

The vendor firmware is proprietary. It is not included in this repository.

## Where it comes from

Digma driver package (about 391 MB):

```text
http://www.ddixlab.com/public/digma/tabletpc/eve/eve_1470_es1278ew/eve_1470d_es1278ew_drivers_bc_20072022.zip
```

The package contains `SileadTouch.sys` (116,968 bytes in the copy tested here,
SHA-256 `bb998311400a52f456394b68528e73273aead1ff171e72a8f6a608146e36f887`).

Download and extract the driver archive (the URL may be slow or may disappear;
keep a copy of the archive if you need to reinstall later):

```sh
mkdir -p ~/digma-driver
cd ~/digma-driver
curl -fL -o eve_1470d_drivers.zip \
  'http://www.ddixlab.com/public/digma/tabletpc/eve/eve_1470_es1278ew/eve_1470d_es1278ew_drivers_bc_20072022.zip'
unzip -j eve_1470d_drivers.zip '*SileadTouch.sys'
```

If the archive contains more than one `SileadTouch.sys`, run
`extract_firmware.py` on each copy; the installer only accepts the copy that
contains the official firmware hash above.

## Install

```sh
sudo ./install.sh /path/to/SileadTouch.sys
```

`install.sh`:

1. checks whether the supplied file is already the official firmware;
2. otherwise extracts every candidate with `extract_firmware.py` and selects
   the image with the official SHA-256;
3. backs up an existing `/lib/firmware/silead/mssl1680.fw`;
4. installs the new image and prints its hash.

Use the existing extracted firmware if you already have it:

```sh
sudo ./install.sh /path/to/firmware_00.fw
```

Reboot afterwards. If the driver is in initramfs on your system, run
`sudo update-initramfs -u -k all` before rebooting.

After reboot, also install the calibration from
[`../README.md`](../README.md).

## Extractor

`extract_firmware.py` reads the page format used inside `SileadTouch.sys`.
The same page layout is documented by the
[onitake/gsl-firmware](https://github.com/onitake/gsl-firmware) `scanwindrv`
tool. The Python implementation here is independent. It is only a tool for
working with the vendor driver; the firmware remains the vendor's property.
