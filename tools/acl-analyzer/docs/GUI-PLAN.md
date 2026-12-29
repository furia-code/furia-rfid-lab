# GUI v0.2.0 — technical brief

Goal: make synthetic ACL analysis accessible to lab researchers without a CLI.
First value: the initial screen shows FF0780 and 0F078F, with real decoded
results and a visual comparison. No install other than Python 3.9+.

Scope: local browser interface, 24-bit display, redundant-bit checks, nominal
and authentication-adjusted rights, comparative rows, JSON export, responsive
layout. Reuse analyze() and compare() from the existing Python package.
No device access, external services, telemetry, card writes or credentials.

Architecture: static HTML/CSS/JS served by a Python standard-library server
bound to 127.0.0.1 on an ephemeral port. One bounded same-origin JSON endpoint
invokes the existing decoder; no database, files written on the server or
arbitrary path serving. Browser downloads JSON only on user action.
The GUI does not require internet, but uses local HTTP loopback.

Acceptance: initial sample works, invalid input hides permissions and clears
stale reports, comparison uses both inputs only when valid, export contains the
current results, keyboard controls and mobile layout work. Verify unit,
HTTP integration and browser smoke tests. Independent permission-table
validation remains a separate task. Results are in GUI-VALIDATION.md.
