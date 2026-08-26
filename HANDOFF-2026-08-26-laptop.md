# Handoff to laptop — 2026-08-26

Written by the cloud session that ran 2026-08-25/26 while you had no laptop
access. **This file is a bridge, not a third permanent doc** — CLAUDE.md and
plan.md are still the only two that matter long-term. Read this once, do the
merge step below, then delete this file (or leave it, it's harmless either
way — nothing depends on it existing).

The full narrative of what changed is in `plan.md`'s **"Sequencing from
here"** table and the paragraph right after it, and in the four commit
messages below — this file exists so you don't have to reconstruct the
"what do I do right now" from either of those.

---

## Do this first

Everything below is sitting on a branch, **not on `main`**, in both repos:

```
git fetch origin
git log origin/main..origin/claude/resume-from-repo-r4kduo --oneline   # pipeline repo: 4 commits
git log origin/master..origin/claude/resume-from-repo-r4kduo --oneline # site repo: 1 commit
```

Nothing on `main`/`master` moved while you were out — the nightly bot ran on
`main` as normal and this branch never touched it. **Merge the branch into
`main` (pipeline repo) and `master` (site repo)** when you're happy with it;
until you do, the nightly bot will keep building with the old code and none
of this ships. There's no PR open (none was created, per the usual rule) —
merge however you normally do, or say the word and I'll open PRs.

**Order matters slightly:** merge the site repo's CSS commit before the
pipeline repo's — the pipeline commit adds markup (`<ul class="guide-links">`
on every job page) that the CSS commit styles. Reversed, it's just briefly
unstyled until the next build; not a big deal, but no reason not to get it
right.

The cloud session **never ran the real pipeline** — no `.env`, no API keys,
no network access to the live site. Everything below was verified by
restoring `data/jobs.db` from `data/curated.sql` (checked out at 839
published, ahead of the bot's 836 at session start) and building locally with
`--skip-links`. **Your first real build/nightly run after merging is the
actual end-to-end check** — read its output, don't assume clean because it
was clean here.

---

## What shipped (pipeline repo, 4 commits on `claude/resume-from-repo-r4kduo`)

1. **`Sitemap tells the truth, and job pages finally link to a guide`**
   (`8dff8cb`) — the big one:
   - **Real per-URL `lastmod`.** Every sitemap URL used to get today's date
     every night; now it's `last_seen_at` for a job, propagated up to
     company/category/platform-category pages. Verified against the DB
     (companies whose newest job is from 08-11/08-13 show that, not today).
   - **`/contact/` dropped from the sitemap** (0 in-links anywhere) and **8
     doorway-page redirect chains fixed** (they 301'd to `/jobs/`, which
     itself 301s to `/categories/` — a chain).
   - **`_headers` added** for Cloudflare Pages — security headers, immutable
     caching on the cache-busted CSS/JS.
   - **`og:image:alt` / `twitter:image:alt`** added, describing the actual
     share card.
   - **Every job page now links to a guide** ("Worth reading first" card) —
     821+ pages that linked to zero guides before. Data-driven off a `topic`
     field on each post in `guides_content.py`, not hardcoded per job page.
   - **Guide figures computed at build time.** `remote-jobs-south-africans-
     can-get-2026` had hand-typed numbers already caught drifting ("830
     listings" vs a DB that read 821/836). Rewrote it with `{{token}}`
     placeholders — totals, per-category, per-company, USD/ZAR pay
     percentiles — substituted in `build_site.py`'s new
     `compute_guide_tokens()` / `guide_posts_rendered()`. **An unresolved
     token fails the build** rather than shipping literal `{{brace text}}`.
     This is the thing plan.md's docstring in `guides_content.py` had been
     warning about since 08-24 — it's now structural, not a promise.

2. **`Print the too-thin job slugs a build silently drops (1.10)`**
   (`2f78975`) — `job_ld_json()` correctly emits nothing for a description
   under 300 chars, but did it silently. Now prints the slugs at the end of
   a build, same shape as the existing `IMPLAUSIBLE_PAY` warning. 13 jobs
   currently trip it (mostly bare "General Application" postings).

3. **`Fail the build if a JobPosting's pay ever outruns the page's (1.r)`**
   (`156aa45`) — the regression test plan.md's Phase 1 section flagged as
   still open. `build_job_page()` now raises if a job's JSON-LD ever carries
   `baseSalary` while the visible page renders no pay figure for the same
   job — that exact divergence shipped live once already (Google told
   "$15-$27/month", the page correctly said nothing). Doesn't fire today
   (verified) and isn't supposed to unless the two gates drift apart again.

4. **`Docs: record the cloud-session continuation`** (`6b5a9d4`) — plan.md's
   "Sequencing from here" table updated to strike through what's done.

**Left open on purpose:** `1.4b` (move `EMPLOYMENT_TYPE_MAP` into
`normalise_jobs.py`) touches the LLM normalisation path and this session had
no API key to run it against — shipping that unverified would be exactly the
"stub that lets the pipeline continue" Rule 4 forbids. It's still sitting in
`build_site.py` where it always was; nothing is broken, it's just not moved.

## What shipped (site repo, 1 commit on `claude/resume-from-repo-r4kduo`)

- **`Style the "Worth reading first" guide link on a job page`** (`b8dbea0b`)
  — `.guide-links` added to `assets/style.css` so the new job-page guide card
  doesn't inherit the global CSS reset's zeroed-padding bullet look. Small,
  self-contained, matches the existing `.floor-listed` card language.

---

## Two things that need you, specifically

1. **The "SA Remote Jobs Handbook" artifact is stale.** It still shows
   plan.md as of the end of the last laptop session. Regenerating it
   (`python scripts/build_handbook.py`, then republish) is a two-minute job,
   but the publish tool refused to overwrite it from the cloud session
   without your explicit say-so, since nobody had told it the live version
   was safe to replace. Just ask me to force it, or regenerate it yourself
   next time you're at the keyboard.
2. **The Traffic Runbook checklist** (the tap-to-tick artifact) needs
   `2.5`, `2.7`, `3.1`, `3.2`, `5.2`, `1.10`, `1.r` ticked. The cloud session
   didn't try to hand-edit its self-publishing JS state from outside a real
   browser — a mistake there risks breaking the "tap a box, it republishes
   itself" mechanism, and a tap from your phone or laptop is the tested way
   to do it anyway.

---

## What's next, per plan.md's own sequencing table

With 3, 5.2 and 6.7's token-substitution half done, the table now reads:

- **6.8** — write the next guide. 6.7 was the prerequisite (safe, structural
  figures); no new guide has actually been written yet.
- **6.1–6.3** — the programmatic category slices (entry-level / with-pay /
  part-time), ~a session, against inventory gates already verified in
  plan.md.
- **4** — `FAQPage` on the 14 platform pages, `Organization`+`WebSite` on the
  homepage, breadcrumb JSON-LD. Zero new prose, reuses fields already on the
  page.
- **5.1, 5.3–5.5** — the rest of internal linking.
- **7.1** — WhatsApp share button, now unblocked since OG tags exist.

Full detail, effort estimates and the reasoning behind each are in plan.md —
this list is just the pointer.
