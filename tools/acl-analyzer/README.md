# FURIA ACL Analyzer v0.4.0

Dependency-free Python CLI and local graphical interface for inspecting MIFARE Classic 1K access conditions, typed in or read from an owned tag. Original FURIA Labs code, MIT licensed. [Português](README.pt-BR.md).

## Quick start

Requires Python 3.9+ (tested with the version recorded in docs/VALIDATION.md). From this directory:

```sh
python -m furia_acl FF0780
python -m furia_acl FF0780 0F078F
python -m furia_acl FE0780
python -m furia_acl 0F078F --format json --output report.json
python -m unittest discover -s tests -v
```

On Windows use `py -3` instead of `python` if necessary. Separate bytes can be passed in a single quoted argument, e.g. `"FF 07 80"`. Output files are never overwritten. Exit status 0 indicates valid redundancy; 2 indicates invalid input, redundancy or CLI error. Validity does not certify the security of a sector.

## Graphical interface

```sh
python -m furia_acl.gui
```

On Windows you can also double-click `start-gui.cmd`. The browser opens on `127.0.0.1` with a synthetic comparison loaded; if it does not, copy the address printed in the terminal, or use `--no-browser` to skip opening it. Press Ctrl+C in the terminal to stop.

- Analyze one or two values, or load one of the synthetic examples.
- Select a bit to highlight its complement.
- Switch between nominal and authentication-adjusted rights.
- Export the current result as JSON; it is saved only by your browser.

The interface is in Portuguese. It uses HTTP on this computer only and makes no external request; the GitHub link opens only if clicked. See the [GUI plan](docs/GUI-PLAN.md) and [GUI validation](docs/GUI-VALIDATION.md).

### Read a card

With a Proxmark3 connected and its client installed, click **Ler cartão**. The tool shows the UID (masked), ATQA, SAK, detected technology, time and reading ID. On MIFARE Classic 1K it also reads the access conditions of all 16 sectors; select one to inspect it.

```sh
python -m furia_acl.gui --client /path/to/proxmark3
```

- **History:** up to 20 readings, in memory only. Select two to compare their sectors.
- **UID changes** are reported, but a UID can be copied: a match does not prove that a card is the same or authentic.
- **Physical and synthetic data** are labelled and kept apart.
- **Exported card reports are anonymized:** no UID, reading ID, date or time.
- **A failed reading** removes the previous result from the screen.

Reading only: it tries just the factory default key, never writes, and never shows or saves keys or block data. See [card reading](docs/CARD-READING.md) for setup and limits.

## What the report means

The report includes the 24 bits, complement checks, the four relative block conditions C1/C2/C3, permission roles and optional comparison. A/B represents authentication roles, not key material. AB means either role; a dash means denied. Nominal rights are derived from the specification; adjusted rights remove B when Key B is readable in the trailer. Invalid complement bits suppress all permission conclusions. The absolute manufacturer block 0 is subject to additional read-only rules; this tool does not receive a sector address. Value operations require the appropriate block format.

## Lab evidence

| Synthetic input | Observed on PM3 ACL decoder | Analyzer |
|---|---|---|
| FF0780 | Transport configuration | Valid; 000/000/000/001 |
| FE0780 | Invalid conditions warning | Invalid; no rights inferred |
| 0F078F | Data blocks read-only by A or B | Valid; 010/010/010/011 |

Only offline decoding was compared with PM3 client output; no card was modified or physically tested in this experiment. PM3 displayed nominal rights even for the invalid input, whereas this tool suppresses them. See [validation](docs/VALIDATION.md) and [LAB-003](../../05-lab-experiments/LAB-003.md).

## Scope and ethics

Authorized research, education and defensive review only. Card access is optional, read-only and limited to the factory default key. No external network access, key recovery, cloning, tag writing, firmware dumps or live credential handling. Use synthetic access bytes; do not publish private lab evidence or real credential material. Not a certification tool: clone behavior, card state and sector-specific restrictions are outside scope.

Reference: NXP, [MIFARE Classic EV1 1K, MF1S50yyX/V1](https://www.nxp.com/docs/en/data-sheet/MF1S50YYX_V1.pdf), section 8.7, access-bit layout and tables 7–8.

License: [MIT](LICENSE), for original project code only. The FURIA Labs name and logo are [not covered](../../TRADEMARKS.md). No affiliation with NXP or Proxmark3.
