# ADR 003 — Identifiers stay in a temporary session

Status: proposed with ACL Analyzer v0.4.0; accepted when the owner merges it. Extends [ADR 002](002-read-only-card-access.md) and replaces its rule that identifiers are discarded at once. All its other limits remain.

The analyzer identifies tags and compares readings, so it needs to know whether a UID changed.

- The raw UID stays in the memory of the local process. It is masked by default and shown only on request, for the current reading. Nothing is written to disk or logged.
- History holds at most 20 readings and is lost when the tool closes or the user clears it.
- A UID match is never presented as proof of the same or an authentic card, because UIDs can be copied. Possible random UIDs make the comparison inconclusive.
- Technology is inferred from SAK and presented as a hint.
- Physical readings and typed values are labelled and kept apart. Typed values never enter the history.
- Physical reports are anonymized on the local server from an explicit list of fields: no UID, reading ID, date or time.
- A failed reading, or a tag removed or swapped during reading, removes the current result.

No new command or key was added. The existing identification command runs again after the sectors to detect a swapped tag.
