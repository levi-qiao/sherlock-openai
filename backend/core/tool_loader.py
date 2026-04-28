"""工具加载器 - 动态加载和注册工具"""
import importlib
import inspect
import logging
from pathlib import Path
from typing import Dict, List, Callable, Any

from agents import (
    CodeInterpreterTool,
    FileSearchTool,
    HostedMCPTool,
    ImageGenerationTool,
    WebSearchTool,
    function_tool,
)

logger = logging.getLogger(__name__)


class ToolLoader:
    """工具加载器 - 支持动态加载 Python 函数作为工具"""

    def __init__(self, tools_dir: Path = None):
        self.tools_dir = tools_dir or Path(__file__).parent.parent / 'tools'
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        self._tool_registry: Dict[str, Callable] = {}

    def register_tool(self, name: str, func: Callable, description: str = None):
        """注册一个工具函数"""
        self._tool_registry[name] = {
            'function': func,
            'description': description or func.__doc__ or '',
            'signature': inspect.signature(func)
        }

    def load_tools_from_config(self, tool_configs: List) -> List[Dict]:
        """从配置加载工具

        Args:
            tool_configs: 工具配置列表，支持两种格式：
                1. 字符串格式: ["tools.some_module.some_tool", "tools.excel.read_excel"]
                2. 字典格式: [{"name": "tax_calculator", "module": "tools.tax"}]

        Returns:
            工具定义列表，可直接传给 Agent
        """
        tools = []

        for config in tool_configs:
            if isinstance(config, dict) and config.get('type') in {
                'file_search',
                'web_search',
                'code_interpreter',
                'image_generation',
                'hosted_mcp',
            }:
                tool = self._create_builtin_tool(config)
                if tool:
                    tools.append(tool)
                continue

            # 支持字符串格式: "tools.some_module.some_tool"
            if isinstance(config, str):
                parts = config.rsplit('.', 1)
                if len(parts) != 2:
                    print(f"Invalid tool path: {config}")
                    continue
                module_path, func_name = parts
                config = {
                    'name': func_name,
                    'module': module_path,
                    'function': func_name,
                    'type': 'function',
                }

            tool_name = config.get('name')
            module_path = config.get('module')

            if not tool_name or not module_path:
                continue

            try:
                # 动态导入模块
                module = importlib.import_module(module_path)

                # 查找工具函数（默认与工具名同名）
                func_name = config.get('function', tool_name)
                if hasattr(module, func_name):
                    func = getattr(module, func_name)
                    tools.append(self._create_tool_definition(tool_name, func, config))
                    logger.info("tool.loaded name=%s module=%s function=%s", tool_name, module_path, func_name)
                else:
                    logger.warning("tool.missing_function name=%s module=%s function=%s", tool_name, module_path, func_name)

            except Exception as e:
                logger.exception("tool.load_error name=%s module=%s error=%s", tool_name, module_path, e)
                continue

        return tools

    def _create_tool_definition(self, name: str, func: Callable, config: Dict):
        """创建工具定义（使用 function_tool 包装）

        openai-agents SDK 需要使用 function_tool 装饰器来包装 Python 函数。
        这样 SDK 会自动从函数签名和 docstring 生成正确的工具定义。
        """
        kwargs: dict[str, Any] = {}
        if config.get('name_override'):
            kwargs['name_override'] = config['name_override']
        elif config.get('name') and config.get('name') != getattr(func, '__name__', None):
            kwargs['name_override'] = config['name']
        if config.get('description'):
            kwargs['description_override'] = config['description']
        if 'strict_mode' in config:
            kwargs['strict_mode'] = config['strict_mode']
        if 'needs_approval' in config:
            kwargs['needs_approval'] = config['needs_approval']
        if 'defer_loading' in config:
            kwargs['defer_loading'] = config['defer_loading']
        if 'timeout' in config:
            kwargs['timeout'] = config['timeout']
        if 'is_enabled' in config:
            kwargs['is_enabled'] = config['is_enabled']
        return function_tool(func, **kwargs)

    def _create_builtin_tool(self, config: Dict[str, Any]):
        """创建 SDK 内置工具。"""
        tool_type = config.get('type')
        if tool_type == 'file_search':
            return FileSearchTool(
                vector_store_ids=config.get('vector_store_ids', []),
                max_num_results=config.get('max_num_results'),
                include_search_results=config.get('include_search_results', False),
                ranking_options=config.get('ranking_options'),
                filters=config.get('filters'),
            )
        if tool_type == 'web_search':
            return WebSearchTool(
                user_location=config.get('user_location'),
                filters=config.get('filters'),
                search_context_size=config.get('search_context_size', 'medium'),
                external_web_access=config.get('external_web_access'),
            )
        if tool_type == 'code_interpreter':
            return CodeInterpreterTool(tool_config=config.get('tool_config', {}))
        if tool_type == 'image_generation':
            return ImageGenerationTool(tool_config=config.get('tool_config', {}))
        if tool_type == 'hosted_mcp':
            return HostedMCPTool(tool_config=config.get('tool_config', {}))
        return None

    def _get_param_type(self, annotation) -> str:
        """将 Python 类型转换为 JSON Schema 类型"""
        if annotation == inspect.Parameter.empty:
            return 'string'

        type_map = {
            str: 'string',
            int: 'integer',
            float: 'number',
            bool: 'boolean',
            list: 'array',
            dict: 'object'
        }

        return type_map.get(annotation, 'string')

    def get_tool_function(self, tool_name: str) -> Callable:
        """获取工具函数"""
        tool = self._tool_registry.get(tool_name)
        if tool:
            return tool['function']
        return None

    def list_tools(self) -> List[Dict]:
        """列出所有已注册的工具"""
        return [
            {
                'name': name,
                'description': info['description']
            }
            for name, info in self._tool_registry.items()
        ]
