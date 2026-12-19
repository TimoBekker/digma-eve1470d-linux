#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EVE 1470D Linux contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract Silead firmware images from a Windows SileadTouch.sys driver.

The Windows driver stores firmware as pages. Each page starts with a
32-bit command (0xf0) and a page number, followed by 128 32-bit
index/data pairs; a page is 33 * 8 = 264 bytes. The same page format is
documented by the scanwindrv tool in the onitake/gsl-firmware project:
https://github.com/onitake/gsl-firmware

This script is an independent Python implementation of that extraction
logic. It is intended for the firmware shipped with the official Digma
EVE 1470D Windows driver package.

The vendor firmware is proprietary and is not distributed here.
"""

import argparse
import hashlib
import struct
import sys
from pathlib import Path

OFFICIAL_DIGMA_FIRMWARE_SHA256 = (
    "14253f20cea2e055949755b5b8121b27d58a713d16ac571e04b52afe817f515e"
)
PAGE_SIZE = 33 * 8


def extract_candidates(driver: bytes) -> list[bytes]:
    """Return every firmware candidate found in the Windows driver image."""
    candidates: list[bytes] = []
    offset = 0
    n = len(driver)

    while offset + 8 <= n:
        cmd, page = struct.unpack_from("<II", driver, offset)
        if cmd != 0x000000F0 or (page & 0xFFFFFF00) != 0:
            offset += 1
            continue

        firmware = bytearray()
        size = 0
        while offset + size + 129 * 8 <= n:
            cmd, page = struct.unpack_from("<II", driver, offset + size)
            if cmd != 0x000000F0 or (page & 0xFFFFFF00) != 0:
                break

            valid = True
            for index in range(0, 128, 4):
                idx, _ = struct.unpack_from(
                    "<II", driver, offset + size + 8 + index * 2
                )
                if idx != index:
                    valid = False
                    break
            if not valid:
                break

            firmware.extend(
                driver[offset + size : offset + size + PAGE_SIZE]
            )
            size += PAGE_SIZE

        if len(firmware) > 8:
            candidates.append(bytes(firmware))

        # Skip over a complete candidate, like scanwindrv does. If the
        # candidate was only a false start, continue with the next byte.
        offset += size if size else 1

    return candidates


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract Silead firmware from SileadTouch.sys"
    )
    parser.add_argument("input", type=Path, help="path to SileadTouch.sys")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("extracted-firmware"),
        help="directory for firmware_NN.fw files (default: extracted-firmware)",
    )
    parser.add_argument(
        "--expect-sha256",
        help="print only the candidate with this SHA-256 (for scripts)",
    )
    args = parser.parse_args()

    try:
        driver = args.input.read_bytes()
    except OSError as exc:
        print(f"cannot read {args.input}: {exc}", file=sys.stderr)
        return 1

    candidates = extract_candidates(driver)
    if not candidates:
        print("no Silead firmware candidates found", file=sys.stderr)
        return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    matches: list[Path] = []

    for index, firmware in enumerate(candidates):
        target = args.out_dir / f"firmware_{index:02d}.fw"
        target.write_bytes(firmware)
        digest = hashlib.sha256(firmware).hexdigest()
        info = f"{target}: {len(firmware)} bytes, sha256={digest}"
        print(info, file=sys.stderr if args.expect_sha256 else sys.stdout)
        if args.expect_sha256 and digest.lower() == args.expect_sha256.lower():
            matches.append(target)

    if args.expect_sha256:
        if not matches:
            print(
                "no extracted firmware matches the expected SHA-256 "
                f"{args.expect_sha256}",
                file=sys.stderr,
            )
            return 1
        # Only the path goes to stdout, so callers can capture it.
        print(matches[0])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
