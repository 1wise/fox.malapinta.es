-- Timestamp: 2026-12-25 | Version: G1.7 | Author & Credits: https://www.alawise.es/1-s
-- Only edited literary text is deposited. Book files, keys and game state stay out.
CREATE TABLE IF NOT EXISTS guild_books (
  id TEXT PRIMARY KEY NOT NULL,
  autor TEXT NOT NULL REFERENCES guild_members(ref) ON DELETE CASCADE,
  fase TEXT NOT NULL CHECK (fase IN ('1','2','3','other')),
  idioma TEXT NOT NULL CHECK (idioma IN ('es','ca','fr','en','other')),
  titulo TEXT NOT NULL CHECK (length(titulo) BETWEEN 1 AND 160),
  texto TEXT NOT NULL CHECK (length(CAST(texto AS BLOB)) BETWEEN 1 AND 200000),
  edicion INTEGER NOT NULL CHECK (edicion > 0),
  estado TEXT NOT NULL DEFAULT 'private' CHECK (estado IN ('private','pending','shared','returned')),
  rev INTEGER NOT NULL DEFAULT 1,
  fecha TEXT NOT NULL,
  cambio TEXT NOT NULL,
  UNIQUE(autor,fase,idioma,titulo,edicion)
);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS guild_books_collection ON guild_books(estado, cambio DESC);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS guild_books_owner ON guild_books(autor, cambio DESC);
