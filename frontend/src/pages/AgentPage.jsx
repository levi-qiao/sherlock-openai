import React, { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { Card, Spin, message } from 'antd'
import { getAgentDetail } from '../services/api'
import FormInterface from '../components/FormInterface'

const AgentPage = () => {
  const { agentId } = useParams()
  const [agent, setAgent] = useState(null)
  const [loading, setLoading] = useState(true)
  const [sessionId, setSessionId] = useState(null)

  useEffect(() => {
    if (agentId) {
      loadAgentDetail()
    }
  }, [agentId])

  const loadAgentDetail = async () => {
    try {
      setLoading(true)
      const data = await getAgentDetail(agentId)
      setAgent(data)
    } catch (error) {
      message.error('加载 Agent 详情失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 100 }}>
        <Spin size="large" />
      </div>
    )
  }

  if (!agent) {
    return <Card>Agent 不存在</Card>
  }

  return (
    <Card title={agent.name} extra={agent.description}>
      <FormInterface
        agentId={agentId}
        formConfig={agent.ui?.form}
        sessionId={sessionId}
        onSessionChange={setSessionId}
      />
    </Card>
  )
}

export default AgentPage
