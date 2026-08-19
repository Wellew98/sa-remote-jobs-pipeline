"""
Sprint 1 — Create SQLite schema for SA Remote Jobs.
Run: python init_db.py
"""
import sqlite3, os

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "jobs.db")
os.makedirs(os.path.dirname(DB), exist_ok=True)

if os.path.exists(DB):
    os.remove(DB)

conn = sqlite3.connect(DB)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA foreign_keys=ON")

conn.executescript("""
CREATE TABLE companies (
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  domain TEXT,
  kind TEXT NOT NULL CHECK(kind IN ('platform','employer','agency')),
  referral_url TEXT,
  logo_path TEXT,
  description TEXT,
  sa_accepted INTEGER,
  payment_methods TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE raw_jobs (
  id INTEGER PRIMARY KEY,
  source TEXT NOT NULL,
  source_uid TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  payload TEXT NOT NULL,
  scraped_at TEXT NOT NULL,
  UNIQUE(source, source_uid)
);

CREATE TABLE specialties (
  id INTEGER PRIMARY KEY,
  domain TEXT NOT NULL,
  name TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL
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
);

CREATE TABLE job_countries (
  job_id INTEGER, country TEXT,
  PRIMARY KEY (job_id, country)
);

CREATE TABLE job_skills (
  job_id INTEGER, skill TEXT,
  PRIMARY KEY (job_id, skill)
);

-- Seed 15 specialties from RemoWork's SA demand map
INSERT INTO specialties (domain, name, slug) VALUES
  ('Ops & Admin', 'Executive Assistant', 'executive-assistant'),
  ('Ops & Admin', 'Administration', 'administration'),
  ('Ops & Admin', 'Project Management', 'project-management'),
  ('Customer Support', 'Customer Support', 'customer-support'),
  ('AI & Data', 'AI & Data Training', 'ai-data-training'),
  ('AI & Data', 'Transcription & Audio', 'transcription-audio'),
  ('AI & Data', 'Bilingual LLM & Translation', 'bilingual-llm-translation'),
  ('AI & Data', 'AI Engineering', 'ai-engineering'),
  ('Marketing', 'Marketing & Growth', 'marketing-growth'),
  ('Marketing', 'Sales & BD', 'sales-business-development'),
  ('Marketing', 'Content & Writing', 'content-writing'),
  ('Finance', 'Finance & Accounting', 'finance-accounting'),
  ('Engineering', 'Software Engineering', 'software-engineering'),
  ('Engineering', 'Data Engineering', 'data-engineering'),
  ('Design', 'Design & Creative', 'design-creative');
""")

print(f"Database created: {DB}")
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print(f"Tables: {[r[0] for r in tables]}")
print(f"Specialties: {conn.execute('SELECT count(*) FROM specialties').fetchone()[0]}")
conn.close()
