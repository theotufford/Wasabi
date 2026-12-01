DROP TABLE IF EXISTS experiments;
DROP TABLE IF EXISTS experiments_fts;
DROP TABLE IF EXISTS pumpMap;
DROP TABLE IF EXISTS solutions;
DROP TABLE IF EXISTS solutions_fts;
DROP TABLE IF EXISTS authors;

CREATE TABLE authors (
  name TEXT,
  id INT,
  experiments TEXT
);

CREATE TABLE pumpMap (
  pumpID INT,
  solution TEXT DEFAULT "empty"
);

CREATE TABLE experiments (
  ID TEXT,
  created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  version INT DEFAULT 0,
  data TEXT,
  pastRunData TEXT
);

CREATE VIRTUAL TABLE experiments_fts USING fts5(
  ID,
  data,
  version,
  content='experiments'
);

CREATE TRIGGER experiments_ai AFTER INSERT ON experiments BEGIN
    INSERT INTO experiments_fts(rowid, ID, data, version)
    VALUES (new.rowid, new.ID, new.data, new.version);
END;

CREATE TRIGGER experiments_ad AFTER DELETE ON experiments BEGIN
    INSERT INTO experiments_fts(experiments_fts, rowid, ID, data, version)
    VALUES ('delete', old.rowid, old.ID, old.data, old.version);
END;

CREATE TRIGGER experiments_au AFTER UPDATE ON experiments BEGIN
    INSERT INTO experiments_fts(experiments_fts, rowid, ID, data, version)
    VALUES ('delete', old.rowid, old.ID, old.data, old.version);
    INSERT INTO experiments_fts(rowid, ID, data, version)
    VALUES (new.rowid, new.ID, new.data, old.version);
END;

CREATE TABLE solutions (
  ID TEXT,
  metadata TEXT
);

CREATE VIRTUAL TABLE solutions_fts USING fts5(
  ID,
  metadata,
  content='solutions'
);

CREATE TRIGGER solutions_ai AFTER INSERT ON solutions BEGIN
    INSERT INTO solutions_fts(rowid, ID, metadata)
    VALUES (new.rowid, new.ID, new.metadata);
END;

CREATE TRIGGER solutions_ad AFTER DELETE ON solutions BEGIN
    INSERT INTO solutions_fts(solutions_fts, rowid, ID, metadata)
    VALUES ('delete', old.rowid, old.ID, old.metadata);
END;

CREATE TRIGGER solutions_au AFTER UPDATE ON solutions BEGIN
    INSERT INTO solutions_fts(solutions_fts, rowid, ID, metadata)
    VALUES ('delete', old.rowid, old.ID, old.metadata);
    INSERT INTO solutions_fts(rowid, ID, metadata)
    VALUES (new.rowid, new.ID, new.metadata);
END;
