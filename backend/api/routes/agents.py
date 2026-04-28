"""Agent catalog API routes."""
from __future__ import annotations

from copy import deepcopy

from fastapi import APIRouter, HTTPException

from api.dependencies import AgentManagerDep
from api.schemas.api_models import AgentInfo, AgentDetail

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/", response_model=list[AgentInfo])
def list_agents(agent_manager: AgentManagerDep) -> list[dict[str, str]]:
    """获取所有 Agent 列表"""
    return agent_manager.list_agents()


@router.get("/models/available")
def get_available_models(agent_manager: AgentManagerDep) -> dict[str, list[dict[str, object]]]:
    """获取所有可用的模型"""
    return agent_manager.get_available_models()


@router.get("/{agent_id}", response_model=AgentDetail)
def get_agent(agent_id: str, agent_manager: AgentManagerDep) -> AgentDetail:
    """获取 Agent 详情（包含 UI 配置）"""
    try:
        config = agent_manager.get_agent_config(agent_id)
        ui_config = deepcopy(config.get('ui', {}))

        # 转换 fields 格式为 JSON Schema
        if 'form' in ui_config and 'fields' in ui_config['form']:
            fields = ui_config['form']['fields']
            properties = {}
            required = []

            for field in fields:
                field_name = field['name']
                field_schema = {
                    'title': field.get('label', field_name),
                    'type': field.get('type', 'string'),
                }

                if 'description' in field:
                    field_schema['description'] = field['description']
                if 'enum' in field:
                    field_schema['enum'] = field['enum']
                if 'format' in field:
                    field_schema['format'] = field['format']
                if 'accept' in field:
                    field_schema['accept'] = field['accept']
                    field_schema['format'] = 'file'

                properties[field_name] = field_schema

                if field.get('required', False):
                    required.append(field_name)

            ui_config['form']['schema'] = {
                'type': 'object',
                'properties': properties,
                'required': required
            }

        return AgentDetail(
            id=config['id'],
            name=config['name'],
            description=config.get('description', ''),
            ui=ui_config
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{agent_id}/reload")
def reload_agent(agent_id: str, agent_manager: AgentManagerDep) -> dict[str, str]:
    """重新加载 Agent 配置"""
    try:
        agent_manager.reload_agent(agent_id)
        return {"status": "success", "message": f"Agent {agent_id} reloaded"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
