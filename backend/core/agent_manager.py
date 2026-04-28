"""Agent 管理器 - 负责 Agent 的创建、配置和生命周期管理"""
from __future__ import annotations

import importlib
import logging
from pathlib import Path
from typing import Any

from agents import Agent, ModelSettings, RunConfig, handoff
from agents.memory import SessionSettings
from agents.mcp import MCPServerManager, MCPServerSse, MCPServerStdio, MCPServerStreamableHttp
from agents.sandbox import Manifest, SandboxAgent
from agents.sandbox.capabilities import Shell, Skills
from agents.sandbox.entries import LocalDir

from .runtime_context import AgentRuntimeContext
from .config_loader import ConfigLoader
from .model_factory import ModelFactory
from .tool_loader import ToolLoader

logger = logging.getLogger(__name__)


class AgentManager:
    """Agent 管理器"""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.config_loader = ConfigLoader(base_dir)
        self.tool_loader = ToolLoader(base_dir / 'tools')

        # 加载模型配置
        models_config = self.config_loader.load_models_config()
        self.model_factory = ModelFactory(models_config)

        # Skills 目录
        self.skills_dir = base_dir / '.agents' / 'skills'
        self.skills_dir.mkdir(parents=True, exist_ok=True)

        # Agent 实例缓存
        self.agents: dict[str, dict[str, Any]] = {}
        self.mcp_managers: dict[str, MCPServerManager] = {}

    async def startup(self):
        """连接所有配置好的 MCP server。"""
        for agent_id in self.config_loader.list_agent_ids():
            config = self.config_loader.load_agent_config(agent_id)
            server_configs = config.get('agent', {}).get('mcp_servers', [])
            if not server_configs or agent_id in self.mcp_managers:
                continue

            manager = MCPServerManager(
                self._build_mcp_servers(server_configs),
                strict=False,
                drop_failed_servers=True,
                connect_in_parallel=True,
            )
            await manager.__aenter__()
            self.mcp_managers[agent_id] = manager

    async def shutdown(self):
        """清理 MCP managers。"""
        for manager in self.mcp_managers.values():
            await manager.__aexit__(None, None, None)
        self.mcp_managers.clear()

    def load_agent(self, agent_id: str, loading_stack: set[str] | None = None):
        """从 JSON 配置加载 Agent"""
        # 如果已缓存，直接返回
        if agent_id in self.agents:
            return self.agents[agent_id]

        loading_stack = loading_stack or set()
        if agent_id in loading_stack:
            raise ValueError(f"Cyclic agent dependency detected: {agent_id}")
        loading_stack.add(agent_id)

        try:
            # 加载配置
            config = self.config_loader.load_agent_config(agent_id)
            agent_config = config.get('agent', {})

            # 加载指令模板
            instructions = agent_config.get('instructions', '')
            if instructions.startswith('{{template:'):
                instructions = self.config_loader.load_template(instructions)

            # 创建模型
            model_name = agent_config.get('model', self.model_factory.default_model)
            provider = agent_config.get('provider', self.model_factory.default_provider)

            # 使用 ModelFactory 创建 LitellmModel 实例
            model = self.model_factory.create_model(provider=provider, model_name=model_name)

            tools = self._load_tools(agent_config.get('tools', []))
            tools.extend(self._load_agent_tools(agent_config.get('agent_tools', []), loading_stack))
            handoffs = self._load_handoffs(agent_config.get('handoffs', []), loading_stack)
            mcp_servers = self._get_mcp_servers(agent_id)
            model_settings = self._load_model_settings(agent_config.get('model_settings'))
            output_type = self._resolve_output_type(agent_config.get('output_type'))

            # 创建 Agent
            if agent_config.get('sandbox'):
                agent = SandboxAgent(
                    name=config['name'],
                    handoff_description=config.get('description', ''),
                    instructions=instructions,
                    model=model,
                    model_settings=model_settings,
                    tools=tools,
                    handoffs=handoffs,
                    mcp_servers=mcp_servers,
                    output_type=output_type,
                    default_manifest=Manifest(),
                    capabilities=self._load_sandbox_capabilities(agent_config),
                )
            else:
                agent = Agent(
                    name=config['name'],
                    handoff_description=config.get('description', ''),
                    instructions=instructions,
                    model=model,
                    model_settings=model_settings,
                    tools=tools,
                    handoffs=handoffs,
                    mcp_servers=mcp_servers,
                    output_type=output_type,
                )

            # 缓存 Agent
            self.agents[agent_id] = {
                'agent': agent,
                'config': config,
                'tools': tools,
                'handoffs': handoffs,
            }
            logger.info(
                "agent.loaded agent_id=%s model=%s provider=%s tools=%s handoffs=%s mcp_servers=%s sandbox_capabilities=%s",
                agent_id,
                model_name,
                provider,
                [getattr(tool, 'name', type(tool).__name__) for tool in tools],
                len(handoffs),
                len(mcp_servers),
                [type(capability).__name__ for capability in getattr(agent, 'capabilities', [])],
            )
        finally:
            loading_stack.remove(agent_id)

        return self.agents[agent_id]

    def list_agents(self) -> list[dict[str, str]]:
        """列出所有可用的 Agent"""
        return self.config_loader.list_agents()

    def get_agent_config(self, agent_id: str) -> dict[str, Any]:
        """获取 Agent 配置（包含 UI 配置）"""
        return self.config_loader.load_agent_config(agent_id)

    def get_agent_instance(self, agent_id: str):
        """获取 Agent 实例"""
        agent_data = self.load_agent(agent_id)
        return agent_data['agent']

    def reload_agent(self, agent_id: str):
        """重新加载 Agent（清除缓存）"""
        self.agents.clear()
        return self.load_agent(agent_id)

    def get_available_models(self) -> dict[str, list[dict[str, Any]]]:
        """获取所有可用的模型"""
        return self.model_factory.get_available_models()

    def create_run_config(
        self,
        *,
        agent_id: str,
        session_id: str,
        request_context: AgentRuntimeContext,
    ) -> RunConfig:
        """基于 agent 配置和 runtime profile 构造 RunConfig。"""
        config = self.get_agent_config(agent_id)
        agent_config = config.get('agent', {})
        profile_name = agent_config.get('run_config_profile') or config.get('runtime_profile')
        profile = self.config_loader.load_runtime_profile(profile_name)

        session_settings = None
        session_settings_config = profile.get('session_settings')
        if session_settings_config:
            session_settings = SessionSettings(**session_settings_config)

        model_settings = None
        model_settings_config = profile.get('model_settings')
        if model_settings_config:
            model_settings = ModelSettings(**model_settings_config)

        trace_metadata = dict(profile.get('trace_metadata', {}))
        trace_metadata.update(
            {
                'agent_id': agent_id,
                'session_id': session_id,
                'workspace_root': str(request_context.workspace_root),
                'session_file_count': str(len(request_context.session_files)),
            }
        )

        return RunConfig(
            workflow_name=profile.get('workflow_name', f"{config['name']} workflow"),
            tracing_disabled=profile.get('tracing_disabled', False),
            trace_metadata=trace_metadata,
            group_id=session_id,
            session_settings=session_settings,
            model_settings=model_settings,
            nest_handoff_history=profile.get('nest_handoff_history', False),
        )

    def _load_tools(self, tools_config):
        """加载工具（使用 function_tool 装饰器）"""
        tools = []

        for tool_config in tools_config:
            custom_tools = self.tool_loader.load_tools_from_config([tool_config])
            tools.extend(custom_tools)

        return tools

    def _load_sandbox_capabilities(self, agent_config: dict[str, Any]):
        """加载 ChatCompletions 兼容的沙箱能力，并挂载本地 skills。"""
        capabilities = [Shell()]
        sandbox_config = agent_config.get('sandbox_config', {})
        skills_enabled = sandbox_config.get('skills', True)

        skills_source = self.skills_dir / sandbox_config.get('skills_source', 'file_generate')
        if not skills_source.exists():
            skills_source = self.skills_dir

        if skills_enabled and skills_source.exists():
            capabilities.append(
                Skills(
                    from_=LocalDir(src=skills_source),
                    skills_path=sandbox_config.get('skills_path', '.agents/skills'),
                )
            )

        return capabilities

    def _load_agent_tools(self, agent_tools_config, loading_stack: set[str]):
        """把子 Agent 暴露成主 Agent 的工具。"""
        agent_tools = []
        for tool_config in agent_tools_config:
            if isinstance(tool_config, str):
                tool_config = {'agent_id': tool_config}

            child_agent_id = tool_config.get('agent_id')
            if not child_agent_id:
                continue

            child_agent = self.load_agent(child_agent_id, loading_stack)['agent']
            agent_tools.append(
                child_agent.as_tool(
                    tool_name=tool_config.get('tool_name'),
                    tool_description=tool_config.get('tool_description'),
                    max_turns=tool_config.get('max_turns'),
                    include_input_schema=tool_config.get('include_input_schema', False),
                    needs_approval=tool_config.get('needs_approval', False),
                )
            )
        return agent_tools

    def _load_handoffs(self, handoff_configs, loading_stack: set[str]):
        """从配置加载 handoff。"""
        handoff_tools = []
        for handoff_config in handoff_configs:
            if isinstance(handoff_config, str):
                handoff_config = {'agent_id': handoff_config}

            target_agent_id = handoff_config.get('agent_id')
            if not target_agent_id:
                continue

            target_agent = self.load_agent(target_agent_id, loading_stack)['agent']
            handoff_tools.append(
                handoff(
                    target_agent,
                    tool_name_override=handoff_config.get('tool_name'),
                    tool_description_override=handoff_config.get('tool_description'),
                    is_enabled=handoff_config.get('is_enabled', True),
                )
            )
        return handoff_tools

    def _load_model_settings(self, config: dict[str, Any] | None):
        """解析 agent 级模型配置。"""
        if not config:
            return ModelSettings()
        return ModelSettings(**config)

    def _resolve_output_type(self, output_type: Any):
        """支持从简单字符串或 import path 解析输出类型。"""
        if output_type in (None, '', 'text'):
            return None
        if output_type in {'str', 'string'}:
            return str
        if output_type in {'dict', 'object', 'json'}:
            return dict
        if output_type == 'list':
            return list
        if output_type in {'int', 'integer'}:
            return int
        if output_type in {'float', 'number'}:
            return float
        if output_type in {'bool', 'boolean'}:
            return bool
        if isinstance(output_type, str):
            module_name, attr_name = self._split_import_path(output_type)
            module = importlib.import_module(module_name)
            return getattr(module, attr_name)
        return output_type

    def _get_mcp_servers(self, agent_id: str):
        """返回当前 agent 已连接的 MCP servers。"""
        manager = self.mcp_managers.get(agent_id)
        if manager is None:
            return []
        return manager.active_servers

    def _build_mcp_servers(self, server_configs: list[dict[str, Any]]):
        """根据配置创建 MCP server 实例。"""
        servers = []
        for config in server_configs:
            transport = config.get('transport') or config.get('type')
            params = config.get('params', {})
            name = config.get('name')
            if transport == 'stdio':
                servers.append(MCPServerStdio(params=params, name=name))
            elif transport == 'sse':
                servers.append(MCPServerSse(params=params, name=name))
            elif transport in {'streamable_http', 'http'}:
                servers.append(MCPServerStreamableHttp(params=params, name=name))
        return servers

    def _split_import_path(self, value: str) -> tuple[str, str]:
        """把 `pkg.mod:Class` 或 `pkg.mod.Class` 解析成模块与属性。"""
        if ':' in value:
            return tuple(value.split(':', 1))
        module_name, attr_name = value.rsplit('.', 1)
        return module_name, attr_name
