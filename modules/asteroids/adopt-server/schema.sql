-- The piece, the answer and the time. Nothing else: no name, no e-mail, no address.
CREATE TABLE IF NOT EXISTS answers (
  piece TEXT NOT NULL,
  seen INTEGER NOT NULL CHECK (seen IN (0, 1)),
  at TEXT NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS by_piece ON answers (piece);

-- What visitors say about a page with one tap: which page, which of the words, how many times, and the last day. Not who.
CREATE TABLE IF NOT EXISTS said (
  about TEXT NOT NULL,
  say TEXT NOT NULL,
  n INTEGER NOT NULL,
  last TEXT NOT NULL,
  PRIMARY KEY (about, say)
) STRICT;
-- "Somebody had already published it": where, when the visitor pastes a link.
CREATE TABLE IF NOT EXISTS links (
  about TEXT NOT NULL,
  link TEXT NOT NULL,
  day TEXT NOT NULL,
  PRIMARY KEY (about, link)
) STRICT;
