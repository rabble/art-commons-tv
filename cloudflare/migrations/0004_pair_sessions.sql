-- Ephemeral accountless phone-to-TV pairing sessions (30-minute TTL, zero PII).
CREATE TABLE IF NOT EXISTS pair_sessions (
  code TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS pair_commands (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL,
  type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pair_sessions_expires ON pair_sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_pair_commands_code_seq ON pair_commands(code, seq);
