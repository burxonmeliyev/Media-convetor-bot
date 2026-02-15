import aiosqlite
from datetime import datetime, timedelta
from typing import Optional
from config import DB_PATH
from .models import User, ConversionLog


class Database:
    def __init__(self):
        self.db_path = str(DB_PATH)
        self._conn: Optional[aiosqlite.Connection] = None

    async def init(self):
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._create_tables()

    async def _create_tables(self):
        await self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT DEFAULT '',
                language TEXT DEFAULT 'uz',
                is_blocked INTEGER DEFAULT 0,
                is_premium INTEGER DEFAULT 0,
                created_at TEXT DEFAULT '',
                last_active TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS conversion_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                source_format TEXT DEFAULT '',
                target_format TEXT DEFAULT '',
                file_size INTEGER DEFAULT 0,
                conversion_type TEXT DEFAULT '',
                created_at TEXT DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_logs_user ON conversion_logs(user_id);
            CREATE INDEX IF NOT EXISTS idx_logs_date ON conversion_logs(created_at);
        """)
        await self._conn.commit()

    async def close(self):
        if self._conn:
            await self._conn.close()

    # ─── User methods ────────────────────────────────────────
    async def add_user(self, user_id: int, username: str = None, full_name: str = ""):
        now = datetime.now().isoformat()
        await self._conn.execute(
            """INSERT OR IGNORE INTO users (user_id, username, full_name, created_at, last_active)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, username, full_name, now, now),
        )
        await self._conn.commit()

    async def get_user(self, user_id: int) -> Optional[User]:
        cursor = await self._conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        return User(**dict(row))

    async def update_last_active(self, user_id: int):
        await self._conn.execute(
            "UPDATE users SET last_active = ? WHERE user_id = ?",
            (datetime.now().isoformat(), user_id),
        )
        await self._conn.commit()

    async def set_language(self, user_id: int, lang: str):
        await self._conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (lang, user_id))
        await self._conn.commit()

    async def set_blocked(self, user_id: int, blocked: bool):
        await self._conn.execute(
            "UPDATE users SET is_blocked = ? WHERE user_id = ?", (int(blocked), user_id)
        )
        await self._conn.commit()

    async def set_premium(self, user_id: int, premium: bool):
        await self._conn.execute(
            "UPDATE users SET is_premium = ? WHERE user_id = ?", (int(premium), user_id)
        )
        await self._conn.commit()

    async def get_all_users(self) -> list[User]:
        cursor = await self._conn.execute("SELECT * FROM users ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        return [User(**dict(r)) for r in rows]

    async def get_active_users(self) -> list[User]:
        cursor = await self._conn.execute(
            "SELECT * FROM users WHERE is_blocked = 0 ORDER BY last_active DESC"
        )
        rows = await cursor.fetchall()
        return [User(**dict(r)) for r in rows]

    async def get_premium_users(self) -> list[User]:
        cursor = await self._conn.execute(
            "SELECT * FROM users WHERE is_premium = 1 AND is_blocked = 0"
        )
        rows = await cursor.fetchall()
        return [User(**dict(r)) for r in rows]

    async def get_total_users_count(self) -> int:
        cursor = await self._conn.execute("SELECT COUNT(*) FROM users")
        row = await cursor.fetchone()
        return row[0]

    async def get_today_users_count(self) -> int:
        today = datetime.now().date().isoformat()
        cursor = await self._conn.execute(
            "SELECT COUNT(*) FROM users WHERE created_at LIKE ?", (f"{today}%",)
        )
        row = await cursor.fetchone()
        return row[0]

    async def get_blocked_users_count(self) -> int:
        cursor = await self._conn.execute("SELECT COUNT(*) FROM users WHERE is_blocked = 1")
        row = await cursor.fetchone()
        return row[0]

    async def get_premium_users_count(self) -> int:
        cursor = await self._conn.execute("SELECT COUNT(*) FROM users WHERE is_premium = 1")
        row = await cursor.fetchone()
        return row[0]

    async def search_user(self, query: str) -> list[User]:
        cursor = await self._conn.execute(
            "SELECT * FROM users WHERE user_id = ? OR username LIKE ? OR full_name LIKE ?",
            (int(query) if query.isdigit() else 0, f"%{query}%", f"%{query}%"),
        )
        rows = await cursor.fetchall()
        return [User(**dict(r)) for r in rows]

    # ─── Conversion log methods ──────────────────────────────
    async def log_conversion(
        self, user_id: int, source_format: str, target_format: str,
        file_size: int, conversion_type: str
    ):
        await self._conn.execute(
            """INSERT INTO conversion_logs (user_id, source_format, target_format, file_size, conversion_type, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, source_format, target_format, file_size, conversion_type, datetime.now().isoformat()),
        )
        await self._conn.commit()

    async def get_total_conversions(self) -> int:
        cursor = await self._conn.execute("SELECT COUNT(*) FROM conversion_logs")
        row = await cursor.fetchone()
        return row[0]

    async def get_today_conversions(self) -> int:
        today = datetime.now().date().isoformat()
        cursor = await self._conn.execute(
            "SELECT COUNT(*) FROM conversion_logs WHERE created_at LIKE ?", (f"{today}%",)
        )
        row = await cursor.fetchone()
        return row[0]

    async def get_popular_formats(self, limit: int = 5) -> list[tuple]:
        cursor = await self._conn.execute(
            """SELECT target_format, COUNT(*) as cnt FROM conversion_logs
               GROUP BY target_format ORDER BY cnt DESC LIMIT ?""",
            (limit,),
        )
        rows = await cursor.fetchall()
        return [(r[0], r[1]) for r in rows]

    async def get_conversion_stats_by_type(self) -> dict:
        cursor = await self._conn.execute(
            """SELECT conversion_type, COUNT(*) as cnt FROM conversion_logs
               GROUP BY conversion_type ORDER BY cnt DESC"""
        )
        rows = await cursor.fetchall()
        return {r[0]: r[1] for r in rows}

    async def get_user_conversions_count(self, user_id: int) -> int:
        cursor = await self._conn.execute(
            "SELECT COUNT(*) FROM conversion_logs WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return row[0]
