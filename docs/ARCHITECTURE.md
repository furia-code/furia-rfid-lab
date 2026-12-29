# Architecture and feature map

This is a documentation-first repository, not a device-control application.

| Domain | Input | Output | Status |
|---|---|---|---|
| Hardware | Sanitized local diagnostic report | Hardware overview | Documented |
| Recovery | Installation and recovery transcript | Bilingual case study | Documented |
| Fundamentals | Basic RFID concepts | Learning notes | Initial |
| Inventory | Owned lab tags | Anonymized table | In progress |
| Experiments | Authorized test plan | Sanitized evidence report | In progress |
| Assessments | Written authorization | Methodology and remediation report | Planned |
| ACL Analyzer | Synthetic access bytes | Offline permission report, CLI or loopback-only GUI | v0.2.0 |
| Publication | Reviewed repository files | GitHub branch and PR | Script provided |

The validation script checks a fixed release manifest, rejects unexpected paths and scans text for common sensitive patterns. The publication script copies only the manifest entries into a fresh checkout and opens a PR. Private operational evidence lives outside the repository. No API, database or hardware runtime is provided.
