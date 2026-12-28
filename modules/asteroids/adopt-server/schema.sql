-- The piece, the answer and the time. Nothing else: no name, no e-mail, no address.
CREATE TABLE IF NOT EXISTS answers (
  piece TEXT NOT NULL,
  seen INTEGER NOT NULL CHECK (seen IN (0, 1)),
  at TEXT NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS by_piece ON answers (piece);
