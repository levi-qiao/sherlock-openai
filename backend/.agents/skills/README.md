# Skills 目录

此目录存放所有自定义的 Skills。每个 Skill 是一个独立的子目录，包含：

- `SKILL.md`：Skill 的描述和使用说明
- 脚本文件：实现具体功能的 Python 脚本
- 工具定义：如果需要，可以包含自定义 Tool 的定义

## 目录结构

```
.agents/skills/
├── excel_processor/
│   ├── SKILL.md
│   ├── processor.py
│   └── tools.py
├── tax_calculator/
│   ├── SKILL.md
│   ├── calculator.py
│   └── rules.json
└── README.md
```

## 如何添加新 Skill

1. 在 `skills/` 下创建新目录，目录名即为 skill ID
2. 创建 `SKILL.md` 文件，描述 skill 的功能和使用方法
3. 添加实现脚本和必要的资源文件
4. 将该能力显式接入 Agent 配置，例如：
   - 封装为 `agent.tools` 中的函数工具
   - 暴露成 `agent.agent_tools` 中的子 Agent 工具
   - 挂到 `ShellTool` / MCP server / sandbox 工作流

## 现有 Skills

- **excel_processor**：Excel 文件处理
- **tax_calculator**：税务计算

## 注意事项

- Skill 不会因为放在该目录就自动成为 Agent 可调用能力
- SKILL.md 文件是必需的
- Skill 之间可以相互调用
- 确保 Skill 的依赖已安装
