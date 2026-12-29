# Lab experiments / Experimentos

| Experiment | Status |
|---|---|
| LAB-001 — Baseline validation (below) | Completed with limitations |
| LAB-002 — MIFARE Classic identification and RF range ([EN](LAB-002.md) · [PT-BR](LAB-002.pt-BR.md)) | Completed with limitations |
| LAB-003 — Offline access-condition decoding ([EN](LAB-003.md) · [PT-BR](LAB-003.pt-BR.md)) | Completed with limitations; software only |

## LAB-001 — Baseline validation (completed with limitations)

- Confirm ownership and scope: only this device and supplied lab tags.
- Disconnect and reconnect the device normally; record whether it enumerates and responds.
- Run hardware version, status and antenna tuning with no tags nearby using the compatible client.
- Classify one owned tag at a time by frequency and reported technology. Do not write to tags or collect credential secrets.
- Record sanitized observations, limitations, and pass/fail for each step.

### Observations — 28 December 2026

| Step | Observation | Result |
|---|---|---|
| Cold start | Power removed, LEDs confirmed off by the operator, reconnected without the button; enumerated and answered | Pass |
| Antennas, no tag | LF 25.16 V at 125 kHz; HF 22.29 V at 13.56 MHz | Pass |
| HF read, card | 7 of 7 consistent reads; HF voltage fell to 17.81 V | Pass |
| HF read, key fob | 11 of 11 consistent reads; HF voltage fell to 20.28 V | Pass |
| Open-session communication | 100 of 100 pings answered | Pass |
| First command of a session | Intermittent timeouts: 3 of 17, 2 of 9 and 1 of 9 sessions | Open issue |
| LF tag read | No known 125 kHz tag available | Not tested |

Only identification commands were used; nothing was written to tags and no keys were attempted.

**Open issue:** the first command after opening a session sometimes receives no response. The USB connection stays up and a retry succeeds. The cause is unknown, and a 2-second pause between sessions did not eliminate it.

**Lesson:** the first attempts found nothing because the tag was outside the antenna area. Antenna voltage identical to the no-tag baseline was the clue.

A software restart is not a physical cold-start test.

## Evidence template

- Experiment ID / date:
- Authorization and scope:
- Environment (generic):
- Expected result:
- Actual observation:
- Pass / fail / not tested:
- Limitations and next step:

Use only anonymized findings in the public report.
