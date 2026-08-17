# Jobgether Sourcing — How We Got Those 72 Jobs

## Method
Lever API — public, no auth required.

## Endpoint
`GET https://api.lever.co/v0/postings/jobgether?mode=json`

## What it returns
JSON array of 4,756 job postings. Each posting has:
- `text` — job title
- `categories` — location, team, commitment type
- `hostedUrl` — apply URL on jobs.lever.co/jobgether/{id}
- `createdAt` — posting date

## Filtering
Location filter checks `categories.location` for SA terms. Out of 4,756:
- 4,756 total jobs
- ~72 pass the SA location filter (South Africa, Africa, Remote, Global, Anywhere)

## Problems with this source
1. Company shows as "jobgether" — not the actual employer. Jobgether is a meta-aggregator that scrapes jobs from other job boards and reposts them.
2. Descriptions are generic ("IT role.", "Marketing role.") — the Lever API doesn't expose full job descriptions for all roles.
3. Apply URLs go to jobs.lever.co/jobgether/{id} — these are Jobgether's own pages that then redirect to the original employer. No way to add referral codes.
4. Some jobs may be stale or already filled.

## Technical details
- API response time: ~3-5 seconds
- No rate limiting observed
- No API key required
- Same pattern works for other Lever companies (gohighlevel, smarsh, anchorage, etc.) but with far fewer jobs
