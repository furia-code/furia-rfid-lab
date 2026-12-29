# Validation — v0.1.0

Date: 2026-12-29. Runtimes: Python 3.12.16 (original package) and Python 3.14.4 (integration into this repository).

## Actual checks

- 12 automated unit/integration tests passed: the 10 original ones and 2 added during integration.
- All 4,096 independent combinations of the four 3-bit conditions were encoded by a test helper and decoded back.
- 48 single-bit corruptions (24 per each of two valid synthetic reference inputs) were rejected.
- CLI JSON comparison, invalid exit status and report non-overwrite were checked.
- Nominal permissions for all 8 data-block and all 8 trailer conditions were compared with the offline ACL decoder of the Iceman client, v4.23346-2603. They agree except for the case below.

Run from `tools/acl-analyzer`: `python -m unittest discover -s tests -v`.

## Difference from the Proxmark3 client

For trailer condition `000`, the client prints "read A by A". This tool reports that Key A is never readable and can be written with Key A. The NXP data sheet MF1 IC S50, Rev. 5.2, table 3, agrees with this tool.

## Fixed during integration

The text report used a non-ASCII dash and stopped with an encoding error when output used cp850 or ASCII. The report is now plain ASCII, with a regression test.

## Limits

These checks validate software behavior, not RF communication, tag implementation or a physical access-control system. Exhaustive decoding of valid inputs is not exhaustive testing of every hardware permission scenario. Redundancy detects single-bit corruption, but it is not cryptographic integrity. The reference permission tables are manually implemented from the NXP specification.

## Next milestones

- Independent review of permission tables and additional regression cases.
- Optional offline visualization and report localization after review.
