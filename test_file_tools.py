#!/usr/bin/env python
"""测试文件工具和 Agent 集成"""
import sys
import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
backend_dir = Path(__file__).parent / 'backend'
load_dotenv(backend_dir / '.env')

# 添加 backend 到路径
sys.path.insert(0, str(backend_dir))

async def test_file_assistant():
    """测试文件助手 Agent"""
    from core.tool_loader import ToolLoader
    from agents import Agent, Runner
    from agents.extensions.models.litellm_model import LitellmModel

    print("=" * 60)
    print("测试文件助手 Agent - 工具调用")
    print("=" * 60)

    # 直接创建 Agent（不通过 AgentManager，避免 API key 问题）
    base_dir = Path(__file__).parent / 'backend'

    # 加载工具
    print("\n1. 加载工具...")
    tool_loader = ToolLoader(base_dir / 'tools')
    tools_config = [
        'tools.file_reader.read_file',
        'tools.file_reader.list_files'
    ]
    tools = tool_loader.load_tools_from_config(tools_config)

    print(f"   ✓ 工具数量: {len(tools)}")
    for tool in tools:
        print(f"     - {tool}")
        print(f"       类型: {type(tool)}")

    # 创建模型（使用 Qwen）
    print("\n2. 创建 Agent...")
    try:
        # 使用 Qwen Max 模型
        qwen_api_key = os.getenv('QWEN_API_KEY')
        if not qwen_api_key:
            print(f"   ✗ QWEN_API_KEY 未设置")
            return

        model = LitellmModel(
            model='openai/qwen-max',
            base_url='https://dashscope.aliyuncs.com/compatible-mode/v1',
            api_key=qwen_api_key
        )
        agent = Agent(
            name='文件处理助手',
            instructions='你是一个文件处理助手。当用户要求读取文件时，必须使用 read_file 工具来读取文件内容。',
            model=model,
            tools=tools
        )
        print(f"   ✓ Agent 创建成功")
        print(f"   ✓ Agent 名称: {agent.name}")
    except Exception as e:
        print(f"   ✗ 创建 Agent 失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 测试文件路径
    test_file = base_dir / 'README.md'

    # 构建消息
    message = f"请读取文件 {test_file} 的内容"

    print(f"\n3. 发送消息...")
    print(f"   消息: {message}")

    # 执行对话
    print(f"\n4. 执行对话...")
    try:
        result = await Runner.run(agent, message)

        # 输出结果
        print(f"\n5. 结果:")
        print("-" * 60)
        response = result.final_output if hasattr(result, 'final_output') else str(result)
        print(response)
        print("-" * 60)
    except Exception as e:
        print(f"   ✗ 执行失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(test_file_assistant())
