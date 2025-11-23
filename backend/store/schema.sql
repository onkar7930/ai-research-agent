-- Enable pgvector extension in Supabase UI (Database → Extensions → vector)

-- sessions
create table if not exists sessions(
  id uuid primary key default gen_random_uuid(),
  title text,
  goal text,
  competitors text[],
  sources text[],
  start_date date,
  end_date date,
  created_at timestamp default now()
);

-- raw documents
create table if not exists documents(
  id uuid primary key default gen_random_uuid(),
  session_id uuid references sessions(id) on delete cascade,
  url text,
  fetched_at timestamp default now(),
  source text,
  text text,
  meta jsonb
);

-- vectorized chunks (384 dims for all-MiniLM parity; OpenAI returns 1536 — we’ll store as text JSON for simplicity)
create table if not exists vectors(
  doc_id uuid references documents(id) on delete cascade,
  chunk_id int,
  embedding jsonb,
  text text,
  primary key (doc_id, chunk_id)
);

-- cache of embeddings to avoid re-paying per identical chunk
create table if not exists vectors_cache(
  hash text primary key,
  embedding jsonb
);

-- computed insights
create table if not exists insights(
  id uuid primary key default gen_random_uuid(),
  session_id uuid references sessions(id) on delete cascade,
  type text,
  payload jsonb,
  evidence_urls text[]
);
