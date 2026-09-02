CREATE TABLE "companies" (
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  domain TEXT,
  kind TEXT NOT NULL CHECK(kind IN ('platform','employer','agency','board')),
  referral_url TEXT,
  logo_path TEXT,
  description TEXT,
  sa_accepted INTEGER,
  payment_methods TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
, evidence_urls TEXT, blocked INTEGER DEFAULT 0, blocked_reason TEXT, tier TEXT, platform_category TEXT, difficulty TEXT, pay_note TEXT, signup_url TEXT, verified_at TEXT, sa_quote TEXT, open_roles_count INTEGER, open_roles_audience TEXT, open_roles_note TEXT, open_roles_checked_at TEXT, intake_note TEXT, intake_open INTEGER, pay_bottom_line TEXT, money_bottom_line TEXT);
CREATE TABLE ingest_runs (
              id INTEGER PRIMARY KEY,
              run_id TEXT NOT NULL,
              source TEXT NOT NULL,
              started_at TEXT NOT NULL,
              finished_at TEXT,
              fetched INTEGER DEFAULT 0,
              stored INTEGER DEFAULT 0,
              unchanged INTEGER DEFAULT 0,
              unpublished INTEGER DEFAULT 0,
              status TEXT NOT NULL DEFAULT 'ok',
              note TEXT
            );
CREATE TABLE job_countries (
  job_id INTEGER, country TEXT,
  PRIMARY KEY (job_id, country)
);
CREATE TABLE job_skills (
  job_id INTEGER, skill TEXT,
  PRIMARY KEY (job_id, skill)
);
CREATE TABLE jobs (
  id INTEGER PRIMARY KEY,
  raw_job_id INTEGER REFERENCES raw_jobs(id),
  company_id INTEGER REFERENCES companies(id),
  slug TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  summary TEXT,
  specialty_id INTEGER REFERENCES specialties(id),
  employment_type TEXT,
  seniority TEXT,
  salary_min REAL, salary_max REAL,
  salary_currency TEXT, salary_period TEXT,
  salary_note TEXT,
  salary_zar_min REAL, salary_zar_max REAL,
  sa_eligibility TEXT NOT NULL CHECK(sa_eligibility IN ('explicit','global','unknown','excluded')),
  sa_evidence TEXT,
  apply_url TEXT NOT NULL,
  link_status INTEGER,
  link_checked_at TEXT,
  posted_at TEXT,
  first_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
  last_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
  is_published INTEGER DEFAULT 0
, specialty TEXT, hidden_badge INTEGER DEFAULT 0, badge_checked_at TEXT, reviewed_by_human INTEGER DEFAULT 0, reviewed_at TEXT, fx_rate REAL, fx_date TEXT, category TEXT, workplace_type TEXT, source TEXT, source_uid TEXT, evidence_basis TEXT, link_dead_streak INTEGER DEFAULT 0, retired_reason TEXT, retired_at TEXT, content_changed_at TEXT);
CREATE TABLE raw_jobs (
  id INTEGER PRIMARY KEY,
  source TEXT NOT NULL,
  source_uid TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  payload TEXT NOT NULL,
  scraped_at TEXT NOT NULL, url TEXT, normalised_hash TEXT, discovered_by TEXT, normalise_attempts INTEGER NOT NULL DEFAULT 0, normalise_attempt_hash TEXT, normalise_last_error TEXT,
  UNIQUE(source, source_uid)
);
CREATE TABLE specialties (
  id INTEGER PRIMARY KEY,
  domain TEXT NOT NULL,
  name TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL
);
CREATE INDEX idx_ingest_runs_source ON ingest_runs(source, started_at);
CREATE INDEX idx_jobs_source_uid ON jobs(source, source_uid);
