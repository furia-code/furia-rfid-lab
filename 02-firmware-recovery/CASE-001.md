# Case 001 — Recovering a Proxmark3 Easy from a bootloader/firmware mismatch

**Date:** 28 December 2026
**Scope:** lab-owned Proxmark3 Easy; Windows diagnostic session
**Status:** recovery reported successful; cold start and 13.56 MHz tag reading later observed; 125 kHz tag reading not tested.

## Context

The unit was sold as a 512 KiB model. The initial Iceman client compiled in an MSYS2 UCRT64 environment but could not communicate reliably with the factory firmware. The target was configured as PM3GENERIC, 512 KiB, with PM3EASY LED order and no optional external flash.

## Failure and investigation

1. The initial memory backup failed because the legacy firmware/bootloader did not support the requested commands.
2. A first main-firmware flash attempt was rejected before writing: the old bootloader could not report the physical flash capacity, and the allowed address range was limited.
3. The bootloader was updated; the legacy flasher reported completion but could not verify its write. The device subsequently disappeared from the expected Windows serial port.
4. The local diagnostic assistant inspected Windows USB history and Android USB-host logs. Both recorded the new USB identity after the update, demonstrating that the device had enumerated after the apparent failure. The physical USB hub also had an unrelated existing error.
5. Bootloader-mode access returned on a different serial port. Read-only diagnostics identified the microcontroller and backed up the entire 512 KiB flash. The backup CRC matched the device's CRC; the newly installed bootloader bytes matched the compiled image.
6. Inspection of the old firmware indicated data, rather than suitable executable code, at the new bootloader's application entry address. This explained why normal startup failed.
7. With explicit owner approval, only the main firmware was updated. Its CRC was verified, and the unit restarted and responded to the matching Iceman client.

No JTAG or physical disassembly was required.

## Evidence summary (reported)

| Verification | Observation |
|---|---|
| Chip | AT91SAM7S512 Rev B |
| Internal flash | 512 KiB; upper half not an alias; new image verified |
| Bootloader readback | 6,068 compared bytes, no differences |
| Local backup | 512 KiB; matching CRC |
| Version alignment | Iceman v4.23346-2603 (client, bootloader, firmware) |
| Flash utilization | 83% reported |
| Ping | OK; 742 KB/s reported |
| LF antenna | 24.96 V, OK |
| HF antenna | 22.30 V, OK |

## Lessons

- A missing serial port alone does not prove a device is permanently bricked.
- Separate USB enumeration issues, application compatibility and actual bootloader corruption.
- Confirm physical memory and platform before any firmware changes; a build setting or label is not sufficient.
- Prefer read-only diagnostics and verified backups, stable USB connections and protected bootloader areas.
- The backup was made **after** bootloader replacement: it contains the previous main firmware and the new bootloader, not a complete factory restoration image.
- Never assume that a firmware intended for another hardware revision is safe, or force a write past a validation failure.

## Remaining verification

The physical cold start and 13.56 MHz tag reading were observed after the recovery; see [LAB-001](../05-lab-experiments/README.md). Reading a 125 kHz tag has not been tested, and intermittent timeouts on the first command of a session remain unexplained. This report does not claim independent replication.

## Provenance

Sanitized summary of the owner's installation transcript and the local Claude Code diagnostic report. Raw logs, serial port assignments, local paths, USB serial strings, backup binaries and device identifiers have been deliberately omitted. Upstream reference: [RfidResearchGroup/proxmark3](https://github.com/RfidResearchGroup/proxmark3).
