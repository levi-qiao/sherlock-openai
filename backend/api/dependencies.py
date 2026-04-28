"""FastAPI dependency helpers."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from core.agent_manager import AgentManager
from core.agent_runtime import AgentRuntime
from core.session_manager import SessionManager
from core.settings import AppSettings


def get_settings(request: Request) -> AppSettings:
    return request.app.state.settings


def get_agent_manager(request: Request) -> AgentManager:
    return request.app.state.agent_manager


def get_session_manager(request: Request) -> SessionManager:
    return request.app.state.session_manager


def get_agent_runtime(request: Request) -> AgentRuntime:
    return request.app.state.agent_runtime


SettingsDep = Annotated[AppSettings, Depends(get_settings)]
AgentManagerDep = Annotated[AgentManager, Depends(get_agent_manager)]
SessionManagerDep = Annotated[SessionManager, Depends(get_session_manager)]
AgentRuntimeDep = Annotated[AgentRuntime, Depends(get_agent_runtime)]
