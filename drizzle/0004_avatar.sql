-- Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
-- A single replaceable verifier. A machine can only submit for review.
CREATE TABLE IF NOT EXISTS guild_avatar_key (
  slot INTEGER PRIMARY KEY CHECK(slot=1),
  resumen TEXT NOT NULL CHECK(length(resumen)=64),
  fecha TEXT NOT NULL
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS guild_avatar_lotes (
  lote TEXT PRIMARY KEY NOT NULL,
  contenido TEXT NOT NULL CHECK(json_valid(contenido)),
  estado TEXT NOT NULL DEFAULT 'pending' CHECK(estado IN ('pending','approved','rejected','withdrawn')),
  fecha TEXT NOT NULL,
  cambio TEXT NOT NULL,
  revisor TEXT
);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS guild_avatar_estado ON guild_avatar_lotes(estado,cambio);
