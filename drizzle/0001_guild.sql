-- Timestamp: 2026-12-25 | Version: G1.3 | Author & Credits: https://www.alawise.es/1-s
-- Separate the private Sites identity from the reference used for moderation.
CREATE TABLE IF NOT EXISTS guild_members (
  sid TEXT PRIMARY KEY NOT NULL,
  ref TEXT UNIQUE NOT NULL,
  alias TEXT NOT NULL,
  clave TEXT NOT NULL UNIQUE,
  estado TEXT NOT NULL CHECK (estado IN ('pending','active','rejected','suspended')),
  rol TEXT NOT NULL CHECK (rol IN ('apprentice','analyst','reviewer','admin','owner')),
  honor INTEGER NOT NULL DEFAULT 0 CHECK (honor IN (0,1)),
  rev INTEGER NOT NULL DEFAULT 1,
  alta TEXT NOT NULL,
  cambio TEXT NOT NULL,
  CHECK (rol != 'owner' OR estado = 'active'),
  CHECK (estado NOT IN ('pending','rejected') OR (rol = 'apprentice' AND honor = 0))
);
--> statement-breakpoint
CREATE UNIQUE INDEX IF NOT EXISTS guild_one_owner ON guild_members(rol) WHERE rol='owner';
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS guild_status ON guild_members(estado, alta DESC);
--> statement-breakpoint
-- Retain references and changes only, without names, email or notes.
CREATE TABLE IF NOT EXISTS guild_log (
  num INTEGER PRIMARY KEY AUTOINCREMENT,
  fecha TEXT NOT NULL,
  autor TEXT NOT NULL,
  destino TEXT NOT NULL,
  accion TEXT NOT NULL,
  dato TEXT NOT NULL
);
