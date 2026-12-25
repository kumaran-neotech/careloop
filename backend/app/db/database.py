import sqlite3
from pathlib import Path


class ConversationRepository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL REFERENCES conversations(id),
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    extracted_json TEXT,
                    urgent_review INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id, created_at);
                """
            )

    def create_conversation(self, conversation_id: str, created_at: str) -> dict:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO conversations (id, created_at) VALUES (?, ?)",
                (conversation_id, created_at),
            )
        return {"id": conversation_id, "created_at": created_at}

    def get_conversation(self, conversation_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, created_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
        return dict(row) if row else None

    def add_message(self, message: dict) -> dict:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO messages
                (id, conversation_id, role, content, created_at, extracted_json, urgent_review)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    message["id"], message["conversation_id"], message["role"],
                    message["content"], message["created_at"],
                    message.get("extracted_json"), int(message.get("urgent_review", False)),
                ),
            )
        return message

    def list_messages(self, conversation_id: str) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, conversation_id, role, content, created_at,
                extracted_json, urgent_review FROM messages
                WHERE conversation_id = ? ORDER BY created_at, id""",
                (conversation_id,),
            ).fetchall()
        return [dict(row) for row in rows]
