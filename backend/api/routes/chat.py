"""Chat API routes."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.dependencies import AgentRuntimeDep, SessionManagerDep
from api.schemas.api_models import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/send", response_model=ChatResponse)
async def send_message(request: ChatRequest, agent_runtime: AgentRuntimeDep) -> ChatResponse:
    """发送消息给 Agent"""
    try:
        result = await agent_runtime.run_chat(
            agent_id=request.agent_id,
            message=request.message,
            session_id=request.session_id,
            context=request.context,
            files=request.files,
        )

        return ChatResponse(
            session_id=result.session_id,
            message=result.output_text,
            files=result.files or None,
        )

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


@router.get("/session/{session_id}/history")
async def get_session_history(
    session_id: str,
    session_manager: SessionManagerDep,
) -> dict[str, object]:
    """获取会话历史"""
    session = session_manager.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found or expired")

    return {
        "session_id": session.id,
        "agent_id": session.agent_id,
        "messages": session.messages,
        "files": session.files
    }


@router.delete("/session/{session_id}")
async def delete_session(session_id: str, session_manager: SessionManagerDep) -> dict[str, str]:
    """删除会话"""
    await session_manager.delete_session(session_id)

    return {"status": "success", "message": "Session deleted"}
