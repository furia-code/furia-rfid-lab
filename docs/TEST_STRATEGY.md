# Test strategy

Run from the repository root:

```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests
```

The ACL Analyzer has its own suite. Run it from `tools/acl-analyzer`:

```sh
python3 -m unittest discover -s tests
node --check furia_acl/web/app.js
```

Automated tests never use a reader or card. Card reading was checked by hand; see [card reading](../tools/acl-analyzer/docs/CARD-READING.md).

The browser check is optional and runs outside CI; see [GUI validation](../tools/acl-analyzer/docs/GUI-VALIDATION.md).

The unit tests exercise allowed content, unexpected binary files, private paths, raw identifiers and token patterns. GitHub Actions runs the same checks on pushes and pull requests. The scanner is only a safeguard, not proof that data is safe: for example, it cannot tell a compact unlabelled identifier from a commit hash. Manually review each file.

Hardware evidence is separately reported in Case 001. Cold-start and HF owned-tag results are recorded in LAB-001, and tag classification and distance observations in LAB-002; LAB-003 compares offline software only; LF tag reading has not been tested. Publication requires authenticated GitHub CLI, a verified target, a public-visibility confirmation and human review of the PR. No live upload is part of automated tests.
