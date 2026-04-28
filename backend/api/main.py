"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import logging
import sys

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, str(Path(__file__).parent.parent))

from api.routes import agents, chat, files
from core.agent_runtime import AgentRuntime
from core.agent_manager import AgentManager
from core.session_manager import SessionManager
from core.settings import AppSettings, get_settings

load_dotenv()

BASE_DIR = Path(__file__).parent.parent
_agent_manager = None
_session_manager = None
_agent_runtime = None
_settings = get_settings()


def configure_logging(settings: AppSettings) -> None:
    logging.basicConfig(
        level=getattr(logging, settings.agent_log_level.upper(), logging.INFO),
        format="%(levelname)s:%(name)s:%(message)s",
    )


def create_app(settings: AppSettings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    global _settings
    resolved_settings = settings or get_settings()
    _settings = resolved_settings
    configure_logging(resolved_settings)

    application = FastAPI(
        title=resolved_settings.app_name,
        description=resolved_settings.app_description,
        version=resolved_settings.app_version,
        lifespan=lifespan,
    )

    application.state.settings = resolved_settings
    application.state.agent_manager = get_agent_manager()
    application.state.session_manager = get_session_manager()
    application.state.agent_runtime = get_agent_runtime()

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(agents.router, prefix="/api")
    application.include_router(chat.router, prefix="/api")
    application.include_router(files.router, prefix="/api")
    register_health_routes(application)
    return application


@asynccontextmanager
async def lifespan(application: FastAPI):
    """初始化和清理全局 runtime 资源。"""
    agent_manager = application.state.agent_manager
    await agent_manager.startup()
    try:
        yield
    finally:
        await agent_manager.shutdown()


def get_agent_manager() -> AgentManager:
    """获取 Agent 管理器单例"""
    global _agent_manager
    if _agent_manager is None:
        _agent_manager = AgentManager(BASE_DIR)
    return _agent_manager


def get_session_manager() -> SessionManager:
    """获取会话管理器单例"""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager(
            timeout=_settings.session_timeout,
            session_limit=_settings.session_history_limit,
        )
    return _session_manager


def get_agent_runtime() -> AgentRuntime:
    """获取统一 Agent runtime。"""
    global _agent_runtime
    if _agent_runtime is None:
        _agent_runtime = AgentRuntime(
            agent_manager=get_agent_manager(),
            session_manager=get_session_manager(),
            base_dir=BASE_DIR,
            settings=_settings,
        )
    return _agent_runtime


def register_health_routes(application: FastAPI) -> None:
    @application.get("/")
    def root() -> dict[str, str]:
        """Service metadata."""
        settings = application.state.settings
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "status": "running",
        }

    @application.get("/health")
    def health_check() -> dict[str, int | str]:
        """Health check endpoint."""
        agent_manager = application.state.agent_manager
        session_manager = application.state.session_manager

        return {
            "status": "healthy",
            "agents_count": len(agent_manager.list_agents()),
            "active_sessions": session_manager.get_session_count(),
        }


app = create_app(_settings)


# 导出管理器获取函数供路由使用
__all__ = ["app", "create_app", "get_agent_manager", "get_session_manager", "get_agent_runtime"]
