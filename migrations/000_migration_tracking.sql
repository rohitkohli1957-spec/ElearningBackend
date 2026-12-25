CREATE TABLE IF NOT EXISTS public.schema_migrations (
  filename varchar(255) PRIMARY KEY,
  applied_at timestamptz NOT NULL DEFAULT now()
);
