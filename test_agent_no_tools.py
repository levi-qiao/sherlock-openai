"""测试不使用工具的 Agent"""
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
backend_dir = Path(__file__).parent / 'backend'
load_dotenv(backend_dir / '.env')

import sys
sys.path.insert(0, str(backend_dir))

async def test_agent_without_tools():
    from agents import Agent, Runner
    from agents.extensions.models.litellm_model import LitellmModel

    print("测试：不使用工具的 Agent")
    print("=" * 60)

    # 创建模型
    qwen_api_key = os.getenv('QWEN_API_KEY')
    model = LitellmModel(
        model='openai/qwen-max',
        base_url='https://dashscope.aliyuncs.com/compatible-mode/v1',
        api_key=qwen_api_key
    )

    # 创建 Agent（不传工具）
    agent = Agent(
        name='测试助手',
        instructions='你是一个助手。当用户要求读取文件时，请告诉用户你无法直接读取文件。',
        model=model
    )

    print(f"Agent 创建成功: {agent.name}")
    print(f"Agent 工具数量: {len(agent.tools) if hasattr(agent, 'tools') else 0}")

    # 测试对话
    message = "请读取 backend/README.md 文件"
    print(f"\n发送消息: {message}")

    result = await Runner.run(agent, message)
    response = result.final_output if hasattr(result, 'final_output') else str(result)

    print(f"\nAgent 回复:")
    print("-" * 60)
    print(response)
    print("-" * 60)

if __name__ == '__main__':
    asyncio.run(test_agent_without_tools())
