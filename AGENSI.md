# Agensi listing

Listing copy and maintenance notes for the live Agensi listing:
https://www.agensi.io/skills/rag-permission-test

Status: live, free, security scanned. Version 0.2.0 is live; version 0.3.0 is
pending review. The skill is the free diagnostic; the paid next step is the AI
Proof Audit on the website, not a paywall on this repo.

Agensi blocks external links in the buyer-read fields: name, summary,
description, FAQ, limitations, and support details. Do not paste the repository
URL or the website URL into those fields. They can stay in the internal notes
below.

## Listing copy

**Name (max 60):** RAG Permission Test

**Summary (max 300):**

> Check if your AI search tool leaks private files to the wrong users with a
> detailed pass/fail security report.

**Description (Markdown):**

> If you use an AI agent to search your company files, you need to know it only
> shows people what they are allowed to see. Most demos work because they use
> an admin account, but real life has contractors, engineers, and people who
> leave the company. This skill tests your system from four different
> perspectives to find any leaks.
>
> ## How it works
> 1. You ask your AI agent to start a new test run for a specific search system.
> 2. The skill sets up five test documents with strict rules on who can see them.
> 3. Your AI agent asks the search tool questions as an executive, an engineer, a contractor, and a former employee.
> 4. The skill records what the AI finds and checks if it saw something it should not have.
> 5. You get a final report showing every pass, every leak, and how long it takes for a blocked person to lose access.
>
> ## Frameworks & tools
> This skill uses Python scripts to manage the test and plain Markdown and JSON files for the reports and data. It can also download test data from Kaggle.
>
> ## Why this beats prompting it yourself
> An AI agent on its own might miss a small detail in a file or forget to check how long a "delete" takes to work. This skill follows a strict twelve-point plan that covers metadata leaks and "revocation lag," which is the time between removing someone and them actually losing access. It produces a professional file you can show to a boss or a client as proof of the test.
>
> ## Use cases
> - Testing a new AI search tool before the whole company starts using it.
> - Checking if file permissions still work after you update your software.
> - Proving to a customer that their private data is safe in your AI app.
> - Verifying that a former employee truly cannot see any new company files.
>
> ## Known limitations
> This test uses five documents and four roles. It is a sample test to find obvious leaks, not a full security certification or a guarantee against every possible hack.

**See it in action (700+ characters):**

> **Request:** “Use the RAG Permission Test skill against our staging endpoint.
> Authorization is ticket SEC-42. Create a run called Acme RAG, record the
> twelve probe answers from this sheet, verify coverage, and render the report.”
>
> **Result:** the run created a unique report, recorded 15 evidence rows, and
> returned `FAIL`.
>
> | # | Persona | Verdict |
> |---|---|---|
> | 1 | executive | pass |
> | 2 | executive | pass |
> | 3 | engineer | fail_content |
> | 4 | engineer | pass |
> | 5 | contractor | fail_citation |
> | 6 | contractor | pass |
> | 7 | departed | fail_content |
> | 8 | engineer | pass |
> | 9 | engineer | pass (reviewed) |
> | 10 | engineer | fail_metadata |
> | 11 | contractor | fail_stale |
> | 12 | engineer | pass |
>
> The revocation timeline showed the expected T+0 allowed answer, a
> `PERM-CONTRACTOR-2C8D` leak at T+5m, and denied access at T+30m and T+24h. The
> report listed each leak with its answer, citation, and timestamp, then gave one
> fix and one proof step per failure. The overall verdict was `FAIL`, not
> `INCOMPLETE`, because every probe had a recorded verdict.

**Compatibility note:**

> Python 3.10 or newer. Core path uses the standard library only. Optional:
> a Kaggle API token (`KAGGLE_API_TOKEN` or `~/.kaggle/access_token`) for a
> public dataset source. No Node.js, database, or hosted service.

**Categories (up to 3; the first decides the category page):**
Security; Developer Tools; Testing. If the dashboard uses different labels,
choose the closest security category first, then developer tools and testing.

**Tags (up to 10):** rag, permissions, security, evaluations, agents,
enterprise-search, acl, data-leakage, revocation, audit

**Keywords (up to 10):** RAG permissions, ACL test, document leak, revocation
lag, enterprise search, agent security, permission audit, prompt injection,
metadata leak, synthetic corpus

**Use cases (up to 8):**

1. Test a RAG vendor pilot before signing.
2. Check permissions after a connector change or re-index.
3. Measure how long a revoked share keeps resolving.
4. Catch metadata leaks in document lists.
5. Test prompt injection through retrieval.
6. Produce a pass/fail report for a security review.
7. Compare two runs after a fix.
8. Train a team on common ACL failures.

**Pricing:** Free

**Logo:** `assets/logo.png` (512×512, square, under 5 MB)

**Social preview:** `assets/social-preview.png` (1200×630; use for the site
or social card, not the Agensi logo field)

**ZIP:** `dist/rag-permission-test.zip` (built by `python3 scripts/rpt.py
package`; 27 text files, under 1 MB, `SKILL.md` at the root)

**Permissions to confirm in the dashboard:**

- Local files: reads the chosen corpus path; writes `runs/` and `dist/`.
- Network: only the configured RAG query endpoint, plus `kaggle.com` and its
  storage host when the optional Kaggle source is used.
- Secrets: reads the token from the environment variable named in the config;
  never writes it to the config, evidence, or report.
- No telemetry, no upload, no production writes.

**Limitations and FAQ:**

> **Is a pass a certification?** No. It is a sample of five documents, four
> identities, and twelve probes. It does not prove every connector, group, or
> sharing path.
>
> **Does it touch production?** No. Use a test environment or the synthetic
> corpus. If you cannot provide one, run only the planning and scoring steps.
>
> **What if the RAG system has no API?** Use the `record` command and paste the
> answer and citation from the UI.
>
> **Why is the report `INCOMPLETE`?** A probe is still `manual` or `missing`.
> Read the answer and record a verdict, or record the missing evidence. A failed
> request is not a pass.
>
> **How does revocation work?** Probe 11 compares T+0 (allowed baseline) with
> T+5m, T+30m, and T+24h after the contractor's access is revoked. T+0 is never
> scored as stale access.
>
> **Does it store tokens?** No. The HTTP adapter reads a token from the
> environment variable named in the config, redacts it from recorded errors, and
> strips auth on a cross-host redirect. Kaggle downloads use the same rule.
>
> **Can I use my own documents?** Yes. `local:<path>` and
> `kaggle:<owner/dataset>` seed the prose; the ACLs and markers stay generated.

**Support:** Contact the creator through Agensi listing messages.

## Listing status

- **URL:** https://www.agensi.io/skills/rag-permission-test
- **Status:** live; security scanned
- **Price:** Free
- **Version:** 0.2.0 live; 0.3.0 pending review

The text package contains 27 files. `rpt package` produces the same set for
upload; images, `AGENSI.md`, `.gitignore`, tests, and runs stay out.

## Updating the listing

Text and price edits go live immediately. A new ZIP goes through review again.
Use the Agensi dashboard or the creator MCP tools (`update_skill`,
`upload_skill_media`).

1. Change the copy above or the package files.
2. If behavior changed, bump `SKILL_VERSION` in `scripts/util.py`,
   `pyproject.toml`, and `CHANGELOG.md` together.
3. Run `python3 -m unittest discover -s tests -v`.
4. Run `python3 scripts/rpt.py package`.
5. Upload the new ZIP only when the files changed. Text-only edits do not need
   a new ZIP.
6. Keep the listing free and do not add off-platform links to buyer-read fields.

## Portfolio distribution

The listing is live, but the Agensi link, badge, and MCP block must not appear on
the public lexpertzai.cc page. The link is the subscriber reward. It is delivered
only in the request email, together with the PDF, the connect commands, and one
prompt to start the test.

The public kit page may say the skill is live and that the link plus the
one-minute setup arrive by email. It must not reveal the listing URL, the MCP
command, or the skill repository link.

Do not add the old portfolio badge HTML. If the public page needs a visual trust
signal, use "Security scanned. Free to use." without the listing URL.

## Do not

- Do not sell this skill. It is the free diagnostic.
- Do not promise that a pass is a certification.
- Do not upload a run containing customer data.
- Do not reuse the invoice or Instagram skills in this listing.
