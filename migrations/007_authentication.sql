ALTER TABLE identity.users ADD COLUMN IF NOT EXISTS password_hash text;
CREATE TABLE IF NOT EXISTS identity.refresh_sessions (
  session_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES identity.users(user_id),
  token_hash text NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_refresh_sessions_user ON identity.refresh_sessions(user_id, expires_at);
