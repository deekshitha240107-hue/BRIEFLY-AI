-- Optional Supabase / PostgreSQL schema for BRIEFLY AI (Team ClarityX)
-- Matches the data model described in Section 6 of the Round 1 Proposal.
-- The app works out-of-the-box with browser localStorage; run this SQL in
-- Supabase if you decide to add cloud persistence in future rounds.

create table if not exists public.projects (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  original_request text not null,
  clarity_score_before integer not null default 0,
  clarity_score_after integer,
  status text not null default 'draft',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.requirement_items (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  title text not null,
  detail text default '',
  category text default 'General',
  status text not null check (status in ('explicit', 'inferred', 'unclear', 'missing')),
  evidence_quote text,
  evidence_verified boolean not null default false,
  review_state text not null default 'pending' check (review_state in ('pending', 'confirmed', 'rejected', 'edited')),
  source text not null default 'ai' check (source in ('ai', 'rule', 'user')),
  created_at timestamptz not null default now()
);

create table if not exists public.clarification_questions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  question text not null,
  linked_gap text default '',
  priority text not null check (priority in ('high', 'medium', 'low')),
  why_it_matters text default '',
  answer text default '',
  deferred boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists public.project_briefs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  brief_json jsonb not null,
  brief_markdown text not null,
  status_label text not null default 'DRAFT — Pending Human Approval',
  created_at timestamptz not null default now()
);

create index if not exists idx_requirements_project on public.requirement_items(project_id);
create index if not exists idx_questions_project on public.clarification_questions(project_id);
create index if not exists idx_briefs_project on public.project_briefs(project_id);
