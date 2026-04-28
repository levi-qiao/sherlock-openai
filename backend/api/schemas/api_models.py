"""Pydantic models exposed by the HTTP API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """聊天请求"""

    agent_id: str = Field(description="Agent ID")
    message: str = Field(description="用户消息")
    session_id: str | None = Field(default=None, description="会话 ID")
    context: dict[str, Any] | None = Field(default=None, description="额外上下文（如表单数据）")
    files: list[str] | None = Field(default=None, description="附件文件路径列表")


class ChatResponse(BaseModel):
    """聊天响应"""

    session_id: str = Field(description="会话 ID")
    message: str = Field(description="Agent 回复")
    files: list[str] | None = Field(default=None, description="生成的文件列表")


class AgentInfo(BaseModel):
    """Agent 基本信息"""
    id: str
    name: str
    description: str


class AgentDetail(BaseModel):
    """Agent 详细信息"""

    id: str
    name: str
    description: str
    ui: dict[str, Any]


class FileUploadResponse(BaseModel):
    """文件上传响应"""
    file_path: str
    file_name: str
    file_size: int


class ErrorResponse(BaseModel):
    """错误响应"""

    error: str
    detail: str | None = None
