"""Everything that touches the SQLite database lives here, so no other file
has to open the database itself."""
import sqlite3

from src.config import CONFIG, project_path


class DatabaseNotReady(Exception):
    """The database file doesn't exist yet (the load script hasn't been run)."""


def get_db_path():
    return project_path(CONFIG["database"]["path"])


def database_exists():
    return get_db_path().exists()


def get_connection():
    """Open the database. Rows come back like dictionaries, so you can do row["column"]."""
    db_path = get_db_path()
    if not db_path.exists():
        raise DatabaseNotReady(f"No database found at {db_path}. Run the load script first.")
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def run_query(sql, params=()):
    """Run a SELECT and return the rows as a list of dicts, which FastAPI can send
    straight back as JSON. Always pass user input through params (the ? marks),
    never by pasting it into the SQL string."""
    connection = get_connection()
    try:
        rows = connection.execute(sql, params).fetchall()
    finally:
        connection.close()
    return [dict(row) for row in rows]


def list_tables():
    """Every table in the database and how many rows it has."""
    tables = []
    for row in run_query("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"):
        name = row["name"]
        count = run_query(f'SELECT COUNT(*) AS row_count FROM "{name}"')[0]["row_count"]
        tables.append({"table": name, "rows": count})
    return tables
