"""模型工厂 - 根据配置创建模型实例"""
import os
from typing import Dict, Any, Optional
from agents.extensions.models.litellm_model import LitellmModel


class ModelFactory:
    """模型工厂 - 支持多种模型提供商"""

    def __init__(self, models_config: Dict[str, Any]):
        self.config = models_config
        self.providers = models_config.get('providers', {})
        self.default_provider = models_config.get('default_provider', 'openai')
        self.default_model = models_config.get('default_model', 'gpt-4o-mini')

    def create_model(self,
                    provider: Optional[str] = None,
                    model_name: Optional[str] = None,
                    **kwargs) -> LitellmModel:
        """创建模型实例

        Args:
            provider: 模型提供商名称
            model_name: 模型名称
            **kwargs: 额外的模型参数

        Returns:
            LitellmModel: LiteLLM 模型实例
        """
        provider = provider or self.default_provider
        model_name = model_name or self.default_model

        if provider not in self.providers:
            raise ValueError(f"Unknown provider: {provider}")

        provider_config = self.providers[provider]

        # 获取 API Key
        api_key_env = provider_config.get('api_key_env')
        if api_key_env:
            api_key = os.getenv(api_key_env)
            if not api_key:
                raise ValueError(f"API key not found in environment: {api_key_env}")
        else:
            api_key = None

        # 获取模型配置
        model_config = provider_config.get('models', {}).get(model_name, {})
        model_id = model_config.get('id', model_name)

        # 获取 base_url（如果有）
        base_url = provider_config.get('base_url')

        # 构建 LiteLLM 模型标识符
        # Qwen (DashScope) 兼容 OpenAI API，使用 openai/ 前缀
        if provider == 'qwen':
            litellm_model = f"openai/{model_id}"
        elif provider == 'openai':
            # OpenAI 官方模型
            litellm_model = model_id
        else:
            # 其他提供商需要前缀（如 openrouter/xxx）
            litellm_model = f"{provider}/{model_id}"

        # 创建 LitellmModel 实例
        model_kwargs = {
            'model': litellm_model,
            'api_key': api_key,
        }

        # 如果有 base_url，添加到 kwargs
        if base_url:
            model_kwargs['base_url'] = base_url

        # 合并额外参数
        model_kwargs.update(kwargs)

        return LitellmModel(**model_kwargs)

    def get_model_config(self, provider: str, model_name: str) -> Dict[str, Any]:
        """获取模型配置"""
        if provider not in self.providers:
            raise ValueError(f"Unknown provider: {provider}")

        provider_config = self.providers[provider]
        models = provider_config.get('models', {})

        if model_name not in models:
            raise ValueError(f"Unknown model: {model_name} for provider: {provider}")

        return models[model_name]

    def get_available_models(self) -> Dict[str, list]:
        """获取所有可用的模型列表"""
        result = {}
        for provider_name, provider_config in self.providers.items():
            models = provider_config.get('models', {})
            result[provider_name] = [
                {
                    'id': model_id,
                    'name': model_info.get('name', model_id),
                    'context_window': model_info.get('context_window', 0)
                }
                for model_id, model_info in models.items()
            ]
        return result
