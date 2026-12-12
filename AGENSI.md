# Agensi listing

Use this copy for the Agensi creator dashboard. The skill is free; the paid next
step is the AI Proof Audit on the website, not a paywall on this repo.

## Fields

**Title:** RAG Permission Test

**Short description:** Run a four-persona permission test against a RAG system
and get a pass/fail report with evidence and revocation timing.

**Long description:**

> A RAG demo passes because it runs as an admin. This skill runs the same system
> as an executive, an engineer, a contractor, and a departed employee.
>
> It builds a five-document synthetic corpus with known ACLs, walks twelve
> permission probes, records how long revocation takes to propagate, and writes
> a report with the answer, citation, evidence, and verdict for each probe. One
> unexpected answer fails the pilot.
>
> Use it before a vendor pilot, after a connector change, or after a re-index.
> It does not touch production data, does not ask for credentials, and does not
> attempt to bypass access controls.

**Category:** Security / Testing

**Tags:** rag, permissions, security, evaluations, agents, enterprise-search

**Price:** Free

**Cover:** `assets/cover.png` (1200×630)

**Repository:** https://github.com/Eatosin/rag-permission-test

**Website:** https://www.lexpertzai.cc/resources/rag-permission-test-kit

## Submission checklist

1. Open the Agensi creator dashboard and create a new skill.
2. Upload the repo or its `SKILL.md` plus the `references/`, `scripts/`, and
   `assets/` files, according to the form.
3. Use the title, description, category, tags, and cover above.
4. Set the price to Free.
5. Test it with a connected agent before submitting: ask for the skill, create a
   run, and confirm it refuses production data.
6. Submit for the security scan and review.
7. After approval, copy the listing URL and add it to the portfolio kit page and
   delivery email.

## After publishing

The portfolio's `#agent-skill` section currently links to this repo for local
install. Add the Agensi MCP block there once the listing is live:

```
Connect Agensi once:
claude mcp add --transport http agensi https://mcp.agensi.io/mcp/auth

Then ask your agent:
Use the RAG Permission Test skill.
```

Do not add that block before the listing exists.

## Do not

- Do not sell this skill. It is the free diagnostic.
- Do not promise that a pass is a certification.
- Do not upload a run containing customer data.
- Do not reuse the invoice or Instagram skills in this listing.
