import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "chat.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def save_message(channel: str, username: str, content: str) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO messages (channel, username, content) VALUES (?, ?, ?)",
            (channel, username, content),
        )
        await db.commit()
        msg_id = cursor.lastrowid
        row = await db.execute_fetchall(
            "SELECT id, channel, username, content, created_at FROM messages WHERE id = ?",
            (msg_id,),
        )
        r = row[0]
        return {
            "id": r[0],
            "channel": r[1],
            "username": r[2],
            "content": r[3],
            "created_at": r[4],
        }


async def get_messages(channel: str, limit: int = 50) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        rows = await db.execute_fetchall(
            "SELECT id, channel, username, content, created_at FROM messages WHERE channel = ? ORDER BY id DESC LIMIT ?",
            (channel, limit),
        )
        return [
            {
                "id": r[0],
                "channel": r[1],
                "username": r[2],
                "content": r[3],
                "created_at": r[4],
            }
            for r in reversed(rows)
        ]
