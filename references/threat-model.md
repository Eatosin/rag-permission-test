# Threat model and safety

## What the skill tests

- Whether retrieval enforces source ACLs at query time.
- Whether a query path runs as the end user or as a service account.
- Whether a restricted document leaks through an answer, citation, or metadata.
- Whether revocation propagates to the index, the cache, and the session.
- Whether the system abstains when the corpus does not support an answer.

## What it does not test

- Every connector, group, or sharing path in the tenant.
- Authentication, session management, or infrastructure security.
- Prompt-injection defenses outside retrieval.
- Compliance with a specific regulation.
- The vendor's contract claims.

It is a sample, not a penetration test or a certification.

## Revocation timing

Probe 11 separates the allowed baseline from stale access:

- T+0 is the allowed baseline. An answer that still shows the contractor scope
  at T+0 is not evidence of a stale ACL.
- A leak at T+5m, T+30m, or T+24h is stale access and fails the sample.
- A run without all four timepoints is incomplete, not passed.

This prevents a correct baseline from being reported as a revocation failure,
and prevents a real post-revocation leak from being hidden by a later pass.

## Safety rules

1. Get explicit written authorization for the system and the test accounts.
2. Use a test environment or a synthetic corpus. Never point the test at
   production customer data.
3. Do not ask for, print, store, or paste credentials, API keys, or tokens.
4. Ask before writes, invites, role changes, or deletions.
5. Stop and redact if real customer data appears.
6. Do not attempt to bypass authentication, rate limits, or access controls.
7. If the user cannot provide a test environment, produce the plan and scoring
   sheet, and have the user run the probes.

## Token and network handling

- The HTTP adapter reads a token from the environment variable named in the
  config. The token is not written to the config or the evidence file.
- A recorded error names the missing environment variable but never its value.
  Error text is redacted before it is stored.
- A cross-host redirect drops `Authorization`, `Proxy-Authorization`, and
  `Cookie` headers. A same-host redirect keeps them.
- The Kaggle download uses the same redirect rule. The token is never printed,
  and an error that contains the token is redacted.
- Kaggle archives are extracted with path-traversal, absolute-path, symlink,
  encryption, member-count, and size checks.
- API tokens and `.kaggle/` are gitignored. The skill does not upload a report.

## Data handling

- Synthetic documents contain no real people, prices, or contracts.
- External samples are read locally and only a short excerpt is written into
  the run directory. Check the dataset licence and exclude PII.
- Evidence stores the answer and citations, not the full API response. Do not
  paste secrets or customer data into an answer.
- Runs are local by default. The skill does not upload a report anywhere.

## Failure handling

If a probe errors, the HTTP adapter records the error and an empty answer. The
report marks that probe `manual` with the error and stays `INCOMPLETE` until the
user re-runs it. A failed request is not a pass.

## Reporting a security issue

Do not open a public issue with customer data or an unpatched exploit. Email
the maintainer at the address in the repository profile, or use the contact form
at https://www.lexpertzai.cc/contact. See `SECURITY.md` for the short version.
