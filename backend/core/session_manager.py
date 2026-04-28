"""会话管理器 - 管理业务会话元数据和 SDK Session 对象。"""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from agents.memory import SQLiteSession, SessionSettings

from .runtime_context import SessionFile


class Session:
    """业务层会话对象，包装 SDK session 和界面元数据。"""

    def __init__(
        self,
        session_id: str,
        agent_id: str,
        sdk_session: SQLiteSession,
    ):
        self.id = session_id
        self.agent_id = agent_id
        self.sdk_session = sdk_session
        self.created_at = datetime.now()
        self.last_active = datetime.now()
        self.messages: list[dict[str, Any]] = []
        self.context: dict[str, Any] = {}
        self.files: list[str] = []

    def touch(self) -> None:
        self.last_active = datetime.now()

    def add_message(self, role: str, content: str) -> None:
        """记录用于 UI 展示的消息历史。"""
        self.messages.append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat(),
            }
        )
        self.touch()

    def add_file(self, file_path: str) -> None:
        """将文件绑定到业务会话。"""
        if file_path not in self.files:
            self.files.append(file_path)
        self.touch()

    def session_files(self) -> list[SessionFile]:
        """返回结构化的会话文件清单。"""
        return [
            SessionFile(name=Path(file_path).name, path=file_path)
            for file_path in self.files
        ]

    def get_context(self) -> dict[str, Any]:
        """返回当前会话的简要上下文。"""
        return {
            "session_id": self.id,
            "agent_id": self.agent_id,
            "messages": self.messages[-10:],
            "files": self.files,
            **self.context,
        }

    def update_context(self, context: dict[str, Any] | None) -> None:
        """更新会话级元数据。"""
        if not context:
            return
        self.context.update(context)
        self.touch()

    def is_expired(self, timeout: int = 3600) -> bool:
        """检查会话是否过期。"""
        return (datetime.now() - self.last_active).seconds > timeout

    async def clear(self) -> None:
        """清理 SDK session 和业务元数据。"""
        await self.sdk_session.clear_session()
        self.sdk_session.close()
        self.messages.clear()
        self.context.clear()
        self.files.clear()


class SessionManager:
    """会话管理器，负责业务会话与 SQLite-backed SDK session。"""

    def __init__(
        self,
        timeout: int = 3600,
        session_db_path: str | Path | None = None,
        session_limit: int | None = 20,
    ):
        self.sessions: dict[str, Session] = {}
        self.timeout = timeout
        self.session_limit = session_limit
        db_path = Path(session_db_path) if session_db_path else Path(__file__).parent.parent / "data" / "sessions.sqlite3"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.session_db_path = db_path

    def _create_sdk_session(self, session_id: str) -> SQLiteSession:
        settings = SessionSettings(limit=self.session_limit)
        return SQLiteSession(
            session_id=session_id,
            db_path=str(self.session_db_path),
            session_settings=settings,
        )

    def create_session(self, agent_id: str) -> Session:
        """创建新的业务会话和对应 SDK session。"""
        session_id = str(uuid.uuid4())
        session = Session(session_id, agent_id, self._create_sdk_session(session_id))
        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Session | None:
        """获取会话，如果已过期则回收。"""
        session = self.sessions.get(session_id)
        if session and not session.is_expired(self.timeout):
            session.touch()
            return session
        if session:
            self.sessions.pop(session_id, None)
            session.sdk_session.close()
        return None

    def get_or_create(self, session_id: str | None, agent_id: str) -> Session:
        """按需复用或创建会话。"""
        if session_id:
            session = self.get_session(session_id)
            if session and session.agent_id == agent_id:
                return session
        return self.create_session(agent_id)

    async def delete_session(self, session_id: str) -> None:
        """删除会话并清理持久化历史。"""
        session = self.sessions.pop(session_id, None)
        if session:
            await session.clear()

    async def cleanup_expired(self) -> None:
        """清理过期会话。"""
        expired = [
            sid for sid, session in self.sessions.items()
            if session.is_expired(self.timeout)
        ]
        for sid in expired:
            await self.delete_session(sid)

    def get_session_count(self) -> int:
        """获取活跃会话数。"""
        return len(self.sessions)
