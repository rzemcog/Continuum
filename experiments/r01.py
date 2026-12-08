"""R01: a deterministic scalar-state experiment, not an agent runtime."""

import sqlite3
from contextlib import contextmanager


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS entities (
                id TEXT PRIMARY KEY NOT NULL,
                parent TEXT,
                parent_revision INTEGER,
                CHECK ((parent IS NULL) = (parent_revision IS NULL)),
                FOREIGN KEY (parent, parent_revision) REFERENCES states(entity, revision)
            );
            CREATE TABLE IF NOT EXISTS states (
                entity TEXT NOT NULL REFERENCES entities(id),
                revision INTEGER NOT NULL CHECK (revision >= 0),
                value INTEGER NOT NULL,
                delta INTEGER,
                CHECK ((revision = 0) = (delta IS NULL)),
                PRIMARY KEY (entity, revision)
            );
        """)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    @contextmanager
    def transaction(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            yield

    def state(self, entity, revision=None):
        if revision is None:
            row = self.db.execute(
                "SELECT revision, value FROM states WHERE entity=? ORDER BY revision DESC LIMIT 1",
                (entity,),
            ).fetchone()
        else:
            row = self.db.execute(
                "SELECT revision, value FROM states WHERE entity=? AND revision=?",
                (entity, revision),
            ).fetchone()
        if row is None:
            raise KeyError((entity, revision))
        return row

    def create(self, entity):
        with self.transaction():
            self.db.execute("INSERT INTO entities VALUES (?, NULL, NULL)", (entity,))
            self.db.execute("INSERT INTO states VALUES (?, 0, 0, NULL)", (entity,))

    def apply(self, entity, delta):
        if type(delta) is not int:
            raise TypeError("delta must be an integer")
        with self.transaction():
            revision, value = self.state(entity)
            result = revision + 1, value + delta
            self.db.execute("INSERT INTO states VALUES (?, ?, ?, ?)", (entity, *result, delta))
        return result

    def fork(self, parent, revision, child):
        with self.transaction():
            _, value = self.state(parent, revision)
            self.db.execute("INSERT INTO entities VALUES (?, ?, ?)", (child, parent, revision))
            self.db.execute("INSERT INTO states VALUES (?, 0, ?, NULL)", (child, value))

    def history(self, entity):
        self.state(entity)
        return self.db.execute(
            "SELECT revision, value, delta FROM states WHERE entity=? ORDER BY revision", (entity,)
        ).fetchall()

    def lineage(self, entity):
        self.state(entity)
        result = []
        while True:
            parent, revision = self.db.execute(
                "SELECT parent, parent_revision FROM entities WHERE id=?", (entity,)
            ).fetchone()
            if parent is None:
                return result
            result.append((parent, revision))
            entity = parent
