import aiosqlite
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DB_DIR / "chatroom.db"


async def get_db() -> aiosqlite.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db() -> None:
    db = await get_db()
    try:
        # Create tables in dependency order (groups before messages)
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                nickname    VARCHAR(50)  NOT NULL UNIQUE,
                email       VARCHAR(100) NOT NULL UNIQUE,
                password_hash TEXT       NOT NULL,
                created_at  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chat_groups (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        VARCHAR(50) NOT NULL,
                creator_id  INTEGER NOT NULL,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (creator_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS group_members (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id    INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                joined_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES chat_groups(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id)  REFERENCES users(id),
                UNIQUE(group_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id   INTEGER  NOT NULL,
                receiver_id INTEGER,          -- NULL → public message; NOT NULL → private
                group_id    INTEGER,          -- NULL → not a group message
                content     TEXT     NOT NULL,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sender_id)   REFERENCES users(id),
                FOREIGN KEY (receiver_id) REFERENCES users(id),
                FOREIGN KEY (group_id)    REFERENCES chat_groups(id)
            );

            CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at);
            CREATE INDEX IF NOT EXISTS idx_messages_sender    ON messages(sender_id);
            CREATE INDEX IF NOT EXISTS idx_messages_receiver  ON messages(receiver_id);
            CREATE INDEX IF NOT EXISTS idx_messages_group     ON messages(group_id);
            CREATE INDEX IF NOT EXISTS idx_group_members_group ON group_members(group_id);
            CREATE INDEX IF NOT EXISTS idx_group_members_user  ON group_members(user_id);
        """)
        await db.commit()

        # Migrate existing database: add group_id column if it doesn't exist
        cursor = await db.execute("PRAGMA table_info(messages)")
        columns = await cursor.fetchall()
        col_names = [c["name"] for c in columns]
        if "group_id" not in col_names:
            await db.execute("ALTER TABLE messages ADD COLUMN group_id INTEGER REFERENCES chat_groups(id)")
            await db.commit()
    finally:
        await db.close()


# ─── User queries ────────────────────────────────────────────────────────────

async def create_user(db: aiosqlite.Connection, nickname: str, email: str, password_hash: str) -> int:
    cursor = await db.execute(
        "INSERT INTO users (nickname, email, password_hash) VALUES (?, ?, ?)",
        (nickname, email, password_hash),
    )
    await db.commit()
    return cursor.lastrowid


async def get_user_by_id(db: aiosqlite.Connection, user_id: int) -> dict | None:
    cursor = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_user_by_email(db: aiosqlite.Connection, email: str) -> dict | None:
    cursor = await db.execute("SELECT * FROM users WHERE email = ?", (email,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_user_by_nickname(db: aiosqlite.Connection, nickname: str) -> dict | None:
    cursor = await db.execute("SELECT * FROM users WHERE nickname = ?", (nickname,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_all_users(db: aiosqlite.Connection) -> list[dict]:
    cursor = await db.execute("SELECT id, nickname, created_at FROM users ORDER BY id")
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


# ─── Message queries ─────────────────────────────────────────────────────────

def _fmt_msg(row: dict) -> dict:
    """Convert SQLite timestamp to ISO 8601 with UTC marker for JS compatibility."""
    if row.get("created_at") and isinstance(row["created_at"], str):
        row["created_at"] = row["created_at"].replace(" ", "T") + "Z"
    return row

async def save_message(
    db: aiosqlite.Connection, sender_id: int, content: str,
    receiver_id: int | None = None, group_id: int | None = None,
) -> int:
    cursor = await db.execute(
        "INSERT INTO messages (sender_id, receiver_id, group_id, content) VALUES (?, ?, ?, ?)",
        (sender_id, receiver_id, group_id, content),
    )
    await db.commit()
    return cursor.lastrowid


async def get_message_by_id(db: aiosqlite.Connection, msg_id: int) -> dict | None:
    cursor = await db.execute(
        """SELECT m.id, m.sender_id, u.nickname AS sender_nickname,
                  m.receiver_id, m.group_id, m.content, m.created_at
           FROM messages m
           JOIN users u ON u.id = m.sender_id
           WHERE m.id = ?""",
        (msg_id,),
    )
    row = await cursor.fetchone()
    return _fmt_msg(dict(row)) if row else None


async def get_recent_public_messages(db: aiosqlite.Connection, limit: int = 50) -> list[dict]:
    cursor = await db.execute(
        """SELECT m.id, m.sender_id, u.nickname AS sender_nickname,
                  m.receiver_id, m.group_id, m.content, m.created_at
           FROM messages m
           JOIN users u ON u.id = m.sender_id
           WHERE m.receiver_id IS NULL AND m.group_id IS NULL
           ORDER BY m.created_at DESC
           LIMIT ?""",
        (limit,),
    )
    rows = await cursor.fetchall()
    return [_fmt_msg(dict(r)) for r in reversed(rows)]


async def get_user_recent_private_messages(db: aiosqlite.Connection, user_id: int, limit: int = 20) -> list[dict]:
    cursor = await db.execute(
        """SELECT m.id, m.sender_id, u.nickname AS sender_nickname,
                  m.receiver_id, m.group_id, m.content, m.created_at
           FROM messages m
           JOIN users u ON u.id = m.sender_id
           WHERE m.receiver_id = ? OR m.sender_id = ?
           ORDER BY m.created_at DESC
           LIMIT ?""",
        (user_id, user_id, limit),
    )
    rows = await cursor.fetchall()
    return [_fmt_msg(dict(r)) for r in reversed(rows)]


async def search_messages(
    db: aiosqlite.Connection,
    *,
    user_id: int,
    sender_id: int | None = None,
    keyword: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    limit: int = 200,
) -> list[dict]:
    query = """SELECT m.id, m.sender_id, u.nickname AS sender_nickname,
                      m.receiver_id, m.group_id, m.content, m.created_at
               FROM messages m
               JOIN users u ON u.id = m.sender_id
               WHERE ((m.receiver_id IS NULL AND m.group_id IS NULL)
                     OR m.receiver_id = ?
                     OR m.sender_id = ?
                     OR (m.group_id IS NOT NULL
                         AND m.group_id IN (SELECT group_id FROM group_members WHERE user_id = ?)))"""
    params: list = [user_id, user_id, user_id]

    if sender_id is not None:
        query += " AND m.sender_id = ?"
        params.append(sender_id)
    if keyword:
        query += " AND m.content LIKE ?"
        params.append(f"%{keyword}%")
    if start_time:
        query += " AND m.created_at >= ?"
        params.append(start_time)
    if end_time:
        query += " AND m.created_at <= ?"
        params.append(end_time)

    query += " ORDER BY m.created_at DESC LIMIT ?"
    params.append(limit)
    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()
    return [_fmt_msg(dict(r)) for r in reversed(rows)]


# ─── Group queries ─────────────────────────────────────────────────────────────

async def create_group(db: aiosqlite.Connection, name: str, creator_id: int) -> int:
    cursor = await db.execute(
        "INSERT INTO chat_groups (name, creator_id) VALUES (?, ?)",
        (name, creator_id),
    )
    await db.commit()
    return cursor.lastrowid


async def add_group_member(db: aiosqlite.Connection, group_id: int, user_id: int) -> None:
    await db.execute(
        "INSERT OR IGNORE INTO group_members (group_id, user_id) VALUES (?, ?)",
        (group_id, user_id),
    )
    await db.commit()


async def get_group_by_id(db: aiosqlite.Connection, group_id: int) -> dict | None:
    cursor = await db.execute("SELECT * FROM chat_groups WHERE id = ?", (group_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_user_groups(db: aiosqlite.Connection, user_id: int) -> list[dict]:
    cursor = await db.execute(
        """SELECT g.id, g.name, g.creator_id, g.created_at
           FROM chat_groups g
           JOIN group_members gm ON gm.group_id = g.id
           WHERE gm.user_id = ?
           ORDER BY g.name""",
        (user_id,),
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_group_members(db: aiosqlite.Connection, group_id: int) -> list[dict]:
    cursor = await db.execute(
        """SELECT u.id, u.nickname
           FROM group_members gm
           JOIN users u ON u.id = gm.user_id
           WHERE gm.group_id = ?
           ORDER BY u.nickname""",
        (group_id,),
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def is_group_member(db: aiosqlite.Connection, group_id: int, user_id: int) -> bool:
    cursor = await db.execute(
        "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
        (group_id, user_id),
    )
    row = await cursor.fetchone()
    return row is not None


async def get_recent_group_messages(db: aiosqlite.Connection, group_id: int, limit: int = 50) -> list[dict]:
    cursor = await db.execute(
        """SELECT m.id, m.sender_id, u.nickname AS sender_nickname,
                  m.receiver_id, m.group_id, m.content, m.created_at
           FROM messages m
           JOIN users u ON u.id = m.sender_id
           WHERE m.group_id = ?
           ORDER BY m.created_at DESC
           LIMIT ?""",
        (group_id, limit),
    )
    rows = await cursor.fetchall()
    return [_fmt_msg(dict(r)) for r in reversed(rows)]


async def get_unread_private_messages(db: aiosqlite.Connection, user_id: int, since: str | None = None) -> list[dict]:
    query = """SELECT m.id, m.sender_id, u.nickname AS sender_nickname,
                      m.receiver_id, m.group_id, m.content, m.created_at
               FROM messages m
               JOIN users u ON u.id = m.sender_id
               WHERE m.receiver_id = ?"""
    params: list = [user_id]
    if since:
        query += " AND m.created_at > ?"
        params.append(since)
    query += " ORDER BY m.created_at ASC"
    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]
