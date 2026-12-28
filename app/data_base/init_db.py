import os
import sqlite3

from kivy.utils import platform

DATABASE_NAME = 'kavren.db'
DATABASE_DIRECTORY = '.kavren'

SCHEMA = '''
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calculations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    calculator TEXT NOT NULL,
    inputs TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    calculation_id INTEGER NOT NULL,
    metric_key TEXT NOT NULL,
    value REAL NOT NULL,
    calculator TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (calculation_id) REFERENCES calculations(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_metrics_key_date
    ON metrics(metric_key, created_at);
CREATE INDEX IF NOT EXISTS idx_calculations_date
    ON calculations(created_at);
'''


def get_database_path():
    if platform == 'android':
        from android.storage import app_storage_path
        base_directory = app_storage_path()
    else:
        base_directory = os.path.expanduser('~')
    return os.path.join(base_directory, DATABASE_DIRECTORY, DATABASE_NAME)


def create_connection(database_path=None):
    path = database_path or get_database_path()
    if path != ':memory:':
        parent_directory = os.path.dirname(os.path.abspath(path))
        if parent_directory:
            os.makedirs(parent_directory, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    return connection


def init_schema(connection):
    connection.executescript(SCHEMA)
    connection.execute(
        'INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)',
        ('language', 'system'),
    )
    connection.execute(
        'INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)',
        ('theme', 'Dark'),
    )
    connection.commit()


def init_database(database_path=None):
    connection = create_connection(database_path)
    try:
        init_schema(connection)
    finally:
        connection.close()
