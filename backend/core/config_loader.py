"""Configuration loader for JSON agent definitions and prompt templates."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class ConfigLoader:
    """配置加载器"""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.agents_dir = base_dir / 'agents'
        self.templates_dir = base_dir / 'templates'
        self.config_dir = base_dir / 'config'

        # 确保目录存在
        self.agents_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def load_agent_config(self, agent_id: str) -> dict[str, Any]:
        """加载 Agent 配置"""
        config_file = self.agents_dir / f"{agent_id}.json"
        if not config_file.exists():
            raise FileNotFoundError(f"Agent config not found: {agent_id}")

        config = self._read_json(config_file)

        # 处理模板引用
        if 'instructions' in config.get('agent', {}):
            config['agent']['instructions'] = self._resolve_template(
                config['agent']['instructions']
            )

        if 'instructions_template' in config.get('agent', {}):
            template_name = config['agent']['instructions_template']
            config['agent']['instructions'] = self.load_template(
                f"{{{{template:{template_name}}}}}"
            )

        return config

    def load_template(self, template_ref: str) -> str:
        """加载模板内容

        支持格式：
        - {{template:filename}} - 从 templates 目录加载
        - 直接文本 - 返回原文
        """
        if template_ref.startswith('{{template:') and template_ref.endswith('}}'):
            template_name = template_ref[11:-2].strip()
            template_file = self.templates_dir / f"{template_name}.md"

            if not template_file.exists():
                raise FileNotFoundError(f"Template not found: {template_name}")

            with open(template_file, 'r', encoding='utf-8') as f:
                return f.read()

        return template_ref

    def list_agents(self) -> list[dict[str, str]]:
        """列出所有 Agent"""
        agents = []
        for config_file in sorted(self.agents_dir.glob('*.json')):
            try:
                config = self._read_json(config_file)
                if not config.get('catalog', True):
                    continue
                agents.append({
                    'id': config['id'],
                    'name': config['name'],
                    'description': config.get('description', '')
                })
            except Exception as e:
                logger.warning("agent_config.skip path=%s error=%s", config_file, e)
                continue

        return agents

    def load_models_config(self) -> dict[str, Any]:
        """加载模型配置"""
        config_file = self.config_dir / 'models.json'
        if not config_file.exists():
            return {"providers": {}, "default_model": "gpt-4o-mini"}

        return self._read_json(config_file)

    def load_settings(self) -> dict[str, Any]:
        """加载系统设置"""
        config_file = self.config_dir / 'settings.json'
        if not config_file.exists():
            return {}

        return self._read_json(config_file)

    def load_runtime_profiles(self) -> dict[str, Any]:
        """加载运行时配置档案。"""
        config_file = self.config_dir / 'runtime_profiles.json'
        if not config_file.exists():
            return {}

        return self._read_json(config_file)

    def load_runtime_profile(self, profile_name: str | None) -> dict[str, Any]:
        """按名称返回单个运行时配置。"""
        profiles = self.load_runtime_profiles()
        if not profile_name:
            return profiles.get('default', {})
        return profiles.get(profile_name, profiles.get('default', {}))

    def list_agent_ids(self) -> list[str]:
        """列出全部 agent id，包括内部 agent。"""
        agent_ids: list[str] = []
        for config_file in sorted(self.agents_dir.glob('*.json')):
            agent_ids.append(config_file.stem)
        return agent_ids

    def _resolve_template(self, value: str) -> str:
        """递归解析模板引用"""
        if isinstance(value, str) and '{{template:' in value:
            return self.load_template(value)
        return value

    def resolve_env_var(self, value: str) -> str:
        """解析环境变量引用

        支持格式：{{env:VAR_NAME}}
        """
        if value and value.startswith('{{env:') and value.endswith('}}'):
            env_var = value[6:-2].strip()
            return os.getenv(env_var, '')
        return value

    def _read_json(self, path: Path) -> Any:
        with open(path, 'r', encoding='utf-8') as f:
            return self._resolve_value(json.load(f))

    def _resolve_value(self, value: Any) -> Any:
        """递归解析环境变量与模板引用。"""
        if isinstance(value, dict):
            return {
                key: self._resolve_value(val)
                for key, val in value.items()
            }
        if isinstance(value, list):
            return [self._resolve_value(item) for item in value]
        if isinstance(value, str):
            env_resolved = self.resolve_env_var(value)
            if isinstance(env_resolved, str) and '{{template:' in env_resolved:
                return self._resolve_template(env_resolved)
            return env_resolved
        return value
