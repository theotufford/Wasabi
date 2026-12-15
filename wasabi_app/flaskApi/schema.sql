DROP TABLE IF EXISTS experiments;
DROP TABLE IF EXISTS experiments_fts;
DROP TABLE IF EXISTS solutions;
DROP TABLE IF EXISTS solutions_fts;
DROP TABLE IF EXISTS authors;

CREATE TABLE authors (
  name TEXT,
  id INT,
  experiments TEXT
);

CREATE TABLE experiments (
  id TEXT,
  created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  version INT DEFAULT 0,
  data TEXT,
  pastRunData TEXT
);

CREATE VIRTUAL TABLE experiments_fts USING fts5(
  id,
  data,
  version,
  content='experiments'
);

CREATE TRIGGER experiments_ai AFTER INSERT ON experiments BEGIN
    INSERT INTO experiments_fts(rowid, id, data, version)
    VALUES (new.rowid, new.id, new.data, new.version);
END;

CREATE TRIGGER experiments_ad AFTER DELETE ON experiments BEGIN
    INSERT INTO experiments_fts(experiments_fts, rowid, id, data, version)
    VALUES ('delete', old.rowid, old.id, old.data, old.version);
END;

CREATE TRIGGER experiments_au AFTER UPDATE ON experiments BEGIN
    INSERT INTO experiments_fts(experiments_fts, rowid, id, data, version)
    VALUES ('delete', old.rowid, old.id, old.data, old.version);
    INSERT INTO experiments_fts(rowid, id, data, version)
    VALUES (new.rowid, new.id, new.data, old.version);
END;

CREATE TABLE solutions (
  id VARCHAR(8) UNIQUE,
  name TEXT,
  metadata TEXT
);

CREATE VIRTUAL TABLE solutions_fts USING fts5(
  id,
  name,
  metadata,
  content='solutions'
);

CREATE TRIGGER solutions_ai AFTER INSERT ON solutions BEGIN
    INSERT INTO solutions_fts(rowid, id, name, metadata)
    VALUES (new.rowid, new.id, new.name, new.metadata);
END;

CREATE TRIGGER solutions_ad AFTER DELETE ON solutions BEGIN
    INSERT INTO solutions_fts(solutions_fts, rowid, id, name, metadata)
    VALUES ('delete', old.rowid, old.id, old.name, old.metadata);
END;

CREATE TRIGGER solutions_au AFTER UPDATE ON solutions BEGIN
    INSERT INTO solutions_fts(solutions_fts, rowid, id, name, metadata)
    VALUES ('delete', old.rowid, old.id, old.name, old.metadata);
    INSERT INTO solutions_fts(rowid, id, name, metadata)
    VALUES (new.rowid, new.id, new.name, new.metadata);
END;
