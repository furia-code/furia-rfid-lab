# Card reading — v0.3.0

The "Ler cartão" button reads the access bytes of all 16 sectors of an owned MIFARE Classic 1K compatible tag. The limits are in [ADR 002](../../../docs/decisions/002-read-only-card-access.md).

## Setup

1. Install a Proxmark3 client that matches the device firmware, and connect the device.
2. Tell the analyzer where the client is, unless `proxmark3` is already on `PATH`:

```sh
python -m furia_acl.gui --client /path/to/proxmark3
```

`FURIA_PM3_CLIENT` does the same. The port is detected; use `--reader-port` or `FURIA_PM3_PORT` to choose it. On Windows, a client built with MSYS2 also needs the matching `ucrt64/bin` folder on `PATH`. Do not commit local paths.

## How it works

1. `hw ping` and `hf 14a reader --skip` identify the tag. A lost first command is retried once.
2. If the tag reports SAK 08 or 88, `hf mf rdbl` reads each sector trailer with the factory default Key A.
3. Only bytes 6 to 8 of each trailer are kept and decoded.

"Not read" means that the default key was refused or that communication failed; the tool does not tell them apart.

## Validation

Date: 2026-12-29. Windows 11, Iceman client v4.23346-2603, one owned lab tag.

- 7 completed reads returned all 16 sectors, each in about 2.5 seconds; 6 of them were made with the button in Chromium. All sectors had FF0780, the transport configuration.
- A second read requested at the same time was refused, as intended.
- 12 automated tests use synthetic client output: private data is not returned, only the listed commands exist, other card types get no key, plus missing tag, lost first command, locked sector and rejected web requests.

## Limits

- Tested with one tag, not matched to an inventory alias. A locked sector, a missing tag and an unsupported tag were tested only with synthetic output.
- Automatic port detection was tested on Windows only.
- A tag swapped between identification and reading is not detected.
- The tool reports configured permissions; it does not test whether the tag, or a clone, enforces them.
