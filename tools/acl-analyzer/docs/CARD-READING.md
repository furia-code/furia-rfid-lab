# Card reading — v0.4.0

The "Ler cartão" button identifies an owned ISO 14443-A tag and, if it is MIFARE Classic 1K compatible, reads the access bytes of its 16 sectors. The limits are in [ADR 002](../../../docs/decisions/002-read-only-card-access.md) and [ADR 003](../../../docs/decisions/003-session-identifiers.md).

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
3. The tag is identified again. If it was removed or its UID, ATQA or SAK changed, the result is discarded.
4. Only the UID, ATQA, SAK and bytes 6 to 8 of each trailer are kept, in memory.

Other tags are identified only; no key is tried on them.

## Identification

- **Technology** is inferred from SAK alone. Different chips, clones and emulators can report the same value.
- **UID** is masked. "Mostrar" reveals it for the current reading only.
- **UID change** compares with the previous successful reading. "UID nº" numbers the distinct UIDs of the session. Neither identifies a card with certainty.
- **Random UIDs:** 4-byte UIDs starting with 08 are treated as possibly random, so comparisons are inconclusive.
- **Reading ID** is a random session prefix and a counter. It is not derived from the card.

## Exported reports

Card reports contain the UID length, ATQA, SAK, inferred technology and decoded access bytes, plus sector differences and whether the UIDs matched when two readings are compared. An unusual access configuration may still help to recognize a deployment, so review a report before sharing it.

"Not read" means that the default key was refused or that communication failed; the tool does not tell them apart.

## Validation

Windows 11, Iceman client v4.23346-2603, one owned lab tag.

v0.4.0, 2026-12-29:

- 4 of 4 reads with the button in Chromium returned identification and all 16 sectors. Each took about 2.5 seconds, except one that took 5.
- The UID was reported as unchanged after the first reading and was absent from the page and from the exported comparison.
- Masking, history, UID changes, swapped or removed tags, comparison of different cards, failure handling and export are covered by automated tests with synthetic output.

v0.3.0, 2026-12-29:

- 7 completed reads returned all 16 sectors, each in about 2.5 seconds; 6 of them were made with the button in Chromium. All sectors had FF0780, the transport configuration.
- A second read requested at the same time was refused, as intended.

## Limits

- Tested with one tag, not matched to an inventory alias. A second card, a locked sector, a missing, removed or swapped tag and other technologies were tested only with synthetic output.
- Automatic port detection was tested on Windows only.
- A tag swapped for one with the same UID, ATQA and SAK is not detected. A swap between random-UID tags is detected only if ATQA or SAK differ.
- The tool reports configured permissions; it does not test whether the tag, or a clone, enforces them.
