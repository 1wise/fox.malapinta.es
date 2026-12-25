-- Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
-- One private record per contribution. Reviews never confer account permissions.
CREATE TABLE IF NOT EXISTS guild_projects (
  id TEXT PRIMARY KEY NOT NULL,
  autor TEXT NOT NULL REFERENCES guild_members(ref) ON DELETE CASCADE,
  ficha TEXT NOT NULL CHECK(length(ficha) <= 6000),
  estado TEXT NOT NULL DEFAULT 'private' CHECK(estado IN ('private','pending','verified','returned')),
  rev INTEGER NOT NULL DEFAULT 1 CHECK(rev > 0),
  cambio TEXT NOT NULL,
  revision TEXT,
  revisor TEXT,
  UNIQUE(autor,ficha)
);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS guild_projects_review ON guild_projects(estado,cambio);
