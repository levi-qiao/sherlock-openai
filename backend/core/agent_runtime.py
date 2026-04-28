"""High-level runtime facade around the OpenAI Agents SDK."""
from __future__ import annotations

from dataclasses import dataclass
import importlib
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Any

from agents import RunConfig, RunHooks, Runner
from agents.run_context import RunContextWrapper
from agents.sandbox import Manifest, SandboxRunConfig

from .runtime_context import AgentRuntimeContext
from .session_manager import SessionManager
from .settings import AppSettings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class AgentRunResult:
    """Normalized result returned to the API layer."""

    session_id: str
    output_text: str
    files: list[str]


class RuntimeLoggingHooks(RunHooks[AgentRuntimeContext]):
    """Log SDK lifecycle events that are otherwise invisible in HTTP access logs."""

    async def on_llm_start(
        self,
        context: RunContextWrapper[AgentRuntimeContext],
        agent: Any,
        system_prompt: str | None,
        input_items: list[Any],
    ) -> None:
        runtime = context.context
        logger.info(
            "agent.llm.start session_id=%s agent=%s input_items=%s prompt_chars=%s",
            getattr(runtime, "session_id", None),
            getattr(agent, "name", None),
            len(input_items),
            len(system_prompt or ""),
        )

    async def on_llm_end(
        self,
        context: RunContextWrapper[AgentRuntimeContext],
        agent: Any,
        response: Any,
    ) -> None:
        runtime = context.context
        logger.info(
            "agent.llm.end session_id=%s agent=%s response_type=%s",
            getattr(runtime, "session_id", None),
            getattr(agent, "name", None),
            type(response).__name__,
        )

    async def on_tool_start(
        self,
        context: RunContextWrapper[AgentRuntimeContext],
        agent: Any,
        tool: Any,
    ) -> None:
        runtime = context.context
        logger.info(
            "agent.tool.start session_id=%s agent=%s tool=%s call_id=%s args=%s",
            getattr(runtime, "session_id", None),
            getattr(agent, "name", None),
            getattr(tool, "name", getattr(tool, "tool_name", None)),
            getattr(context, "tool_call_id", None),
            getattr(context, "tool_arguments", None),
        )

    async def on_tool_end(
        self,
        context: RunContextWrapper[AgentRuntimeContext],
        agent: Any,
        tool: Any,
        result: str,
    ) -> None:
        runtime = context.context
        logger.info(
            "agent.tool.end session_id=%s agent=%s tool=%s result_chars=%s result_preview=%r",
            getattr(runtime, "session_id", None),
            getattr(agent, "name", None),
            getattr(tool, "name", getattr(tool, "tool_name", None)),
            len(result or ""),
            (result or "")[:500],
        )

    async def on_handoff(
        self,
        context: RunContextWrapper[AgentRuntimeContext],
        from_agent: Any,
        to_agent: Any,
    ) -> None:
        runtime = context.context
        logger.info(
            "agent.handoff session_id=%s from_agent=%s to_agent=%s",
            getattr(runtime, "session_id", None),
            getattr(from_agent, "name", None),
            getattr(to_agent, "name", None),
        )

    async def on_agent_end(
        self,
        context: Any,
        agent: Any,
        output: Any,
    ) -> None:
        runtime = context.context
        output_text = output if isinstance(output, str) else str(output)
        logger.info(
            "agent.end session_id=%s agent=%s output_chars=%s output_preview=%r",
            getattr(runtime, "session_id", None),
            getattr(agent, "name", None),
            len(output_text),
            output_text[:500],
        )


class AgentRuntime:
    """Bridge HTTP requests to SDK-native runner/session execution."""

    def __init__(
        self,
        agent_manager: Any,
        session_manager: SessionManager,
        base_dir: Path,
        settings: AppSettings | None = None,
    ):
        self.agent_manager = agent_manager
        self.session_manager = session_manager
        self.base_dir = base_dir
        self.settings = settings or get_settings()
        self.workspace_root = base_dir.parent
        self.uploads_root = base_dir / "uploads"
        self.outputs_root = base_dir / "outputs"
        self.sandboxes_root = self.settings.resolved_sandbox_root() or (
            Path(tempfile.gettempdir()) / "openai-agents-sandboxes"
        )

    async def run_chat(
        self,
        *,
        agent_id: str,
        message: str,
        session_id: str | None,
        context: dict[str, Any] | None = None,
        files: list[str] | None = None,
    ) -> AgentRunResult:
        """Execute a chat turn using SDK session persistence."""
        session = self.session_manager.get_or_create(session_id, agent_id)
        session.update_context(context)

        for file_path in self._collect_request_files(files=files, context=context):
            session.add_file(file_path)

        runtime_context = AgentRuntimeContext(
            session_id=session.id,
            agent_id=agent_id,
            workspace_root=self.workspace_root,
            uploads_root=self.uploads_root,
            outputs_root=self.outputs_root,
            request_context=session.context,
            session_files=session.session_files(),
        )

        agent = self.agent_manager.get_agent_instance(agent_id)
        run_config = self.agent_manager.create_run_config(
            agent_id=agent_id,
            session_id=session.id,
            request_context=runtime_context,
        )
        sandbox_root = None
        if self._is_sandbox_agent(agent):
            sandbox_root = self._prepare_sandbox_workspace(session)
            run_config.sandbox = SandboxRunConfig(
                client=self._create_sandbox_client(),
                manifest=Manifest(root=str(sandbox_root)),
            )

        run_message = self._build_sandbox_message(message, session, sandbox_root)
        session.add_message("user", message)
        logger.info(
            "agent.run.start agent_id=%s session_id=%s sandbox=%s message_chars=%s context_keys=%s files=%s",
            agent_id,
            session.id,
            bool(sandbox_root),
            len(message or ""),
            sorted((context or {}).keys()),
            [Path(file_path).name for file_path in session.files],
        )
        try:
            result = await Runner.run(
                agent,
                run_message,
                context=runtime_context,
                session=session.sdk_session,
                run_config=run_config,
                hooks=RuntimeLoggingHooks(),
            )
        except Exception:
            logger.exception(
                "agent.run.error agent_id=%s session_id=%s",
                agent_id,
                session.id,
            )
            raise

        output_text = result.final_output if hasattr(result, "final_output") else str(result)
        session.add_message("assistant", output_text)

        for file_path in runtime_context.generated_files:
            session.add_file(file_path)
        if sandbox_root:
            for file_path in self._collect_sandbox_outputs(sandbox_root):
                session.add_file(file_path)

        files_out = self._collect_generated_files(session, runtime_context)
        logger.info(
            "agent.run.end agent_id=%s session_id=%s output_chars=%s generated_files=%s",
            agent_id,
            session.id,
            len(output_text or ""),
            files_out,
        )
        return AgentRunResult(
            session_id=session.id,
            output_text=output_text,
            files=files_out,
        )

    def _collect_request_files(
        self,
        *,
        files: list[str] | None,
        context: dict[str, Any] | None,
    ) -> list[str]:
        """兼容旧前端，把显式 files 和 context 中的文件路径统一收集起来。"""
        collected: list[str] = []
        for file_path in files or []:
            if file_path not in collected:
                collected.append(file_path)

        for value in (context or {}).values():
            if not isinstance(value, str):
                continue
            candidate = Path(value)
            if candidate.exists() and candidate.is_file():
                resolved = str(candidate.expanduser().resolve())
                if resolved not in collected:
                    collected.append(resolved)
        return collected

    def _is_sandbox_agent(self, agent: Any) -> bool:
        return agent.__class__.__name__ == "SandboxAgent"

    def _create_sandbox_client(self):
        try:
            sandboxes = importlib.import_module("agents.sandbox.sandboxes")
            return sandboxes.UnixLocalSandboxClient()
        except (AttributeError, ImportError):
            sandboxes = importlib.import_module("agents.sandbox.sandboxes")
            docker_client = getattr(sandboxes, "DockerSandboxClient", None)
            if docker_client is None:
                raise RuntimeError("No supported sandbox backend is available")
            return docker_client()

    def _prepare_sandbox_workspace(self, session: Any) -> Path:
        """Create a local sandbox workspace with session files staged under inputs/."""
        sandbox_root = self.sandboxes_root / session.id
        inputs_dir = sandbox_root / "inputs"
        outputs_dir = sandbox_root / "outputs"
        inputs_dir.mkdir(parents=True, exist_ok=True)
        outputs_dir.mkdir(parents=True, exist_ok=True)

        for file_path in session.files:
            source = Path(file_path).expanduser().resolve()
            if not source.exists() or not source.is_file():
                continue
            target = inputs_dir / source.name
            if source.resolve() == target.resolve():
                continue
            shutil.copy2(source, target)

        return sandbox_root

    def _build_sandbox_message(self, message: str, session: Any, sandbox_root: Path | None) -> str:
        if not sandbox_root:
            return message

        input_files = sorted((sandbox_root / "inputs").glob("*"))
        file_lines = [f"- inputs/{path.name}" for path in input_files if path.is_file()]
        files_text = "\n".join(file_lines) if file_lines else "- 暂无上传文件"

        return (
            f"{message}\n\n"
            "沙箱工作区说明：\n"
            "- 当前工作目录就是可操作沙箱工作区。\n"
            "- 用户上传文件已放在 inputs/ 目录，不要把大文件全文读入模型上下文；需要处理时请写脚本按需读取。\n"
            "- 生成给用户下载的文件必须写入 outputs/ 目录。\n"
            "- 如果任务匹配某个 skill，请先阅读对应 SKILL.md，再按 skill 写脚本/校验产物。\n"
            "- 不要创建 venv，也不要把依赖安装到项目 .venv；优先使用当前环境已有依赖。\n"
            "- 复杂脚本请用 heredoc 写入 .py 文件后执行，不要用 python -c 或 echo 拼接多行 Python。\n\n"
            f"当前可用输入文件：\n{files_text}"
        )

    def _collect_sandbox_outputs(self, sandbox_root: Path) -> list[str]:
        outputs_dir = sandbox_root / "outputs"
        if not outputs_dir.exists():
            return []

        self.outputs_root.mkdir(parents=True, exist_ok=True)
        copied: list[str] = []
        for source in outputs_dir.rglob("*"):
            if not source.is_file():
                continue
            target = self.outputs_root / source.name
            if target.exists():
                target = self.outputs_root / f"{source.stem}-{source.stat().st_mtime_ns}{source.suffix}"
            shutil.copy2(source, target)
            copied.append(str(target.resolve()))
        return copied

    def _collect_generated_files(
        self,
        session: Any,
        runtime_context: AgentRuntimeContext | None = None,
    ) -> list[str]:
        """Return generated files inside outputs for download rendering."""
        output_dir = self.outputs_root
        if not output_dir.exists():
            return []

        generated_files: list[str] = []
        candidate_files = list(session.files)
        if runtime_context:
            candidate_files.extend(runtime_context.generated_files)

        for file_path in candidate_files:
            path = Path(file_path)
            resolved = path.expanduser().resolve()
            if resolved.parent == output_dir.resolve():
                if resolved.name not in generated_files:
                    generated_files.append(resolved.name)
        return generated_files
