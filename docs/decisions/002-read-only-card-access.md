# ADR 002 — Card access is read-only and limited

Status: proposed with ACL Analyzer v0.3.0; accepted when the owner merges it.

The analyzer may read access bytes from an owned MIFARE Classic 1K tag through a separately installed Proxmark3 client. Until now it handled typed values only.

Limits:

- Only identification and block-read commands, from a fixed list in the source. No writing, cloning, simulation, key recovery or firmware command.
- One key: the public factory default, as Key A. Sectors that refuse it are shown as not read.
- No key is tried on a tag that does not identify itself as Classic 1K compatible.
- The identifier (until [ADR 003](003-session-identifiers.md)), keys and block data are discarded in memory. Only access bytes reach the browser, and nothing is saved unless the user exports it.
- A read starts only when the user clicks the button. The web request cannot choose commands, keys, client or port.

Adding any other command or key requires a new decision. The Proxmark3 client keeps its own license and is not distributed here.
