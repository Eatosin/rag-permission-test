# Security policy

## Reporting

Do not open a public issue with customer data, a live credential, or an
unpatched exploit. Email the maintainer through the repository profile, or use
the contact form at https://www.lexpertzai.cc/contact. Include the affected
version, the command or report field, and the smallest reproduction you can
share. Redact tokens and customer data.

## Scope

This repository is a local test harness. It sends questions to a system you
name, reads a synthetic or licensed sample corpus, and writes a local report. It
does not host a service and it does not upload a run.

Useful reports include:

- a token or customer record written to `runs/` or a report;
- a redirect that forwards an authorization header to another host;
- a zip path that escapes the extraction directory;
- a probe 11 sample that is scored as stale at T+0, or a post-revocation leak
  that is scored as a pass;
- a report that marks a manual or failed probe as pass.

## Safe testing

- Test with your own system and test accounts, with written authorization.
- Never include a real token, API key, or customer record in an issue, a test,
  or a committed fixture.
- If real customer data reaches `runs/`, stop, redact it, and delete the run.
- The maintainer will not ask for a credential. Do not send one.
