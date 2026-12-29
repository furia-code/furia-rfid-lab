# Architecture and feature map

This is a documentation-first repository, not a device-control application. The one exception is limited, read-only card access in the ACL Analyzer; see [ADR 002](decisions/002-read-only-card-access.md) and [ADR 003](decisions/003-session-identifiers.md).

| Domain | Input | Output | Status |
|---|---|---|---|
| Hardware | Sanitized local diagnostic report | Hardware overview | Documented |
| Recovery | Installation and recovery transcript | Bilingual case study | Documented |
| Fundamentals | Basic RFID concepts | Learning notes | Initial |
| Inventory | Owned lab tags | Anonymized table | In progress |
| Experiments | Authorized test plan | Sanitized evidence report | In progress |
| Assessments | Written authorization | Methodology and remediation report | Planned |
| ACL Analyzer | Typed access bytes, or read from an owned tag through an external client | Permission report, CLI or loopback-only GUI, temporary history and anonymized export | v0.4.0 |
| Publication | Reviewed repository files | GitHub branch and PR | Script provided |

The validation script checks a fixed release manifest, rejects unexpected paths and scans text for common sensitive patterns. The publication script copies only the manifest entries into a fresh checkout and opens a PR. Private operational evidence lives outside the repository. No public API, database, Proxmark3 client or firmware is provided.
