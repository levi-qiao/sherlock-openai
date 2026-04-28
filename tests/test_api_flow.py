"""测试完整的 API 流程"""
import asyncio
import httpx
import json

BASE_URL = "http://localhost:8000"

async def test_api_flow():
    """测试完整的 API 流程"""
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        print("=" * 60)
        print("测试 1: 健康检查")
        print("=" * 60)
        response = await client.get(f"{BASE_URL}/health")
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        print("\n" + "=" * 60)
        print("测试 2: 获取 Agent 列表")
        print("=" * 60)
        response = await client.get(f"{BASE_URL}/api/agents")
        print(f"状态码: {response.status_code}")
        agents = response.json()
        print(f"可用 Agents: {json.dumps(agents, indent=2, ensure_ascii=False)}")

        # 找到文件助手
        file_agent = None
        for agent in agents:
            if agent.get('id') == 'file_assistant':
                file_agent = agent
                break

        if not file_agent:
            print("\n❌ 未找到 file_assistant")
            return

        print(f"\n✓ 找到文件助手: {file_agent['name']}")

        print("\n" + "=" * 60)
        print("测试 3: 发送消息 - 读取文件（自动创建会话）")
        print("=" * 60)
        message = "请读取 backend/README.md 文件的内容"
        print(f"发送消息: {message}")

        response = await client.post(
            f"{BASE_URL}/api/chat/send",
            json={
                "agent_id": "file_assistant",
                "message": message,
                "session_id": None  # 自动创建新会话
            }
        )
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            session_id = result.get('session_id')
            print(f"\n✓ 会话 ID: {session_id}")
            print(f"\n助手回复:")
            print("-" * 60)
            print(result.get('message', ''))
            print("-" * 60)
        else:
            print(f"❌ 错误: {response.text}")
            return

        print("\n" + "=" * 60)
        print("测试 4: 继续对话 - 列出文件")
        print("=" * 60)
        message = "请列出 backend 目录下的所有 Python 文件"
        print(f"发送消息: {message}")

        response = await client.post(
            f"{BASE_URL}/api/chat/send",
            json={
                "agent_id": "file_assistant",
                "message": message,
                "session_id": session_id  # 使用已有会话
            }
        )
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"\n助手回复:")
            print("-" * 60)
            print(result.get('message', ''))
            print("-" * 60)
        else:
            print(f"❌ 错误: {response.text}")

        print("\n" + "=" * 60)
        print("测试 5: 获取会话历史")
        print("=" * 60)
        response = await client.get(f"{BASE_URL}/api/chat/session/{session_id}/history")
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            history = response.json()
            print(f"历史消息数: {len(history.get('messages', []))}")
            for i, msg in enumerate(history.get('messages', []), 1):
                role = msg.get('role', 'unknown')
                content = msg.get('content', '')[:80]
                print(f"  {i}. [{role}] {content}...")
        else:
            print(f"❌ 错误: {response.text}")

        print("\n" + "=" * 60)
        print("✓ 所有测试完成")
        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_api_flow())
