CREATE TABLE IF NOT EXISTS sync_challenges(id TEXT PRIMARY KEY, proof TEXT, tries INTEGER, expiry INTEGER);
CREATE TABLE IF NOT EXISTS sync_quotas(id TEXT PRIMARY KEY,n INTEGER,expiry INTEGER);
CREATE TABLE IF NOT EXISTS sync_sessions(token TEXT PRIMARY KEY,id TEXT,expiry INTEGER);
CREATE INDEX IF NOT EXISTS sync_owner ON sync_sessions(id,expiry);
