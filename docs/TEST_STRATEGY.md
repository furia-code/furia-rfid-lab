# Test strategy

Run from the repository root:

```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests
```

The unit tests exercise allowed content, unexpected binary files, private paths, raw identifiers and token patterns. GitHub Actions runs the same checks on pushes and pull requests. The scanner is only a safeguard, not proof that data is safe; manually review each file.

Hardware evidence is separately reported in Case 001. The cold-start and owned-tag tests are pending. Publication requires authenticated GitHub CLI, a verified target, a public-visibility confirmation and human review of the PR. No live upload is part of automated tests.
