import logging
import sqlite3
import time
from contextlib import contextmanager

import pymysql
from flask import current_app

logger = logging.getLogger(__name__)

# Shared SQLite connection used only when SQLITE_PATH == ":memory:" in tests
_MEMORY_SQLITE_CONN = None


class DatabaseError(Exception):
    """Raised when a database operation fails."""


class DuplicateRecordError(DatabaseError):
    """Raised when a unique constraint (USN or email) is violated."""


def _dict_factory(cursor, row):
    """Convert SQLite row tuple into a dictionary keyed by column name."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def _get_sqlite_connection(sqlite_path: str):
    """Create or return an SQLite connection configured with dict rows."""
    global _MEMORY_SQLITE_CONN
    if sqlite_path == ":memory:":
        if _MEMORY_SQLITE_CONN is None:
            _MEMORY_SQLITE_CONN = sqlite3.connect(":memory:", check_same_thread=False)
            _MEMORY_SQLITE_CONN.row_factory = _dict_factory
            _MEMORY_SQLITE_CONN.execute("PRAGMA foreign_keys = ON")
        return _MEMORY_SQLITE_CONN, False

    conn = sqlite3.connect(sqlite_path, check_same_thread=False)
    conn.row_factory = _dict_factory
    conn.execute("PRAGMA foreign_keys = ON")
    return conn, True


def reset_memory_sqlite():
    """Close and reset the shared in-memory SQLite test database."""
    global _MEMORY_SQLITE_CONN
    if _MEMORY_SQLITE_CONN is not None:
        _MEMORY_SQLITE_CONN.close()
        _MEMORY_SQLITE_CONN = None


def get_connection(config=None):
    """Open a database connection based on the active Flask app configuration."""
    cfg = config or current_app.config
    engine = cfg.get("DB_ENGINE", "mysql")

    if engine == "sqlite":
        conn, should_close = _get_sqlite_connection(cfg.get("SQLITE_PATH", ":memory:"))
        return conn, "sqlite", should_close

    conn = pymysql.connect(
        host=cfg["DB_HOST"],
        port=int(cfg["DB_PORT"]),
        user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"],
        database=cfg["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        connect_timeout=5,
    )
    return conn, "mysql", True


@contextmanager
def db_cursor(config=None, commit: bool = False):
    """Context manager yielding (cursor, engine) with automatic cleanup and error mapping."""
    conn, engine, should_close = get_connection(config)
    cursor = conn.cursor()
    try:
        yield cursor, engine
        if commit:
            conn.commit()
    except (pymysql.err.IntegrityError, sqlite3.IntegrityError) as exc:
        conn.rollback()
        raise DuplicateRecordError(str(exc)) from exc
    except (pymysql.MySQLError, sqlite3.Error) as exc:
        conn.rollback()
        raise DatabaseError(str(exc)) from exc
    finally:
        cursor.close()
        if should_close:
            conn.close()


def format_query(sql: str, engine: str) -> str:
    """Translate %s placeholders to ? when running against SQLite."""
    if engine == "sqlite":
        return sql.replace("%s", "?")
    return sql


def init_db(app, max_retries: int = 10, retry_delay: float = 2.0) -> None:
    """Ensure the students table exists, retrying MySQL startup connections if needed."""
    engine = app.config.get("DB_ENGINE", "mysql")
    attempts = 1 if engine == "sqlite" else max_retries

    mysql_ddl = """
        CREATE TABLE IF NOT EXISTS students (
            id INT AUTO_INCREMENT PRIMARY KEY,
            usn VARCHAR(20) NOT NULL UNIQUE,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(120) NOT NULL UNIQUE,
            phone VARCHAR(15) NOT NULL,
            guardian_phone VARCHAR(15) NOT NULL DEFAULT '',
            department VARCHAR(20) NOT NULL,
            semester TINYINT NOT NULL,
            cgpa DECIMAL(4, 2) NOT NULL,
            attendance DECIMAL(5, 2) NOT NULL DEFAULT 85.00,
            photo_filename VARCHAR(255) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sqlite_ddl = """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usn TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            guardian_phone TEXT NOT NULL DEFAULT '',
            department TEXT NOT NULL,
            semester INTEGER NOT NULL,
            cgpa REAL NOT NULL,
            attendance REAL NOT NULL DEFAULT 85.0,
            photo_filename TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """

    mysql_attendance_ddl = """
        CREATE TABLE IF NOT EXISTS attendance_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            attendance_date DATE NOT NULL,
            status VARCHAR(10) NOT NULL,
            marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE KEY uniq_student_date (student_id, attendance_date),
            CONSTRAINT fk_attendance_student
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sqlite_attendance_ddl = """
        CREATE TABLE IF NOT EXISTS attendance_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_id, attendance_date),
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        );
    """

    mysql_notif_ddl = """
        CREATE TABLE IF NOT EXISTS notification_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            guardian_phone VARCHAR(20) NOT NULL,
            attendance_date DATE NOT NULL,
            message TEXT NOT NULL,
            provider VARCHAR(30) NOT NULL DEFAULT 'simulated',
            status VARCHAR(20) NOT NULL DEFAULT 'Sent',
            error_detail TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_notification_student
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sqlite_notif_ddl = """
        CREATE TABLE IF NOT EXISTS notification_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            guardian_phone TEXT NOT NULL,
            attendance_date TEXT NOT NULL,
            message TEXT NOT NULL,
            provider TEXT NOT NULL DEFAULT 'simulated',
            status TEXT NOT NULL DEFAULT 'Sent',
            error_detail TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        );
    """

    mysql_settings_ddl = """
        CREATE TABLE IF NOT EXISTS app_settings (
            setting_key VARCHAR(50) PRIMARY KEY,
            setting_value VARCHAR(255) NOT NULL DEFAULT '',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sqlite_settings_ddl = """
        CREATE TABLE IF NOT EXISTS app_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL DEFAULT '',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """

    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            with db_cursor(app.config, commit=True) as (cursor, active_engine):
                ddl = sqlite_ddl if active_engine == "sqlite" else mysql_ddl
                att_ddl = sqlite_attendance_ddl if active_engine == "sqlite" else mysql_attendance_ddl
                notif_ddl = sqlite_notif_ddl if active_engine == "sqlite" else mysql_notif_ddl
                settings_ddl = sqlite_settings_ddl if active_engine == "sqlite" else mysql_settings_ddl
                cursor.execute(ddl)
                _ensure_missing_columns(cursor, active_engine)
                cursor.execute(att_ddl)
                cursor.execute(notif_ddl)
                cursor.execute(settings_ddl)
            logger.info("Database schema initialized successfully (%s).", engine)
            return
        except Exception as exc:  # pragma: no cover - startup retry path
            last_error = exc
            logger.warning(
                "Database initialization attempt %d/%d failed: %s",
                attempt,
                attempts,
                exc,
            )
            if attempt < attempts:
                time.sleep(retry_delay)

    raise DatabaseError(
        f"Could not initialize database after {attempts} attempts: {last_error}"
    )


def _ensure_missing_columns(cursor, active_engine: str) -> None:
    """Safely migrate existing tables by adding new columns if absent."""
    if active_engine == "sqlite":
        cursor.execute("PRAGMA table_info(students)")
        existing = {row["name"] for row in cursor.fetchall()}
        if "guardian_phone" not in existing:
            cursor.execute("ALTER TABLE students ADD COLUMN guardian_phone TEXT NOT NULL DEFAULT ''")
            cursor.execute("UPDATE students SET guardian_phone = phone WHERE guardian_phone = ''")
        if "attendance" not in existing:
            cursor.execute("ALTER TABLE students ADD COLUMN attendance REAL NOT NULL DEFAULT 85.0")
        if "photo_filename" not in existing:
            cursor.execute("ALTER TABLE students ADD COLUMN photo_filename TEXT NULL")
        return

    cursor.execute("SHOW COLUMNS FROM students")
    existing = {row["Field"] for row in cursor.fetchall()}
    if "guardian_phone" not in existing:
        cursor.execute(
            "ALTER TABLE students ADD COLUMN guardian_phone VARCHAR(15) NOT NULL DEFAULT '' AFTER phone"
        )
        cursor.execute("UPDATE students SET guardian_phone = phone WHERE guardian_phone = ''")
    if "attendance" not in existing:
        cursor.execute(
            "ALTER TABLE students ADD COLUMN attendance DECIMAL(5, 2) NOT NULL DEFAULT 85.00 AFTER cgpa"
        )
    if "photo_filename" not in existing:
        cursor.execute(
            "ALTER TABLE students ADD COLUMN photo_filename VARCHAR(255) NULL AFTER attendance"
        )


def check_db_health(config=None) -> tuple[bool, str]:
    """Run a lightweight connectivity check against the configured database."""
    try:
        with db_cursor(config) as (cursor, _):
            cursor.execute("SELECT 1 AS ok")
            row = cursor.fetchone()
            if row and row.get("ok") == 1:
                return True, "connected"
        return False, "unexpected query result"
    except Exception as exc:
        return False, str(exc)
