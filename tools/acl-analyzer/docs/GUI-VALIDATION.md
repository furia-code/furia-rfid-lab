# GUI validation — v0.2.0

Date: 2026-12-29. Host: Windows 11. The GUI was added to the merged v0.1.0 engine; `core.py`, the CLI and their 12 tests are unchanged.

## Actual checks

- 23 Python tests passed on Windows with Python 3.10, 3.12, 3.13 and 3.14: 12 existing tests, 8 supplied GUI/HTTP tests and 3 added during integration.
- `tests/browser_smoke.py` passed in headless Chromium, Google Chrome and Microsoft Edge: logo, initial comparison, bit pairs, adjusted view, JSON download, invalid and malformed input, and a 390-pixel-wide layout.
- For inputs covering all 8 conditions, the 288 permission cells shown in both modes matched the engine. All 24 bit pairs were complementary in each of those inputs.
- The page made no request outside 127.0.0.1 during the checks.
- `start-gui.cmd` started the server from a folder whose name has spaces and an accent. The server listened on 127.0.0.1 only and answered an analysis request.
- Desktop, invalid-input and mobile screenshots were reviewed visually.

## Fixed during integration

- On Windows, some rejected requests lost their connection before the error reply (2 of 300 in a probe). The server now reads up to 64 KiB of the body before replying: 2,000 rejected requests of up to 60,000 bytes all received a reply. Much larger requests can still be cut off; the interface never sends them. Later stress runs showed rare stalls with 60,000-byte requests on the Windows test host, about 1 in 2,000. A minimal server without this code stalled in the same way, and small requests like those of the interface did not. The regression test therefore uses 4,096 bytes.
- Idle connections are dropped after 10 seconds.
- On narrow screens, permission pairs no longer wrap and the space between cards is even.

## Limits

- The interface is in Portuguese only. The JSON report and CLI are in English.
- Not tested: Firefox, Safari, Linux or macOS desktops, physical phones and screen readers.
- CI runs the Python tests and a JavaScript syntax check, not the browser check.
- These checks cover software only. No card or reader was used.

## Commands

From `tools/acl-analyzer`:

```sh
python -m unittest discover -s tests -v
node --check furia_acl/web/app.js
```

Optional browser check, after installing Playwright and a browser, in PowerShell:

```powershell
$env:PYTHONPATH = "."
python tests/browser_smoke.py
```

On Linux or macOS: `PYTHONPATH=. python tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an installed Chromium-based browser. Playwright is not needed to use the application.
