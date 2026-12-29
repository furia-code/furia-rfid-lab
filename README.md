# FURIA RFID/NFC Lab

**FURIA Labs · New Tecnologix Cyber Security**

A hands-on hardware security research notebook focused on RFID/NFC, embedded systems and authorized security assessments.

[Português](README.pt-BR.md) · [Roadmap](ROADMAP.md) · [Research boundaries](DISCLAIMER.md)

## Start here

[Case study 001 — Recovery of a Proxmark3 Easy](02-firmware-recovery/CASE-001.md)

A Proxmark3 Easy was recovered after a bootloader/firmware mismatch using USB diagnostics, a verified flash backup and CRC-verified firmware installation. No JTAG was required.

| Reported outcome | Result |
|---|---|
| Microcontroller | AT91SAM7S512 Rev B |
| Internal flash | 512 KiB confirmed |
| Iceman version | v4.23346-2603 |
| LF antenna | 24.96 V, OK |
| HF antenna | 22.30 V, OK |
| Firmware verification | CRC verified |
| Cold start | Observed |
| Tag reading, 13.56 MHz | Two lab tags identified; see [LAB-002](05-lab-experiments/LAB-002.md) |
| Tag reading, 125 kHz | Not tested |

The ACL Analyzer comparison is documented separately in [LAB-003](05-lab-experiments/LAB-003.md). Except for LAB-002, whose date was not recorded, these results come from the local diagnostic session on 28 December 2026. They have not been independently reproduced by this repository.

## Lab organization

| Area | Purpose |
|---|---|
| [Hardware](01-hardware/) | Equipment and verified configuration |
| [Recovery](02-firmware-recovery/) | Case studies and lessons learned |
| [Fundamentals](03-rfid-fundamentals/) | RFID/NFC concepts |
| [Tag inventory](04-tag-inventory/) | Anonymized test-tag register |
| [Experiments](05-lab-experiments/) | Read-only lab exercises and evidence templates |
| [Assessments](06-security-audits/) | Authorization and reporting methodology |
| [Automation](07-automation/) | Original helper scope |
| [ACL Analyzer](tools/acl-analyzer/) | MIFARE Classic 1K access-condition decoder, with CLI, local graphical interface and optional read-only card identification, reading and comparison |
| [Reports](08-technical-reports/) | Technical report index |

## Requirements and first session

- Git to work with this repository; Python 3 for the public-content checks.
- For hardware experiments: an owned Proxmark3, data-capable USB cable, compatible Iceman client, and owned lab tags.
- Keep the hardware firmware and its source tree outside this repository.

Read [the lab workflow](05-lab-experiments/README.md) before connecting hardware. No installation or flash is performed by this repository.

Run the repository checks:

```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests
```

For first publication, see [PUBLISH.md](PUBLISH.md). Contributions should use branches and reviewed pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License and scope

Original code in this repository is MIT-licensed. Original documentation is also offered under MIT. The FURIA Labs name and logo are not covered; see [name and logo](TRADEMARKS.md). External tools, firmware and trademarks retain their respective licenses and ownership. This is an independent educational project, not an official Iceman or Proxmark3 project.

Use only owned equipment or systems covered by explicit authorization.
